"""The five plotted figures of the report. Writes PNG files to figures/. The flowchart is drawn in
report/Project_Report.tex."""

import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

from common import C3, C4, FIGURES, INSTANCES, N, NAME, one, runs, winner

COL = {"swap": "#D55E00", "ins": "#0072B2", "2opt": "#009E73", "rev": "#CC79A7"}
MARK = {"swap": "o", "ins": "s", "2opt": "^", "rev": "D"}
ORDER = ["swap", "ins", "2opt", "rev"]
GROUPED = ["pr226", "p654", "fl1400"]
BASE = {
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "axes.axisbelow": True,
}
SMALL = {**BASE, "font.size": 9, "grid.color": "#e5e5e5", "grid.linewidth": 0.6}
LARGE = {**BASE, "font.size": 10, "grid.color": "#e6e6e6", "grid.linewidth": 0.7}
n = np.array([N[i] for i in INSTANCES])


def save(fig, name, **kw):
    fig.savefig(os.path.join(FIGURES, name + ".png"), dpi=300, **kw)
    plt.close(fig)


def log_size_axis(ax):
    ticks = (50, 100, 200, 500, 1000, 2000)
    ax.set_xscale("log")
    ax.set_xticks(ticks)
    ax.set_xticklabels([str(t) for t in ticks])
    ax.minorticks_off()
    ax.set_xlabel("Number of cities $n$")


def plain_numbers(axis):
    axis.set_major_formatter(mt.FuncFormatter(lambda v, _: f"{v:g}"))
    axis.set_minor_formatter(mt.NullFormatter())


def moves():
    """Figure 2: the moves on a tour of eight cities."""
    angle = np.pi / 2 - np.arange(8) * 2 * np.pi / 8
    xy = np.c_[np.cos(angle), np.sin(angle)]
    base = list(range(8))
    tours = {
        "Swap": [0, 1, 5, 3, 4, 2, 6, 7],
        "Insertion": [0, 1, 3, 4, 5, 2, 6, 7],
        "2-opt": [0, 1, 4, 3, 2, 5, 6, 7],
    }

    def edges(t):
        return {frozenset((t[i], t[(i + 1) % 8])) for i in range(8)}

    fig, axs = plt.subplots(1, 3, figsize=(6.6, 2.5))
    for ax, (name, t) in zip(axs, tours.items()):
        old, new = edges(base), edges(t)
        for group, style in [
            (old & new, dict(c="#aaaaaa", lw=1.2)),
            (old - new, dict(c=COL["swap"], lw=1.4, ls="--")),
            (new - old, dict(c=COL["2opt"], lw=2)),
        ]:
            for e in group:
                ax.plot(*xy[list(e)].T, **style)
        ax.scatter(*xy.T, s=110, c=COL["ins"], zorder=3)
        for k, (x, y) in enumerate(xy):
            ax.text(x, y, str(k + 1), color="white", ha="center", va="center", fontsize=7, zorder=4)
        ax.set_title(f"{name}\n{len(old - new)} removed, {len(new - old)} added", fontsize=8.5)
        ax.set_aspect("equal")
        ax.axis("off")
    handles = [
        Line2D([], [], c=COL["swap"], ls="--"),
        Line2D([], [], c=COL["2opt"], lw=2),
        Line2D([], [], c="#aaaaaa"),
    ]
    fig.tight_layout(rect=(0, 0.1, 1, 1))
    labels = ["edge removed", "edge added", "unchanged"]
    fig.legend(handles, labels, ncol=3, frameon=False, loc="lower center", fontsize=7.5)
    save(fig, "fig2_moves", bbox_inches="tight")


def ratio():
    """Figure 3: EM-to-controlled ratio of the mean lengths in E1."""
    fig, ax = plt.subplots(figsize=(6.3, 3.0))
    for m in ORDER:
        r = [
            runs("E1_benchmark", i, f"EM_{m}").mean() / runs("E1_benchmark", i, f"C_{m}").mean()
            for i in INSTANCES
        ]
        style = dict(s=26, marker=MARK[m], c=COL[m], edgecolor="white", lw=0.5, zorder=3)
        ax.scatter(n, r, label=NAME[m], **style)
    ax.axhline(1, ls="--", c="#333", lw=1)
    log_size_axis(ax)
    ax.set_yscale("log")
    ax.set_yticks([1, 1.5, 2, 3])
    ax.set_yticklabels(["1", "1.5", "2", "3"])
    ax.minorticks_off()
    ax.set_ylabel("EM ÷ controlled (mean length)")
    ax.legend(ncol=4, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.2))
    save(fig, "fig3_ratio_vs_n", bbox_inches="tight")


def winners_by_size():
    """Figure 4: winning controlled move of every instance in E1."""
    row = {"swap": 2, "ins": 1, "2opt": -0.08, "rev": 0.08}
    best = np.array([winner("E1_benchmark", i, C4)[2:] for i in INSTANCES])
    fig, ax = plt.subplots(figsize=(6.3, 2.6))
    ax.axvspan(150, 280, color="#f0e442", alpha=0.35, lw=0)
    ax.axvline(480, ls="--", c="#333", lw=1)
    for m in ["swap", "2opt", "rev", "ins"]:
        x = n[best == m]
        style = dict(s=40, marker=MARK[m], c=COL[m], edgecolor="white", lw=0.5, zorder=3)
        ax.scatter(x, np.full(len(x), row[m]), label=NAME[m], **style)
    ax.set_yticks([0, 1, 2])
    ax.set_yticklabels(["2-opt / reversion", "insertion", "swap"])
    ax.set_ylim(-0.5, 2.85)
    ax.text(205, 2.42, "predicted\n150–280", ha="center", fontsize=7.5, color="#6b5d00")
    ax.text(500, 1.45, "predicted ≈ 480", fontsize=7.5, color="#333")
    log_size_axis(ax)
    ax.legend(ncol=4, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.28))
    save(fig, "fig4_winners_vs_n", bbox_inches="tight")


def move_statistics():
    """Figure 10 of the analysis: acceptance and gain per accepted move in E3."""
    d = pd.read_csv(one("E3_long_budget", "DIAG_*.csv"))
    d = d[(d.Gen > 1) & d.Variant.isin(C4)]
    s = d.groupby(["Instance", "Variant", "Gen"])[["Attempts", "Accepted", "GainSum"]].sum()
    accepted = 100 * s.Accepted / s.Attempts
    gain = s.GainSum / s.Accepted.replace(0, np.nan)
    fig, axs = plt.subplots(2, 2, figsize=(6.6, 4.6), sharex=True)
    for j, inst in enumerate(["d493", "u574"]):
        for m in ORDER:
            a, g = accepted.loc[inst, f"C_{m}"], gain.loc[inst, f"C_{m}"]
            style = dict(c=COL[m], marker=MARK[m], ms=3)
            axs[0, j].plot(a.index, a.where(a > 0), label=NAME[m], **style)
            axs[1, j].plot(g.index, g, **style)
        axs[0, j].set_title(f"{inst} (n = {N[inst]})", fontsize=9)
        axs[1, j].set_xlabel("Generation (end of window)")
    for ax in axs.flat:
        ax.set_xscale("log")
        ax.set_yscale("log")
        plain_numbers(ax.xaxis)
        plain_numbers(ax.yaxis)
    axs[0, 0].set_ylabel("Accepted (% of attempts)")
    axs[1, 0].set_ylabel("Gain per accepted move")
    axs[0, 0].legend(frameon=False, fontsize=7)
    fig.tight_layout()
    save(fig, "fig10_move_stats", bbox_inches="tight")


def winner_strips():
    """Figure 14 of the analysis: winning move per instance in the other settings."""
    panels = [
        (
            "(a) Uniform partner, random start, three budgets",
            [
                ("$G = 2n$", "E7_budget_2n", C3),
                ("$G = 2000$ (E1)", "E1_benchmark", C4),
                ("$G = 7n$", "E7_budget_7n", C3),
            ],
        ),
        (
            "(b) Partner from the 10 nearest cities",
            [
                ("$G = 2n$", "E14_knn_partner_2n", C3),
                ("$G = 2000$", "E14_knn_partner_2000", C3),
            ],
        ),
        (
            "(c) Order crossover and tournament selection, 2000 generations",
            [("OX + tournament", "E12_ox_tournament", C4)],
        ),
        (
            "(d) 2000 generations, different initial populations",
            [
                ("Random (E1)", "E1_benchmark", C4),
                ("Clustered, $k = 10$", "E10_clustered_10", C3),
                ("Clustered, $k = \\sqrt{n}$", "E10_clustered_sqrt", C3),
                ("Clustered, $k = n/30$", "E10_clustered_n30", C3),
                ("Clustered, $k = n/10$", "E10_clustered_n10", C3),
                ("Nearest neighbour", "E8_nn_start", C4),
            ],
        ),
    ]
    k = len(INSTANCES)
    fig, axs = plt.subplots(4, 1, figsize=(10, 8.4), gridspec_kw={"height_ratios": [3, 2, 1, 6]})
    for ax, (title, rows) in zip(axs, panels):
        for y, (_, exp, variants) in enumerate(reversed(rows)):
            for x, i in enumerate(INSTANCES):
                m = winner(exp, i, variants)[2:]
                ax.plot(x, y, MARK[m], color=COL[m], ms=6.5, mec="white", mew=0.6)
        ax.set_yticks(range(len(rows)))
        ax.set_yticklabels([label for label, _, _ in reversed(rows)])
        ax.set_xticks(range(k))
        ax.set_xticklabels(INSTANCES if ax is axs[3] else [""] * k, rotation=90, fontsize=7)
        ax.set_xlim(-0.6, k - 0.4)
        ax.set_ylim(-0.6, len(rows) - 0.4)
        ax.grid(axis="y", visible=False)
        ax.set_title(title, fontsize=10, loc="left")
    for i in GROUPED:
        axs[3].get_xticklabels()[INSTANCES.index(i)].set_fontweight("bold")
    handles = [
        Line2D([], [], marker=MARK[m], color=COL[m], ls="none", ms=7, label=NAME[m]) for m in ORDER
    ]
    fig.legend(handles=handles, loc="lower center", ncol=4, frameon=False, fontsize=9)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    save(fig, "fig14_winner_strips")


if __name__ == "__main__":
    with plt.rc_context(SMALL):
        moves()
        ratio()
        winners_by_size()
        move_statistics()
    with plt.rc_context(LARGE):
        winner_strips()
