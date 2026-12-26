"""Figures for the write-up. Run:  python make_figures.py"""

import json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.cohort import make_cohort
from src.kinetics import Regimen
from src.sheet_model import outputs
from src.risk import excess_risk
from src import allocate as al

BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"
INK, INK2, GRID = "#191919", "#666666", "#e4e4e4"
plt.rcParams.update({
    "figure.facecolor": "white", "axes.facecolor": "white",
    "font.size": 10.5, "font.family": "DejaVu Sans",
    "axes.edgecolor": GRID, "axes.labelcolor": INK2, "text.color": INK,
    "xtick.color": INK2, "ytick.color": INK2,
    "axes.spines.top": False, "axes.spines.right": False,
    "grid.color": GRID, "grid.linewidth": 0.8,
})

MENU = [Regimen(1, 4), Regimen(2, 2), Regimen(2, 2.5), Regimen(2, 3), Regimen(2, 3.5),
        Regimen(2, 4), Regimen(2, 4.5), Regimen(3, 2), Regimen(3, 2.5), Regimen(3, 3),
        Regimen(3, 3.5), Regimen(3, 4), Regimen(3, 4.5), Regimen(4, 2.5), Regimen(4, 3),
        Regimen(4, 3.5)]


def tidy(ax, ylab=None, xlab=None):
    ax.grid(axis="y", zorder=0)
    ax.set_axisbelow(True)
    if ylab:
        ax.set_ylabel(ylab)
    if xlab:
        ax.set_xlabel(xlab)


def fig_budget(p, R, c):
    full = Regimen(3, 4).station_hours * p["n"]
    fr = np.arange(0.40, 1.001, 0.025)
    uni, opt, flo, uw, fw = [], [], [], [], []
    for f in fr:
        B = full * f
        U = al.best_uniform(R, c, B)
        L = al.lagrangian(R, c, B)
        M = al.minimax(R, c, B)
        F = al.floor_then_optimise(R, c, B, M["cap"] * 1.25)
        ru = R[:, U["regimen_index"]]
        rl = R[np.arange(p["n"]), L["choice"]]
        rf = R[np.arange(p["n"]), F["choice"]]
        uni.append(ru.mean()); opt.append(rl.mean()); flo.append(rf.mean())
        uw.append(ru.max()); fw.append(rf.max())

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6))
    x = fr * 100
    for ax, series, title in (
            (axes[0], [(uni, BLUE, "one rule for everybody"),
                       (flo, AQUA, "priced plan, floor or no floor")],
             "The average patient"),
            (axes[1], [(uw, BLUE, "one rule for everybody"),
                       (fw, AQUA, "priced plan inside a floor")],
             "The worst patient")):
        for y, col, lab in series:
            ax.plot(x, y, color=col, lw=2, solid_capstyle="round")
            ax.annotate(lab, (x[0], y[0]), xytext=(4, 0), textcoords="offset points",
                        color=col, fontsize=9.5, va="center", ha="left")
        ax.set_yscale("log")
        ax.set_title(title, color=INK, fontsize=11.5, loc="left", pad=10)
        tidy(ax, "expected harm (risk index)", "capacity left, % of a normal week")
        ax.invert_xaxis()
    axes[0].annotate("the floor costs so little that the two\npriced lines sit on top of each other",
                     (0.03, 0.80), xycoords="axes fraction", color=INK2, fontsize=9)
    fig.suptitle("Harm left behind, as a clinic loses capacity",
                 x=0.012, ha="left", fontsize=13.5, color=INK)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig("figures/fig1_capacity.png", dpi=180)
    print("  figures/fig1_capacity.png")


def fig_crossover(p):
    sh = np.arange(5.0, 15.1, 0.5)
    fig, ax = plt.subplots(figsize=(7.6, 4.8))
    names = {1: "one session a week", 2: "two sessions", 3: "three sessions", 4: "four sessions"}
    for n, col in ((1, YELLOW), (2, BLUE), (3, ORANGE), (4, AQUA)):
        xs, ys = [], []
        for s in sh:
            h = s / n - 0.75
            if h < 1.0 or h > 5.0:
                continue
            xs.append(s)
            ys.append(excess_risk(outputs(p, Regimen(n, round(h, 3)))).mean())
        ax.plot(xs, ys, color=col, lw=2, solid_capstyle="round")
        left = n <= 2
        ax.annotate(names[n], (xs[0] if left else xs[-1], ys[0] if left else ys[-1]),
                    xytext=(-6 if left else 6, 0), textcoords="offset points",
                    color=col, fontsize=9.5, va="center",
                    ha="right" if left else "left")
    ax.set_yscale("log")
    ax.set_xlim(2.0, 18.5)
    tidy(ax, "expected harm (risk index)", "station-hours per patient per week")
    ax.set_title("More sessions, or longer ones?", color=INK, fontsize=13.5, loc="left")
    ax.annotate("above about 11 station-hours a patient, more and shorter\n"
                "sessions win; below it, fewer and longer ones do",
                (0.02, 0.06), xycoords="axes fraction", color=INK2, fontsize=9)
    fig.tight_layout()
    fig.savefig("figures/fig2_crossover.png", dpi=180)
    print("  figures/fig2_crossover.png")


def fig_who(p, R, c):
    full = Regimen(3, 4).station_hours * p["n"]
    B = full * 0.70
    M = al.minimax(R, c, B)
    F = al.floor_then_optimise(R, c, B, M["cap"] * 1.25)
    hours = np.array([MENU[j].n * MENU[j].hours for j in F["choice"]])
    U = al.best_uniform(R, c, B)
    uni_h = MENU[U["regimen_index"]].n * MENU[U["regimen_index"]].hours

    fig, ax = plt.subplots(figsize=(7.8, 4.8))
    rkf = p["Kru"] > 0.5
    jitter = np.random.default_rng(0).normal(0, 0.06, p["n"])
    ax.axhline(uni_h, color=INK2, lw=1.2, ls=(0, (4, 3)))
    ax.annotate("what one rule for everybody gives (%s)" % MENU[U["regimen_index"]].label(),
                (0.985, uni_h), xycoords=("axes fraction", "data"),
                xytext=(0, 6), textcoords="offset points",
                color=INK2, fontsize=9, ha="right")
    for mask, col, lab in ((~rkf, BLUE, "no residual kidney function"),
                           (rkf, ORANGE, "still passes urine")):
        ax.scatter(p["gain_pct_day"][mask], hours[mask] + jitter[mask], s=26,
                   color=col, alpha=0.85, linewidths=0.8, edgecolors="white", zorder=3)
        ax.scatter([], [], s=30, color=col, label=lab)
    ax.legend(frameon=False, fontsize=9.5, loc="upper left")
    tidy(ax, "hours on the machine the plan gives them",
         "fluid gained between sessions, % of body weight a day")
    ax.set_title("Who the plan gives time to, at 70 percent capacity",
                 color=INK, fontsize=13.5, loc="left")
    fig.tight_layout()
    fig.savefig("figures/fig3_who.png", dpi=180)
    print("  figures/fig3_who.png")


if __name__ == "__main__":
    p = make_cohort(500, seed=20261227)
    R = np.column_stack([excess_risk(outputs(p, r)) for r in MENU])
    c = al.costs(MENU)
    fig_budget(p, R, c)
    fig_crossover(p)
    fig_who(p, R, c)
