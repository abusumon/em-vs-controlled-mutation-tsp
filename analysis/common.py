import glob
import os
from functools import lru_cache

import numpy as np
import pandas as pd
from scipy.stats import mannwhitneyu, wilcoxon

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
INPUTS = os.path.join(ROOT, "inputs")
RESULTS = os.path.join(ROOT, "results")
FIGURES = os.path.join(ROOT, "figures")
os.makedirs(RESULTS, exist_ok=True)
os.makedirs(FIGURES, exist_ok=True)

# best-known tour lengths of TSPLIB
BKS = dict(
    eil51=426, berlin52=7542, st70=675, kroA100=21282, bier127=118282, ch150=6528,
    pr152=73682, rat195=2323, kroA200=29368, pr226=80369, a280=2579, pr299=48191,
    lin318=42029, pr439=107217, d493=35002, u574=36905, rat575=6773, p654=34643,
    u724=41910, rat783=8806, pr1002=259045, u1060=224094, vm1084=239297, pcb1173=56892,
    d1291=50801, rl1304=252948, rl1323=270199, nrw1379=56638, fl1400=20127, u1432=152970,
)  # fmt: skip
MOVES = ["swap", "2opt", "rev", "ins"]
NAME = {"swap": "Swap", "ins": "Insertion", "2opt": "2-opt", "rev": "Reversion", "oropt": "Or-opt"}
C3 = ["C_swap", "C_ins", "C_2opt"]
C4 = ["C_swap", "C_ins", "C_2opt", "C_rev"]


def size(inst):
    with open(os.path.join(INPUTS, inst + ".tsp")) as f:
        return sum(len(line.split()) == 3 and line.split()[0].isdigit() for line in f)


N = {i: size(i) for i in BKS}
INSTANCES = sorted(BKS, key=N.get)


def one(*parts):
    """The only file that matches the pattern."""
    f = glob.glob(os.path.join(DATA, *parts))
    assert len(f) == 1, parts
    return f[0]


@lru_cache(maxsize=None)
def runs(exp, inst, var):
    """Final tour lengths of all runs; the files list the runs in order."""
    folder = os.path.join(DATA, exp)
    if os.path.isdir(os.path.join(folder, inst)):
        path = os.path.join(folder, inst, f"{inst}_{var}_runs.csv")
    else:
        path = one(exp, f"{inst}_{var}_runs_*.csv")
    return pd.read_csv(path, usecols=["Best"]).Best.values


def mw(a, b):
    return mannwhitneyu(a, b, alternative="two-sided").pvalue


def signed_rank(a, b):
    return wilcoxon(a, b).pvalue if np.any(np.asarray(a) != np.asarray(b)) else 1.0


def holm(p):
    p = np.asarray(p, float)
    order, m = np.argsort(p), len(p)
    adjusted, running = np.empty(m), 0.0
    for k, i in enumerate(order):
        running = max(running, min(1.0, (m - k) * p[i]))
        adjusted[i] = running
    return adjusted


def gap(length, inst):
    return 100 * (length / BKS[inst] - 1)


def winner(exp, inst, variants):
    """Variant with the lowest mean tour length."""
    return min(variants, key=lambda v: runs(exp, inst, v).mean())


def count(better, worse, p):
    """Wins, ties and losses of the first sample at the 5% level."""
    better, worse, sig = np.asarray(better), np.asarray(worse), np.asarray(p) < 0.05
    w, l = int((sig & (better < worse)).sum()), int((sig & (better > worse)).sum())
    return w, len(sig) - w - l, l


def save(df, name, index=True):
    df.to_csv(os.path.join(RESULTS, name + ".csv"), index=index)
    print(f"\n{name}\n" + df.to_string(index=index, float_format=lambda x: f"{x:.4g}"))
