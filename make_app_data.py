"""The tables the low code app reads.

The app is built in Looker Studio on a Google Sheet. This writes that sheet's
two tabs as CSV, from exactly the same cohort, menu and model the workbook
uses, so the app and the workbook cannot disagree. Nothing here is a new
model; it is the same numbers laid out long instead of wide, because a
no code tool filters rows and cannot walk a ladder of columns.

Twenty capacity levels are written out, one for each price on the workbook's
price ladder. At run time the app works out the clinic's station-hours from
the three inputs a judge sets and shows the level that fits inside them.
"""

import csv
import numpy as np

from src.cohort import make_cohort
from src.kinetics import Regimen
from src.sheet_model import risk as sheet_risk
from make_workbook import N_PATIENTS, SEED, OPTIONS, LAMBDAS, CAPS

MENU = [Regimen(n=n, hours=h) for n, h in OPTIONS]
NAMES = ["%dx%gh" % (n, h) for n, h in OPTIONS]
COST = np.array([r.station_hours for r in MENU])


def risk_matrix(p):
    R = np.zeros((N_PATIENTS, len(MENU)))
    for i in range(N_PATIENTS):
        pi = {k: (v[i] if hasattr(v, "__len__") else v) for k, v in p.items()}
        for j, reg in enumerate(MENU):
            R[i, j] = sheet_risk(pi, reg)
    return R


def priced(R, lam, allowed=None):
    """Each patient takes the option worth its price. allowed masks a floor."""
    score = R + lam * COST
    if allowed is not None:
        score = np.where(allowed, score, np.inf)
        # a patient no option can keep under the floor falls back to least risk
        dead = ~allowed.any(axis=1)
        if dead.any():
            score[dead] = R[dead]
    return score.argmin(axis=1)


def best_uniform(R, budget):
    """The best single rule everybody gets, that the budget can pay for."""
    fits = [j for j in range(len(MENU)) if COST[j] * N_PATIENTS <= budget]
    if not fits:
        j = int(COST.argmin())
    else:
        j = min(fits, key=lambda j: R[:, j].sum())
    return np.full(N_PATIENTS, j)


def floor_plan(R, budget):
    """Guarantee every patient a floor first, then price what is left."""
    best_cap, allowed = None, None
    for cap in CAPS:
        ok = R <= cap
        need = 0.0
        feasible = True
        for i in range(N_PATIENTS):
            if not ok[i].any():
                feasible = False
                break
            need += COST[ok[i]].min()
        if feasible and need <= budget:
            best_cap, allowed = cap, ok
            break
    if allowed is None:
        return best_uniform(R, budget), float("nan")
    choice = None
    for lam in LAMBDAS:
        j = priced(R, lam, allowed)
        if COST[j].sum() <= budget:
            choice = j
            break
    if choice is None:
        choice = priced(R, LAMBDAS[-1], allowed)
    return choice, best_cap


def main():
    p = make_cohort(N_PATIENTS, seed=SEED)
    R = risk_matrix(p)

    levels = []
    for lam in LAMBDAS:
        j = priced(R, lam)
        levels.append((lam, float(COST[j].sum()), j))

    rows, summary = [], []
    for step, (lam, hours, j_priced) in enumerate(levels, start=1):
        budget = hours
        j_floor, cap = floor_plan(R, budget)
        j_unif = best_uniform(R, budget)
        plans = (("One rule for everybody", j_unif),
                 ("Priced plan", j_priced),
                 ("Priced plan inside a floor", j_floor))
        for label, j in plans:
            risks = R[np.arange(N_PATIENTS), j]
            summary.append(dict(
                step=step, capacity=round(budget, 1), price=lam, plan=label,
                average_risk=round(float(risks.mean()), 4),
                worst_risk=round(float(risks.max()), 4),
                station_hours=round(float(COST[j].sum()), 1),
                floor=("" if label != plans[2][0] else round(cap, 3))))
            for i in range(N_PATIENTS):
                rows.append(dict(
                    step=step, capacity=round(budget, 1), plan=label,
                    patient="P%02d" % (i + 1),
                    weight=round(float(p["weight"][i])),
                    fluid_gain_pct=round(float(p["gain_pct_day"][i]), 2),
                    passes_urine="yes" if p["has_rkf"][i] > 0 else "no",
                    potassium_load=round(float(p["k_in"][i]) * 1440.0, 1),
                    week_given=NAMES[j[i]],
                    treatment_hours=round(float(MENU[j[i]].n * MENU[j[i]].hours), 2),
                    station_hours=round(float(COST[j[i]]), 2),
                    risk=round(float(R[i, j[i]]), 4),
                    risk_under_one_rule=round(float(R[i, j_unif[i]]), 4)))

    with open("app/plan_rows.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    with open("app/plan_summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0]))
        w.writeheader()
        w.writerows(summary)

    print("levels, capacity in station-hours and what each leaves behind")
    for s in summary:
        if s["plan"] == "Priced plan inside a floor":
            u = [x for x in summary
                 if x["step"] == s["step"] and x["plan"] == "One rule for everybody"][0]
            print("  %2d  %7.1f h   one rule %6.2f   floor plan %5.2f   floor %s"
                  % (s["step"], s["capacity"], u["average_risk"],
                     s["average_risk"], s["floor"]))
    print("%d plan rows, %d summary rows" % (len(rows), len(summary)))


if __name__ == "__main__":
    main()
