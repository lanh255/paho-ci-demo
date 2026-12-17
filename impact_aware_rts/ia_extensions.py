"""Extensions of Impact-Aware Prioritization that keep the RF prediction in charge.

All orderings run the full suite. r = RF score turned into a percentile rank in [0, 1].
  TCP-CI      baseline: r only
  IA+REC      hard tiers (from ia_prioritize.py)
  SOFT        soft boost: r + W * related(change or impact or recent fail)
  SAFE-K      safety net: top-K tests by r first, then IA+REC tiers for the rest
  COST        cost-aware: (r + W * related) / duration, favours cheap likely-failing tests
  ONLINE      per build, the candidate (TCP-CI, SOFT, COST) with the best mean APFDc
              on earlier builds of the same project (after a warm-up of 5 builds)
  ADAPT       per project and per build, use IA+REC when, in earlier failed builds,
              most failing tests were related to the change; otherwise TCP-CI
              (only past builds are used, so no look-ahead)

Usage: python ia_extensions.py <subject_dir> [<subject_dir> ...]
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

from rts_eval import PRED_COLS, compute_apfdc
from ia_prioritize import related, tiered

RESULTS = Path(__file__).resolve().parent.parent / "results"
W = 0.3
K = 3
ADAPT_THRESHOLD = 0.5


def soft(df):
    return (df.r + W * related(df, True)).rename("soft")


def safe_k(df):
    top = df.nlargest(K, "r")
    rest = df.drop(top.index)
    return pd.concat([top, tiered(rest, related(rest, True), "r", "r")])


ORDERINGS = {
    "TCP-CI": lambda df, ia: df.sort_values("r", ascending=False),
    "IA+REC": lambda df, ia: tiered(df, related(df, True), "r", "r"),
    "SOFT": lambda df, ia: df.assign(k=soft(df)).sort_values("k", ascending=False),
    "SAFE-K": lambda df, ia: safe_k(df),
    "COST": lambda df, ia: df.assign(k=soft(df) / (df.Duration + 1e-3)).sort_values("k", ascending=False),
    "ADAPT": lambda df, ia: (tiered(df, related(df, True), "r", "r") if ia
                             else df.sort_values("r", ascending=False)),
}


def evaluate(subject_dir: Path):
    cols = ["Build", "Test", "Verdict", "Duration", "COV_ChnCount", "COV_ImpCount", "REC_RecentFailRate"]
    ds = pd.read_csv(subject_dir / "dataset.csv", usecols=cols)
    # share of failing tests that are related to the change, per build (for ADAPT)
    fails = ds[ds.Verdict > 0]
    rel_share = related(fails, True).groupby(fails.Build).mean().sort_index()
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
        df["r"] = df["Test"].map(dict(zip(pred["test"], pred["score"]))).rank(pct=True).fillna(0)
        past = rel_share[rel_share.index < build]
        use_ia = len(past) > 0 and past.mean() >= ADAPT_THRESHOLD
        full_time = df.Duration.sum()
        for name, order in ORDERINGS.items():
            o = order(df, use_ia)
            v, c = o.Verdict.tolist(), o.Duration.astype(float).tolist()
            first = next(i for i, x in enumerate(v) if x > 0)
            rows.append({"build": build, "ordering": name, "apfdc": compute_apfdc(v, c),
                         "ttff": sum(c[: first + 1]) / full_time if full_time else np.nan})
    return pd.DataFrame(rows)


CANDIDATES = ["TCP-CI", "SOFT", "COST"]
WARMUP = 5


def add_online(res):
    """ONLINE: per build, use the candidate with the best mean APFDc on earlier builds."""
    piv = res.pivot_table(index="build", columns="ordering", values="apfdc").sort_index()
    rows = []
    for i, b in enumerate(piv.index):
        past = piv.iloc[:i]
        pick = past[CANDIDATES].mean().idxmax() if i >= WARMUP else "TCP-CI"
        rows.append({"build": b, "ordering": "ONLINE", "apfdc": piv.loc[b, pick], "ttff": np.nan})
    return pd.concat([res, pd.DataFrame(rows)], ignore_index=True)


def main():
    out = []
    for p in map(Path, sys.argv[1:]):
        res = add_online(evaluate(p))
        piv = res.pivot_table(index="build", columns="ordering", values="apfdc")
        for o in list(ORDERINGS) + ["ONLINE"]:
            d = piv[o] - piv["TCP-CI"]
            p_val = wilcoxon(piv[o], piv["TCP-CI"]).pvalue if (d.abs() > 1e-12).any() else 1.0
            out.append({"subject": p.name, "ordering": o, "apfdc": piv[o].mean(),
                        "win": int((d > 1e-9).sum()), "loss": int((d < -1e-9).sum()), "p": p_val})
    df = pd.DataFrame(out)
    df.round(4).to_csv(RESULTS / "ia_extensions_summary.csv", index=False)
    pd.set_option("display.width", 200)
    print(df.pivot_table(index="subject", columns="ordering", values="apfdc")[list(ORDERINGS) + ["ONLINE"]].round(3).to_string())
    print("\nTrung binh:")
    print(df.groupby("ordering", sort=False)[["apfdc", "win", "loss"]].mean().round(3).to_string())
    sig = df[(df.p < 0.05)]
    print("\nSo subject tot hon co y nghia (p<0.05):",
          sig[sig.win > sig.loss].groupby("ordering").size().to_dict(),
          "| kem hon co y nghia:", sig[sig.win < sig.loss].groupby("ordering").size().to_dict())


if __name__ == "__main__":
    main()
