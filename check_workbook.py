"""Recalculate the workbook and check it against the model written in Python.

Run:  python check_workbook.py

Three comparisons:
  1. every kinetic cell of the Model sheet against src/sheet_model.py
  2. the plan the workbook chooses against the same optimisation in Python
  3. the workbook's closed form against the differential-equation simulation

Nothing in the workbook is copied from Python, so these are independent
implementations meeting in the middle.
"""

import json
import sys
import warnings

import numpy as np

warnings.filterwarnings("ignore")

from src.cohort import make_cohort
from src.kinetics import Regimen, simulate_week
from src.sheet_model import outputs
from src.risk import excess_risk
from src import allocate as al

XLSX = __import__("os").environ.get("XLSX", "Dialysis_time_triage.xlsx")


def evaluate(path=XLSX):
    import formulas
    xl = formulas.ExcelModel().loads(path).finish()
    sol = xl.calculate()
    out = {}
    for k, v in sol.items():
        if "]" not in k or "!" not in k:
            continue
        try:
            val = v.value[0, 0]
        except Exception:
            continue
        sheet = k.split("]")[1].split("'")[0]
        out[(sheet, k.split("!")[1])] = val
    return out


def main():
    lay = json.load(open("results/sheet_layout.json"))
    N, m = lay["n"], len(lay["options"])
    R0 = lay["layout"]["R0"]
    OPTIONS = [Regimen(int(n), float(h)) for n, h in lay["options"]]

    print("recalculating the workbook ...")
    cells = evaluate()
    print("  %d cells" % len(cells))

    p = make_cohort(N, seed=lay["seed"])

    # ---- 1. kinetics, cell by cell -----------------------------------
    print("\n1. kinetic cells against src/sheet_model.py")
    pairs = [("H", "gain_max"), ("I", "ufr_max"), ("N", "std_ktv"), ("AD", "pre_k_max")]
    worst = {}
    for j, reg in enumerate(OPTIONS):
        o = outputs(p, reg)
        for col, key in pairs:
            sheet_vals = np.array([cells[("MODEL", "%s%d" % (col, R0 + i * m + j))]
                                   for i in range(N)], dtype=float)
            d = np.abs(sheet_vals - o[key]) / np.maximum(np.abs(o[key]), 1e-9) * 100
            worst[key] = max(worst.get(key, 0.0), d.max())
    for col, key in pairs:
        print("   %-12s largest difference over all %d cells: %.6f%%"
              % (key, N * m, worst[key]))
    ok1 = max(worst.values()) < 1e-6

    # risk column
    R_sheet = np.array([[cells[("MODEL", "AI%d" % (R0 + i * m + j))] for j in range(m)]
                        for i in range(N)], dtype=float)
    R_py = np.column_stack([excess_risk(outputs(p, reg)) for reg in OPTIONS])
    d = np.abs(R_sheet - R_py) / np.maximum(np.abs(R_py), 1e-9) * 100
    print("   risk         largest difference: %.6f%%" % d.max())
    ok1 = ok1 and d.max() < 1e-6

    # ---- 2. the plan --------------------------------------------------
    print("\n2. the plan the workbook picks against the same optimisation in Python")
    cap = float(cells[("SETTINGS", "B9")])
    c = np.array([reg.station_hours for reg in OPTIONS])
    L = al.lagrangian(R_py, c, cap)
    sheet_total = float(cells[("RESULTS", "B13")]) * N
    sheet_hours = float(cells[("RESULTS", "B25")])
    print("   budget                      %.1f station-hours" % cap)
    print("   workbook priced plan        %.4f total risk, %.1f hours" % (sheet_total, sheet_hours))
    print("   Python priced plan          %.4f total risk, %.1f hours" % (L["total"], c[L["choice"]].sum()))
    print("   Python exact lower bound    %.4f (the workbook is within %.2f%% of optimal)"
          % (L["bound"], 100 * (sheet_total - L["bound"]) / abs(L["bound"] if L["bound"] else 1)))
    ok2 = sheet_hours <= cap + 1e-6

    U = al.best_uniform(R_py, c, cap)
    print("   best single rule            %.4f total risk (%s)"
          % (U["total"], OPTIONS[U["regimen_index"]].label()))
    print("   workbook single rule        %.4f (%s)"
          % (float(cells[("PLAN", "C97")]), cells[("PLAN", "B97")]))

    # ---- 3. closed form against the simulation ------------------------
    print("\n3. the workbook's closed form against the minute-by-minute simulation")
    rows = []
    for j, reg in enumerate(OPTIONS):
        sim = simulate_week(p, reg, dt=0.5, n_weeks=10)
        o = outputs(p, reg)
        for key in ("std_ktv", "pre_k_max", "ufr_max", "gain_max"):
            d = (o[key] - sim[key]) / sim[key] * 100
            rows.append((reg.label(), key, float(np.median(d)), float(np.percentile(np.abs(d), 95))))
    for key in ("std_ktv", "pre_k_max", "ufr_max", "gain_max"):
        sel = [r for r in rows if r[1] == key]
        print("   %-12s median %+.2f%%, worst 95th percentile %.2f%%"
              % (key, np.median([abs(s[2]) for s in sel]), max(s[3] for s in sel)))
    json.dump(dict(kinetics_worst_pct=worst, rows=rows), open("results/workbook_check.json", "w"),
              indent=1, default=float)

    print("\n%s" % ("all checks passed" if (ok1 and ok2) else "SOMETHING DOES NOT MATCH"))
    return 0 if (ok1 and ok2) else 1


if __name__ == "__main__":
    sys.exit(main())
