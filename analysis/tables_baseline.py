"""Tables of E1 (with CEM), E3, E4 and E5. Writes CSV files to results/."""

import numpy as np
import pandas as pd
from scipy.stats import spearmanr, wilcoxon

from common import BKS, C4, INSTANCES, MOVES, N, NAME, count, gap, mw, one, runs, save

EM4 = [f"EM_{m}" for m in MOVES]
CTRL = [f"C_{m}" for m in MOVES]
LABELS = ["<=100", "101-200", "201-500", "501-1000", ">1000"]
n = pd.Series(N).loc[INSTANCES]
size_class = pd.cut(n, [0, 100, 200, 500, 1000, 10**9], labels=LABELS)


def summary(exp, name):
    return pd.read_csv(one(exp, name))


e1 = pd.concat([
    summary("E1_benchmark", "ALL_EMvsC_summary_*.csv"),
    summary("CEM", "ALL_CEM_summary_*.csv"),
])


def pivot(column):
    return e1.pivot(index="Instance", columns="Variant", values=column).loc[INSTANCES]


AVG, BEST = pivot("Avg"), pivot("Best")
CONV, TIME = pivot("AvgConvGen"), pivot("AvgTime")


def by_size(s):
    return s.groupby(size_class, observed=True)


def controlled_vs_em():
    rows = []
    for m in MOVES:
        em, c = AVG[f"EM_{m}"], AVG[f"C_{m}"]
        p = [
            mw(runs("E1_benchmark", i, f"C_{m}"), runs("E1_benchmark", i, f"EM_{m}"))
            for i in n.index
        ]
        w, red = wilcoxon(c, em), 100 * (em - c) / em
        rho = spearmanr(n, red)
        rows.append({
            "Move": NAME[m], "W": w.statistic, "p": w.pvalue, "Ctrl. better": int((c < em).sum()),
            "Win/tie/loss": "{}/{}/{}".format(*count(c, em, p)),
            "Median reduction (%)": red.median(), "Median EM/ctrl.": (em / c).median(),
            "rho": rho.correlation, "p(rho)": rho.pvalue,
        })  # fmt: skip
    save(pd.DataFrame(rows), "E1_controlled_vs_EM", index=False)


def winners():
    best = AVG[CTRL].idxmin(axis=1).str[2:]
    t = pd.DataFrame({"Instances": size_class.value_counts().sort_index()})
    t["Winners"] = by_size(best).apply(
        lambda s: "; ".join(f"{k} x{v}" for k, v in s.value_counts().items())
    )
    rank = by_size(AVG[CTRL].rank(axis=1)).mean()
    t["Best by mean rank"] = rank.idxmin(axis=1).str[2:]
    for m in MOVES:
        red = 100 * (AVG[f"EM_{m}"] - AVG[f"C_{m}"]) / AVG[f"EM_{m}"]
        t[f"Median reduction {m} (%)"] = by_size(red).median()
    save(t, "E1_winner_by_size")


def lengths_and_times():
    t = AVG[EM4 + CTRL + ["CEM"]].copy()
    t.insert(0, "n", n)
    save(t, "E1_mean_lengths")
    ratio = pd.concat([TIME[f"EM_{m}"] / TIME[f"C_{m}"] for m in MOVES], axis=1).mean(axis=1)
    save(
        pd.DataFrame({
            "EM time (s)": by_size(TIME[EM4].mean(axis=1)).mean(),
            "Ctrl. time (s)": by_size(TIME[CTRL].mean(axis=1)).mean(),
            "Ratio": by_size(ratio).mean(),
            "EM conv. gen.": by_size(CONV[EM4].mean(axis=1)).mean(),
            "Ctrl. conv. gen.": by_size(CONV[CTRL].mean(axis=1)).mean(),
        }),
        "E1_run_time",
    )
    a = e1[e1.Instance == "a280"].set_index("Variant")
    save(a[["Best", "Avg", "Std", "AvgConvGen", "AvgTime"]], "E1_a280")


def gaps():
    save(
        pd.DataFrame({
            "n": n,
            "BKS": pd.Series(BKS),
            "Best ctrl. (%)": {i: gap(BEST.loc[i, CTRL].min(), i) for i in n.index},
            "CEM (%)": {i: gap(BEST.loc[i, "CEM"], i) for i in n.index},
            "Best EM (%)": {i: gap(BEST.loc[i, EM4].min(), i) for i in n.index},
        }).loc[INSTANCES],
        "E1_gap_to_best_known",
    )


def cem():
    rows, red = [], {}
    for v in ["EM_swap", "C_swap"]:
        red[v] = 100 * (AVG[v] - AVG["CEM"]) / AVG[v]
        w = wilcoxon(AVG["CEM"], AVG[v])
        rows.append({
            "CEM vs": v, "CEM shorter": int((AVG["CEM"] < AVG[v]).sum()),
            "Median reduction (%)": red[v].median(), "W": w.statistic, "p": w.pvalue,
        })  # fmt: skip
    save(pd.DataFrame(rows), "E1_CEM_tests", index=False)
    best = AVG[CTRL].min(axis=1)
    nine = AVG[CTRL + EM4 + ["CEM"]]
    save(
        pd.DataFrame({
            "Instances": size_class.value_counts().sort_index(),
            "vs EM swap (%)": by_size(red["EM_swap"]).median(),
            "vs ctrl. swap (%)": by_size(red["C_swap"]).median(),
            "vs best ctrl. (%)": by_size(100 * (best - AVG["CEM"]) / best).median(),
            "Rank of 9": by_size(nine.rank(axis=1)["CEM"]).mean(),
            "Wins": by_size(nine.idxmin(axis=1) == "CEM").sum(),
        }),
        "E1_CEM_by_size",
    )
    e5 = summary("E5_CEM_high_rate", "ALL_CEM_summary_*.csv").set_index("Instance").loc[INSTANCES]
    r = 100 * (AVG["CEM"] - e5.Avg) / AVG["CEM"]
    print(f"\nE5: CEM with p_m = 0.05 shorter on {(r > 0).sum()} of 30, median {r.median():.1f}%")


def long_budgets():
    rows = []
    for exp in ["E3_long_budget", "E4_large_population"]:
        for i in ["d493", "u574"]:
            for m in MOVES:
                em, c = runs(exp, i, f"EM_{m}"), runs(exp, i, f"C_{m}")
                rows.append({
                    "Experiment": exp[:2], "Instance": i, "Move": NAME[m], "EM mean": em.mean(),
                    "Ctrl. mean": c.mean(), "EM/ctrl.": em.mean() / c.mean(), "p": mw(em, c),
                    "Best ctrl. gap (%)": gap(c.min(), i), "Best EM gap (%)": gap(em.min(), i),
                })  # fmt: skip
    save(pd.DataFrame(rows), "E3_E4_controlled_vs_EM", index=False)


def move_statistics():
    d = pd.read_csv(one("E3_long_budget", "DIAG_*.csv"))
    d = d[(d.Gen > 1) & d.Variant.isin(C4)]
    s = d.groupby(["Instance", "Gen", "Variant"])[["Attempts", "Accepted", "GainSum"]].sum()
    s["Accepted (%)"] = 100 * s.Accepted / s.Attempts
    s["Gain per accepted"] = s.GainSum / s.Accepted.replace(0, np.nan)
    save(s[["Accepted (%)", "Gain per accepted"]].unstack(), "E3_move_statistics")


if __name__ == "__main__":
    controlled_vs_em()
    winners()
    lengths_and_times()
    gaps()
    cem()
    long_budgets()
    move_statistics()
