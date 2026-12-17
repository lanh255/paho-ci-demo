"""Prototype: Impact-Aware Regression Test Selection (RTS) combined with ML-based TCP.

For every failed CI build that has a trained TCP-CI ranking model, a selection
strategy picks a subset of test classes, which are then either ordered by the
Random Forest scores (RankLib pred.txt), i.e. RTS + TCP-CI, or kept in their
original execution order, i.e. RTS only ("<strategy> (RTS only)" rows; for ALL
this is the unprioritized ORIGINAL order). Strategies:
  ALL        run every test (TCP-CI baseline ordering)
  CHN        tests covering at least one changed file
  IMP        tests covering a changed OR impacted file (impact-aware)
  IMP+REC    IMP plus tests with a recent failure (history safety net)

Metrics per build: selected test ratio, selected time ratio, safety (at least one
failing test selected), failing-test recall, normalized time to first failure
(relative to the full suite duration), APFD and APFDc inside the selected subset.

The selected and ordered test list of the main pipeline (IMP+REC with TCP-CI) is
written per build to results/selected/<subject>_selected_tests.csv.

Usage:
  python rts_eval.py <subject_dir> [<output_dir>]
where <subject_dir> contains dataset.csv and tsp_accuracy_results/full-outliers/<build>/pred.txt
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

PRED_COLS = ["qid", "Q", "target", "verdict", "duration", "test", "build", "no.", "score", "indri"]


def compute_apfd(verdicts):
    # Same formula as RankLibLearner.compute_apfd in tcp_ci_baseline.
    n = len(verdicts)
    if n <= 1:
        return 1.0
    positions = [i + 1 for i, v in enumerate(verdicts) if v > 0]
    if not positions:
        return np.nan
    return 1 - sum(positions) / (n * len(positions)) + 1 / (2 * n)


def compute_apfdc(verdicts, costs):
    # Same formula as RankLibLearner.compute_apfdc in tcp_ci_baseline.
    n = len(verdicts)
    if n <= 1:
        return 1.0
    failed = [i for i, v in enumerate(verdicts) if v > 0]
    if not failed:
        return np.nan
    total = sum(costs)
    if total == 0:
        return np.nan
    failed_costs = sum(sum(costs[i:]) - costs[i] / 2 for i in failed)
    return failed_costs / (total * len(failed))


STRATEGIES = {
    "ALL": lambda df: np.ones(len(df), dtype=bool),
    "CHN": lambda df: (df["COV_ChnCount"] > 0).values,
    "IMP": lambda df: ((df["COV_ChnCount"] > 0) | (df["COV_ImpCount"] > 0)).values,
    "IMP+REC": lambda df: (
        (df["COV_ChnCount"] > 0) | (df["COV_ImpCount"] > 0) | (df["REC_RecentFailRate"] > 0)
    ).values,
}


EXPORTED = "IMP+REC"


def row_name(strategy, prioritized):
    if prioritized:
        return strategy
    return "ORIGINAL" if strategy == "ALL" else f"{strategy} (RTS only)"


def evaluate_build(build_df, scores):
    build_df = build_df.copy()
    build_df["score"] = build_df["Test"].map(scores)
    # Tests missing from the prediction file (e.g. removed as outliers) go last.
    build_df["score"] = build_df["score"].fillna(-np.inf)
    full_time = build_df["Duration"].sum()
    n_fail = int((build_df["Verdict"] > 0).sum())
    rows = []
    exported = None
    for name, select, prioritized in [(n, f, p) for p in (True, False) for n, f in STRATEGIES.items()]:
        sel = build_df[select(build_df)]
        if prioritized:
            # mergesort is stable: ties keep the original execution order
            sel = sel.sort_values("score", ascending=False, kind="mergesort")
            if name == EXPORTED:
                exported = sel
        verdicts = sel["Verdict"].tolist()
        costs = sel["Duration"].astype(float).tolist()
        detected = int(sum(v > 0 for v in verdicts))
        ttff = np.nan
        if detected:
            first = next(i for i, v in enumerate(verdicts) if v > 0)
            ttff = (sum(costs[: first + 1]) / full_time) if full_time else np.nan
        rows.append({
            "strategy": row_name(name, prioritized),
            "test_ratio": len(sel) / len(build_df),
            "time_ratio": (sel["Duration"].sum() / full_time) if full_time else np.nan,
            "safe": detected > 0,
            "recall": detected / n_fail if n_fail else np.nan,
            "ttff": ttff,
            "apfd": compute_apfd(verdicts) if detected else np.nan,
            "apfdc": compute_apfdc(verdicts, costs) if detected else np.nan,
        })
    return rows, exported


def main():
    subject_dir = Path(sys.argv[1])
    out_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else Path(__file__).resolve().parent.parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    cols = ["Build", "Test", "Verdict", "Duration", "COV_ChnCount", "COV_ImpCount", "REC_RecentFailRate"]
    dataset = pd.read_csv(subject_dir / "dataset.csv", usecols=cols)
    model_dirs = [p for p in (subject_dir / "tsp_accuracy_results" / "full-outliers").glob("*")
                  if (p / "pred.txt").exists()]
    rows = []
    lists = []
    for model_dir in model_dirs:
        build = int(model_dir.name)
        pred = pd.read_csv(model_dir / "pred.txt", sep=" ", names=PRED_COLS)
        pred = pred[pred["build"] == build]
        scores = dict(zip(pred["test"], pred["score"]))
        build_df = dataset[dataset["Build"] == build]
        if build_df.empty or (build_df["Verdict"] > 0).sum() == 0:
            continue
        build_rows, exported = evaluate_build(build_df, scores)
        rows += [{"build": build, **r} for r in build_rows]
        lists.append(exported.assign(rank=range(1, len(exported) + 1))[
            ["Build", "rank", "Test", "score", "Verdict", "Duration"]])
    res = pd.DataFrame(rows)
    name = subject_dir.name
    (out_dir / "selected").mkdir(exist_ok=True)
    pd.concat(lists).astype({"rank": int}).to_csv(out_dir / "selected" / f"{name}_selected_tests.csv", index=False)
    res.to_csv(out_dir / f"rts_{name}_per_build.csv", index=False)
    summary = res.groupby("strategy", sort=False).agg(
        builds=("build", "nunique"), test_ratio=("test_ratio", "mean"), time_ratio=("time_ratio", "mean"),
        safety=("safe", "mean"), recall=("recall", "mean"), ttff=("ttff", "mean"), apfd=("apfd", "mean"),
        apfdc=("apfdc", "mean"),
    )
    summary.round(3).to_csv(out_dir / f"rts_{name}_summary.csv")
    print(f"== {name}")
    print(summary.round(3).to_string())


if __name__ == "__main__":
    main()
