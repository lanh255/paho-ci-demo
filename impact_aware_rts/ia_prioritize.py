"""Impact-Aware Test Prioritization: every test still runs, only the order changes.

Tests are split into tiers. Tier 1 holds the tests related to the change (covering a
changed or impacted file); it runs first, ordered by the Random Forest score (TCP-CI).
The remaining tests follow, ordered either by the RF score or by test complexity.

Orderings compared on the same builds and the same full test suite:
  TCP-CI     RF score only (baseline of the paper)
  IA         tier 1 = changed/impacted tests, then rest; both tiers by RF score
  IA+REC     tier 1 also includes tests with a recent failure; both tiers by RF score
  IA-CX      tier 1 by RF score, rest by complexity (TES_COM_SumCyclomatic, descending)
  IA-CX-ALL  tier 1 by complexity, rest by complexity (no ML, for reference)

Metrics per build: APFDc over the full suite, time to first failure (fraction of the
full suite time). Paired Wilcoxon signed-rank test of each ordering vs. TCP-CI.

Usage: python ia_prioritize.py <subject_dir> [<subject_dir> ...]
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

from rts_eval import PRED_COLS, compute_apfdc

RESULTS = Path(__file__).resolve().parent.parent / "results"
CX = "TES_COM_SumCyclomatic"


def related(df, with_rec=False):
    rel = (df["COV_ChnCount"] > 0) | (df["COV_ImpCount"] > 0)
    if with_rec:
        rel |= df["REC_RecentFailRate"] > 0
    return rel


def tiered(df, tier1, key1, key2):
    first = df[tier1].sort_values(key1, ascending=False)
    rest = df[~tier1].sort_values(key2, ascending=False)
    return pd.concat([first, rest])


ORDERINGS = {
    "TCP-CI": lambda df: df.sort_values("score", ascending=False),
    "IA": lambda df: tiered(df, related(df), "score", "score"),
    "IA+REC": lambda df: tiered(df, related(df, True), "score", "score"),
    "IA-CX": lambda df: tiered(df, related(df), "score", CX),
    "IA-CX-ALL": lambda df: tiered(df, related(df), CX, CX),
}


def evaluate(subject_dir: Path):
    cols = ["Build", "Test", "Verdict", "Duration", "COV_ChnCount", "COV_ImpCount", "REC_RecentFailRate", CX]
    ds = pd.read_csv(subject_dir / "dataset.csv", usecols=cols)
    rows = []
    for model_dir in (subject_dir / "tsp_accuracy_results" / "full-outliers").glob("*"):
        if not (model_dir / "pred.txt").exists():
            continue
        build = int(model_dir.name)
        pred = pd.read_csv(model_dir / "pred.txt", sep=" ", names=PRED_COLS)
        pred = pred[pred["build"] == build]
        df = ds[ds.Build == build].copy()
        if df.empty or (df.Verdict > 0).sum() == 0:
            continue
        df["score"] = df["Test"].map(dict(zip(pred["test"], pred["score"]))).fillna(-np.inf)
        full_time = df.Duration.sum()
        for name, order in ORDERINGS.items():
            o = order(df)
            v, c = o.Verdict.tolist(), o.Duration.astype(float).tolist()
            first = next(i for i, x in enumerate(v) if x > 0)
            rows.append({"build": build, "ordering": name, "apfdc": compute_apfdc(v, c),
                         "ttff": sum(c[: first + 1]) / full_time if full_time else np.nan})
    return pd.DataFrame(rows)


def summarize(name, res):
    piv = res.pivot_table(index="build", columns="ordering", values="apfdc")
    tt = res.pivot_table(index="build", columns="ordering", values="ttff")
    out = []
    for o in ORDERINGS:
        d = piv[o] - piv["TCP-CI"]
        p = wilcoxon(piv[o], piv["TCP-CI"]).pvalue if (d.abs() > 1e-12).any() else 1.0
        out.append({"subject": name, "ordering": o, "apfdc": piv[o].mean(), "ttff": tt[o].mean(),
                    "win": int((d > 1e-9).sum()), "tie": int((d.abs() <= 1e-9).sum()),
                    "loss": int((d < -1e-9).sum()), "p_vs_tcpci": p})
    return out


def main():
    rows = []
    for p in sys.argv[1:]:
        p = Path(p)
        res = evaluate(p)
        res.to_csv(RESULTS / f"ia_{p.name}_per_build.csv", index=False)
        rows += summarize(p.name, res)
    df = pd.DataFrame(rows)
    df.round(4).to_csv(RESULTS / "ia_prioritize_summary.csv", index=False)
    pd.set_option("display.width", 200)
    print(df.round(3).to_string(index=False))
    print("\nTrung binh tren cac subject:")
    print(df.groupby("ordering", sort=False)[["apfdc", "ttff", "win", "tie", "loss"]].mean().round(3).to_string())


if __name__ == "__main__":
    main()
