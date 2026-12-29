"""Independent check of the E1R and E16 statistics.

Recomputes the counts, median gaps and winners from the raw run files without common.py, with its
own exact Wilcoxon signed-rank test (scipy only where differences are tied or zero), and compares
them with the CSV files written by tables_settings.py.
"""

import csv
import os
import statistics
import sys

from scipy.stats import wilcoxon

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOVES = {"swap": "Swap", "2opt": "2-opt", "rev": "Reversion", "ins": "Insertion", "oropt": "Or-opt"}


def table(name):
    with open(os.path.join(ROOT, "results", name + ".csv")) as f:
        return list(csv.DictReader(f))


def runs(exp, inst, var):
    with open(os.path.join(ROOT, "data", exp, inst, f"{inst}_{var}_runs.csv")) as f:
        r = {int(row["Run"]): float(row["Best"]) for row in csv.DictReader(f)}
    assert sorted(r) == list(range(1, 31)), (exp, inst, var)
    return [r[k] for k in range(1, 31)]


def signed_rank(a, b):
    d = [x - y for x, y in zip(a, b)]
    if not any(d):
        return 1.0
    size = sorted(abs(x) for x in d)
    if 0 in size or len(set(size)) < len(size):
        return wilcoxon(a, b).pvalue
    plus = sum(size.index(abs(x)) + 1 for x in d if x > 0)
    m = len(d)
    ways = [1] + [0] * (m * (m + 1) // 2)
    for rank in range(1, m + 1):
        for s in range(len(ways) - 1, rank - 1, -1):
            ways[s] += ways[s - rank]
    low = min(plus, len(ways) - 1 - plus)
    return min(1.0, 2 * sum(ways[: low + 1]) / 2**m)


def holm(p):
    result, last = {}, 0.0
    for k, i in enumerate(sorted(p, key=p.get)):
        last = max(last, min(1.0, (len(p) - k) * p[i]))
        result[i] = last
    return result


checked = errors = 0


def check(label, mine, stored):
    global checked, errors
    checked += 1
    same = abs(mine - float(stored)) < 1e-6 if isinstance(mine, float) else str(mine) == stored
    if not same:
        errors += 1
        print("MISMATCH", label, mine, stored)


gaps = {r[""]: r for r in table("E1R_median_gap")}
bks = {r[""]: float(r["BKS"]) for r in table("E1_gap_to_best_known")}
counts = {r["Move"]: r for r in table("controlled_vs_EM_all_settings") if r["Setting"] == "E1R"}
med = {}
for i in bks:
    for m in MOVES:
        for rule in ["C", "EM"]:
            med[i, f"{rule}_{m}"] = statistics.median(runs("E1R_euc", i, f"{rule}_{m}"))
        check(f"gap {i} {m}", 100 * (med[i, f"C_{m}"] / bks[i] - 1), gaps[i][f"C_{m}"])
for m, name in MOVES.items():
    p = holm(
        {i: signed_rank(runs("E1R_euc", i, f"C_{m}"), runs("E1R_euc", i, f"EM_{m}")) for i in bks}
    )
    win = sum(p[i] < 0.05 and med[i, f"C_{m}"] < med[i, f"EM_{m}"] for i in bks)
    loss = sum(p[i] < 0.05 and med[i, f"C_{m}"] > med[i, f"EM_{m}"] for i in bks)
    ratio = statistics.median(
        (med[i, f"EM_{m}"] - bks[i]) / (med[i, f"C_{m}"] - bks[i]) for i in bks
    )
    for key, value in [("Win", win), ("Tie", 30 - win - loss), ("Loss", loss), ("Ratio", ratio)]:
        check(f"C vs EM {m} {key}", value, counts[name][key])
p = holm({i: signed_rank(runs("E1R_euc", i, "C_oropt"), runs("E1R_euc", i, "C_2opt")) for i in bks})
for r in table("E1R_oropt_vs_2opt"):
    i = r["Instance"]
    better = "or-opt" if med[i, "C_oropt"] < med[i, "C_2opt"] else "2-opt"
    check(f"or-opt vs 2-opt {i}", better if p[i] < 0.05 else "tie", r["Better"])
for r in table("E16_vs_E1R_winners"):
    i, four = r["Instance"], ["C_swap", "C_ins", "C_2opt", "C_oropt"]
    man = {v: statistics.median(runs("E16_man_random", i, v)) for v in four}
    check(f"Manhattan winner {i}", min(man, key=man.get), r["Manhattan"])
    check(f"Euclidean winner {i}", min(four, key=lambda v: med[i, v]), r["Rounded Euclidean"])
print(f"{checked} values checked, {errors} mismatches")
sys.exit(errors > 0)
