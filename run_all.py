"""All results in the write-up. Run:  python run_all.py

Writes results/*.csv, results/*.json and figures/*.png. Takes a few minutes
on a laptop. Every number in the write-up comes from this file.
"""

import json
import os
import time

import numpy as np

from src.cohort import make_cohort, subset
from src.kinetics import Regimen, simulate_week, TURNOVER_MIN
from src.risk import excess_risk, ANCHORS
from src import allocate as al

SEED = 20261227
N = 500
DT = 1.0
WEEKS = 4

MENU = [Regimen(1, 4),
        Regimen(2, 2), Regimen(2, 2.5), Regimen(2, 3), Regimen(2, 3.5),
        Regimen(2, 4), Regimen(2, 4.5),
        Regimen(3, 2), Regimen(3, 2.5), Regimen(3, 3), Regimen(3, 3.5),
        Regimen(3, 4), Regimen(3, 4.5),
        Regimen(4, 2.5), Regimen(4, 3), Regimen(4, 3.5)]
STANDARD = Regimen(3, 4)           # what the clinic does when nothing is broken

os.makedirs("results", exist_ok=True)
os.makedirs("figures", exist_ok=True)
R_OUT = {}


def build(p, menu=MENU, anchors=None, **kw):
    """Risk matrix and cost vector for a cohort."""
    R = np.zeros((p["n"], len(menu)))
    for j, reg in enumerate(menu):
        res = simulate_week(p, reg, dt=DT, n_weeks=WEEKS, **kw)
        R[:, j] = excess_risk(res, anchors=anchors)
    return R, al.costs(menu)


def clinical(p, menu, choice):
    """Clinical read-outs of one plan, not the index: who is left in danger."""
    out = dict(k_over_65=0.0, ufr_over_13=0.0, std_under_12=0.0)
    n = p["n"]
    for j in np.unique(choice):
        idx = choice == j
        q = subset(p, idx)
        r = simulate_week(q, menu[j], dt=DT, n_weeks=WEEKS)
        out["k_over_65"] += np.sum(r["pre_k_max"] > 6.5)
        out["ufr_over_13"] += np.sum(r["ufr_max"] > 13)
        out["std_under_12"] += np.sum(r["std_ktv"] < 1.2)
    return {k: 100.0 * v / n for k, v in out.items()}


# ---------------------------------------------------------------------------
def experiment_budget(p, R, c):
    """The main result: harm against capacity, for every allocation rule."""
    full = STANDARD.station_hours * p["n"]
    rows = []
    rows_struct = {}
    for frac in [1.0, 0.95, 0.9, 0.85, 0.8, 0.75, 0.7, 0.65, 0.6, 0.55, 0.5, 0.45, 0.4]:
        B = full * frac
        rec = dict(frac=frac, budget=B, hours_per_patient=B / p["n"])

        U = al.best_uniform(R, c, B)
        if U is not None:
            ru = R[:, U["regimen_index"]]
            rec.update(uniform=MENU[U["regimen_index"]].label(),
                       uniform_mean=ru.mean(), uniform_p90=np.percentile(ru, 90),
                       uniform_max=ru.max())
        L = al.lagrangian(R, c, B)
        rl = R[np.arange(p["n"]), L["choice"]]
        rec.update(opt_mean=rl.mean(), opt_p90=np.percentile(rl, 90),
                   opt_max=rl.max(), lam=L["lam"], gap_per_patient=L["gap"] / p["n"])

        M = al.minimax(R, c, B)
        rm = R[np.arange(p["n"]), M["choice"]]
        rec.update(minimax_mean=rm.mean(), minimax_max=rm.max(), minimax_cap=M["cap"])

        F = al.floor_then_optimise(R, c, B, M["cap"] * 1.25)
        rf = R[np.arange(p["n"]), F["choice"]]
        rec.update(floor_mean=rf.mean(), floor_max=rf.max())

        K = al.rule_rkf_first(R, c, B, p, MENU)
        rec.update(rkf_rule_mean=K["total"] / p["n"])
        LO = al.lottery(R, c, B, seed=3)
        rec.update(lottery_mean=LO["total"] / p["n"])

        if U is not None:
            rec["gain_vs_uniform_pct"] = 100 * (1 - rec["opt_mean"] / rec["uniform_mean"])
            rec["floor_gain_vs_uniform_pct"] = 100 * (1 - rec["floor_mean"] / rec["uniform_mean"])
            rec["cost_of_floor_pct"] = 100 * (rec["floor_mean"] / rec["opt_mean"] - 1)
        rows.append(rec)

        if abs(frac - 0.7) < 1e-9 or abs(frac - 0.85) < 1e-9:
            rows_struct[frac] = dict(
                optimal=[MENU[j].label() for j in L["choice"]],
                floor=[MENU[j].label() for j in F["choice"]],
                uniform=MENU[U["regimen_index"]].label() if U else None,
                clin_opt=clinical(p, MENU, L["choice"]),
                clin_floor=clinical(p, MENU, F["choice"]),
                clin_uniform=clinical(p, MENU, np.full(p["n"], U["regimen_index"])) if U else None,
            )
        print("  %3.0f%% capacity: uniform %-7s %.3f | optimal %.3f | floor %.3f | worst %.2f -> %.2f"
              % (100 * frac, rec.get("uniform", "-"), rec.get("uniform_mean", np.nan),
                 rec["opt_mean"], rec["floor_mean"], rec.get("uniform_max", np.nan),
                 rec["floor_max"]))
    R_OUT["budget"] = rows
    R_OUT["structure"] = rows_struct
    return rows


# ---------------------------------------------------------------------------
def experiment_frequency(p):
    """Frequency against length at matched weekly hours."""
    rows = []
    for wh in [12.0, 10.5, 9.0, 7.5, 6.0, 4.5]:
        best = {}
        for n_s in (1, 2, 3, 4):
            h = wh / n_s
            if h < 1.5 or h > 5.0:
                continue
            reg = Regimen(n_s, round(h, 3))
            r = excess_risk(simulate_week(p, reg, dt=DT, n_weeks=WEEKS)).mean()
            best[n_s] = float(r)
        rows.append(dict(weekly_hours=wh, by_frequency=best,
                         best_n=int(min(best, key=best.get))))
        print("  %4.1f weekly hours -> " % wh
              + ", ".join("%dx%.2fh %.3f" % (k, wh / k, v) for k, v in best.items())
              + "   best: %d sessions" % rows[-1]["best_n"])
    R_OUT["frequency"] = rows
    return rows


# ---------------------------------------------------------------------------
def experiment_exactness(p, R, c):
    """Is the priced solution the true optimum? Check against exact DP."""
    full = STANDARD.station_hours * p["n"]
    rows = []
    for frac in (0.85, 0.7, 0.55):
        for m in (40, 80):
            idx = np.arange(m)
            Rs, B = R[idx], full * frac * m / p["n"]
            L = al.lagrangian(Rs, c, B)
            D = al.exact_dp(Rs, c, B, grid=0.25)
            gap = (L["total"] - D["total"]) / max(abs(D["total"]), 1e-12) * 100
            rows.append(dict(frac=frac, n=m, priced=L["total"], exact=D["total"],
                             gap_pct=gap, dual_bound=L["bound"]))
            print("  %d patients at %.0f%% capacity: priced %.4f, exact optimum %.4f, gap %.3f%%"
                  % (m, 100 * frac, L["total"], D["total"], gap))
    R_OUT["exactness"] = rows
    return rows


# ---------------------------------------------------------------------------
def experiment_information(p, R, c):
    """What if the clinic only knows rough numbers about each patient?"""
    full = STANDARD.station_hours * p["n"]
    B = full * 0.7
    rng = np.random.default_rng(7)
    rows = []
    truth = al.lagrangian(R, c, B)
    best = R[np.arange(p["n"]), truth["choice"]].mean()
    U = al.best_uniform(R, c, B)
    base = R[:, U["regimen_index"]].mean()

    def evaluate(choice):
        return R[np.arange(p["n"]), choice].mean()

    for noise in (0.0, 0.10, 0.25, 0.50):
        q = dict(p)
        for key in ("gain", "k_diet", "k_in", "Kru", "V", "G", "weight"):
            q[key] = p[key] * np.exp(rng.normal(0, noise, p["n"]))
        Rn, _ = build(q)
        ch = al.lagrangian(Rn, c, B)["choice"]
        got = evaluate(ch)
        rows.append(dict(kind="noise", level=noise, mean_risk=float(got),
                         captured=float((base - got) / (base - best))))
        print("  parameters known to %.0f%%: risk %.3f, %.0f%% of the full benefit"
              % (100 * (1 - noise), got, 100 * rows[-1]["captured"]))

    # only three numbers from the chart: weight gain, potassium, urine output
    q = dict(p)
    med = {k: float(np.median(p[k])) for k in ("V", "G", "koa", "qb", "npna")}
    for k, v in med.items():
        q[k] = np.full(p["n"], v)
    q["V"] = 0.55 * p["weight"] * 1000.0
    q["G"] = med["npna"] * p["weight"] * 0.16 * 0.8 * 1000 / 1440
    Rn, _ = build(q)
    ch = al.lagrangian(Rn, c, B)["choice"]
    got = evaluate(ch)
    rows.append(dict(kind="chart_only", level=None, mean_risk=float(got),
                     captured=float((base - got) / (base - best))))
    print("  only weight, weight gain, potassium and urine output known: risk %.3f, %.0f%% of the benefit"
          % (got, 100 * rows[-1]["captured"]))
    R_OUT["information"] = rows
    return rows


# ---------------------------------------------------------------------------
def experiment_sensitivity(p, R, c):
    """Does anything above survive the assumptions being wrong?"""
    full = STANDARD.station_hours * p["n"]
    B = full * 0.7
    rows = []

    def one(tag, Rv, pv=None, cv=None):
        cc = c if cv is None else cv
        U = al.best_uniform(Rv, cc, B)
        L = al.lagrangian(Rv, cc, B)
        M = al.minimax(Rv, cc, B)
        F = al.floor_then_optimise(Rv, cc, B, M["cap"] * 1.25)
        u = Rv[:, U["regimen_index"]].mean()
        o = Rv[np.arange(len(Rv)), L["choice"]].mean()
        f = Rv[np.arange(len(Rv)), F["choice"]].mean()
        rec = dict(tag=tag, uniform=float(u), optimal=float(o), floor=float(f),
                   gain_pct=float(100 * (1 - o / u)),
                   floor_gain_pct=float(100 * (1 - f / u)),
                   floor_cost_pct=float(100 * (f / o - 1)),
                   worst_uniform=float(Rv[:, U["regimen_index"]].max()),
                   worst_floor=float(Rv[np.arange(len(Rv)), F["choice"]].max()))
        rows.append(rec)
        print("  %-34s optimal beats uniform by %5.1f%%, floor by %5.1f%%, floor costs %4.1f%%"
              % (tag, rec["gain_pct"], rec["floor_gain_pct"], rec["floor_cost_pct"]))

    one("base case", R)

    for key in ("UF_HR", "K_HR", "K_ACUTE", "URE_HR", "FLUID_HR"):
        for mul, name in ((0.5, "halved"), (2.0, "doubled")):
            a = dict(ANCHORS)
            a[key] = 1.0 + (a[key] - 1.0) * mul
            Rv, _ = build(p, anchors=a)
            one("%s %s" % (key, name), Rv)

    # an additive index instead of a multiplicative one
    class AddRisk:
        pass

    def add_risk(res, anchors=None):
        tot, comp = excess_risk(res, components=True)
        return sum(comp.values())
    Rv = np.zeros_like(R)
    for j, reg in enumerate(MENU):
        Rv[:, j] = add_risk(simulate_week(p, reg, dt=DT, n_weeks=WEEKS))
    one("additive index, not multiplicative", Rv)

    # behavioural response
    for kr in (0.0, 0.15, 0.35):
        q = dict(p)
        q["k_response"] = kr
        Rv, _ = build(q)
        one("potassium response %.2f" % kr, Rv)

    # cohort composition
    for rkf in (0.15, 0.65):
        q = make_cohort(N, seed=SEED, rkf_prevalence=rkf)
        Rv, _ = build(q)
        one("residual kidney function %.0f%%" % (100 * rkf), Rv)

    # turnover time between patients
    import src.kinetics as K
    for t in (20.0, 70.0):
        old = K.TURNOVER_MIN
        K.TURNOVER_MIN = t
        menu2 = [Regimen(r.n, r.hours) for r in MENU]
        cv = np.array([r.n * (r.hours + t / 60.0) for r in menu2])
        one("turnover %.0f min" % t, R, cv=cv)
        K.TURNOVER_MIN = old

    # different cohorts
    gains = []
    for s in range(5):
        q = make_cohort(N, seed=SEED + 100 + s)
        Rv, _ = build(q)
        U = al.best_uniform(Rv, c, B)
        L = al.lagrangian(Rv, c, B)
        gains.append(100 * (1 - Rv[np.arange(N), L["choice"]].mean()
                            / Rv[:, U["regimen_index"]].mean()))
    print("  five fresh cohorts: optimal beats uniform by %.1f to %.1f%%"
          % (min(gains), max(gains)))
    rows.append(dict(tag="cohort resampling", gain_range=[float(min(gains)), float(max(gains))]))
    R_OUT["sensitivity"] = rows
    return rows


# ---------------------------------------------------------------------------
def main():
    t0 = time.time()
    p = make_cohort(N, seed=SEED)
    print("cohort of %d patients, seed %d" % (p["n"], SEED))
    print("\n1. risk of every regimen for every patient")
    R, c = build(p)
    np.save("results/risk_matrix.npy", R)

    print("\n2. harm against capacity")
    experiment_budget(p, R, c)

    print("\n3. frequency against length at matched weekly hours")
    experiment_frequency(p)

    print("\n4. is the priced plan the true optimum?")
    experiment_exactness(p, R, c)

    print("\n5. how much does the clinic need to know?")
    experiment_information(p, R, c)

    print("\n6. sensitivity")
    experiment_sensitivity(p, R, c)

    R_OUT["meta"] = dict(seed=SEED, n=N, dt=DT, weeks=WEEKS,
                         menu=[r.label() for r in MENU],
                         costs=[float(x) for x in c],
                         turnover_min=TURNOVER_MIN,
                         runtime_s=time.time() - t0)
    with open("results/results.json", "w") as f:
        json.dump(R_OUT, f, indent=1, default=float)

    import csv
    with open("results/budget_curve.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(R_OUT["budget"][0].keys()))
        w.writeheader()
        w.writerows(R_OUT["budget"])
    print("\ndone in %.0f s -> results/results.json" % (time.time() - t0))


if __name__ == "__main__":
    main()
