"""Tables of the other settings: E7, E8, E10, E11, E12, E14, E1R and E16. Writes CSV files to
results/.

E1 to E14 compare variants with the Mann-Whitney test. E1R and E16 start every variant from the
same population for a given seed, so they use the paired Wilcoxon test over the 30 runs with a
Holm correction over the instances.
"""

import numpy as np
import pandas as pd

from common import (
    C3,
    C4,
    INSTANCES,
    MOVES,
    N,
    NAME,
    count,
    gap,
    holm,
    mw,
    runs,
    save,
    signed_rank,
    winner,
)

SETTINGS = {
    "E1_benchmark": C4,
    "E7_budget_2n": C3,
    "E7_budget_7n": C3,
    "E8_nn_start": C4,
    "E10_clustered_10": C3,
    "E10_clustered_sqrt": C3,
    "E10_clustered_n30": C3,
    "E10_clustered_n10": C3,
    "E10_clustered_10_fileorder": C3,
    "E12_ox_tournament": C4,
    "E14_knn_partner_2n": C3,
    "E14_knn_partner_2000": C3,
}


def winners():
    t = pd.DataFrame({e: {i: winner(e, i, v)[2:] for i in INSTANCES} for e, v in SETTINGS.items()})
    t.insert(0, "n", pd.Series(N))
    t = t.loc[INSTANCES]
    save(t, "winners_all_settings")
    save(
        t[list(SETTINGS)].apply(lambda s: s.value_counts()).fillna(0).astype(int).T, "winner_counts"
    )
    last = sum(
        max(C4, key=lambda v: runs("E8_nn_start", i, v).mean()) == "C_swap" for i in INSTANCES
    )
    print(f"\nE8: swap is the worst move on {last} of 30 instances")


def controlled_vs_em():
    rows = []
    for exp, em_exp, c_exp, moves in [
        ("E1", "E1_benchmark", "E1_benchmark", MOVES),
        ("E11", "E11_clustered_em", "E10_clustered_sqrt", ["swap", "2opt", "ins"]),
        ("E12", "E12_ox_tournament", "E12_ox_tournament", MOVES),
    ]:
        for m in moves:
            em = [runs(em_exp, i, f"EM_{m}") for i in INSTANCES]
            c = [runs(c_exp, i, f"C_{m}") for i in INSTANCES]
            a, b = [x.mean() for x in c], [x.mean() for x in em]
            w, t, l = count(a, b, [mw(x, y) for x, y in zip(em, c)])
            ratio = np.median(np.divide(b, a))
            rows.append(dict(Setting=exp, Move=NAME[m], Win=w, Tie=t, Loss=l, Ratio=ratio))
    for m in MOVES + ["oropt"]:
        em = [np.median(runs("E1R_euc", i, f"EM_{m}")) for i in INSTANCES]
        c = [np.median(runs("E1R_euc", i, f"C_{m}")) for i in INSTANCES]
        p = [
            signed_rank(runs("E1R_euc", i, f"C_{m}"), runs("E1R_euc", i, f"EM_{m}"))
            for i in INSTANCES
        ]
        w, t, l = count(c, em, holm(p))
        ratio = np.median([gap(x, i) / gap(y, i) for x, y, i in zip(em, c, INSTANCES)])
        rows.append(dict(Setting="E1R", Move=NAME[m], Win=w, Tie=t, Loss=l, Ratio=ratio))
    save(pd.DataFrame(rows), "controlled_vs_EM_all_settings", index=False)


def rounded_distances():
    """E1R: median gaps, the same winners as E1, and or-opt against 2-opt."""
    five = C4 + ["C_oropt"]
    t = pd.DataFrame(
        {v: {i: gap(np.median(runs("E1R_euc", i, v)), i) for i in INSTANCES} for v in five}
    )
    t.insert(0, "n", pd.Series(N))
    save(t.loc[INSTANCES], "E1R_median_gap")

    def same_class(v):
        return "C_2opt" if v == "C_rev" else v

    same = sum(
        same_class(winner("E1_benchmark", i, C4)) == same_class(winner("E1R_euc", i, C4))
        for i in INSTANCES
    )
    print(f"\nE1R: same winner as E1 on {same} of 30 instances (2-opt and reversion as one)")
    o = [runs("E1R_euc", i, "C_oropt") for i in INSTANCES]
    q = [runs("E1R_euc", i, "C_2opt") for i in INSTANCES]
    p = holm([signed_rank(a, b) for a, b in zip(o, q)])
    a, b = [np.median(x) for x in o], [np.median(x) for x in q]
    result = np.where(p >= 0.05, "tie", np.where(np.less(a, b), "or-opt", "2-opt"))
    r = pd.DataFrame(dict(Instance=INSTANCES, n=[N[i] for i in INSTANCES], p_Holm=p, Better=result))
    save(r, "E1R_oropt_vs_2opt", index=False)


def manhattan():
    """E16: winner (lowest median) under Manhattan and under rounded Euclidean distances."""
    four = ["C_swap", "C_ins", "C_2opt", "C_oropt"]
    rows = []
    for i in INSTANCES:
        w = {
            e: min(four, key=lambda v: np.median(runs(e, i, v)))
            for e in ["E16_man_random", "E1R_euc"]
        }
        a, b = w.values()
        p = [np.nan if a == b else signed_rank(runs(e, i, a), runs(e, i, b)) for e in w]
        rows.append({
            "Instance": i, "n": N[i], "Manhattan": a, "Rounded Euclidean": b, "Same": a == b,
            "p (Manhattan)": p[0], "p (Euclidean)": p[1],
        })  # fmt: skip
    t = pd.DataFrame(rows)
    save(t, "E16_vs_E1R_winners", index=False)
    print(f"\nE16: same winner as E1R on {t.Same.sum()} of 30 instances")


if __name__ == "__main__":
    winners()
    controlled_vs_em()
    rounded_distances()
    manhattan()
