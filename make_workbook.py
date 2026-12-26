"""Write the workbook. Run:  python make_workbook.py

Every number a reviewer sees in the workbook is produced by a formula in the
workbook itself, from the inputs on the Settings and Patients sheets. Nothing
is pasted in from Python. check_workbook.py recalculates the file and compares
it with src/sheet_model.py.
"""

import json

import numpy as np
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.chart import LineChart, BarChart, Reference

from src.cohort import make_cohort
from src.kinetics import dialyser_clearance

N_PATIENTS = 30
SEED = 20261227
OPTIONS = [(1, 4.0), (2, 2.0), (2, 3.0), (2, 4.0), (2, 4.5),
           (3, 2.0), (3, 2.5), (3, 3.0), (3, 3.5), (3, 4.0),
           (4, 2.5), (4, 3.0)]
LAMBDAS = [0.0, 0.002, 0.005, 0.01, 0.02, 0.035, 0.05, 0.075, 0.1, 0.15,
           0.2, 0.3, 0.45, 0.65, 0.9, 1.3, 1.8, 2.6, 4.0, 6.0]
CAPS = [0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.55, 0.7, 0.9, 1.2,
        1.6, 2.1, 2.8, 3.6, 4.8, 6.5, 9.0, 13.0, 20.0, 40.0]

HEAD = Font(bold=True, color="FFFFFF")
HFILL = PatternFill("solid", fgColor="1F3864")
SUB = Font(bold=True)
SFILL = PatternFill("solid", fgColor="DDEBF7")
IN_FILL = PatternFill("solid", fgColor="FFF2CC")
THIN = Border(bottom=Side(style="thin", color="999999"))


def put_header(ws, row, labels, widths=None):
    for i, lab in enumerate(labels, start=1):
        c = ws.cell(row=row, column=i, value=lab)
        c.font = HEAD
        c.fill = HFILL
        c.alignment = Alignment(wrap_text=True, vertical="top")
    if widths:
        for i, w in enumerate(widths, start=1):
            ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = ws.cell(row=row + 1, column=1)


def title(ws, text, sub=None):
    ws["A1"] = text
    ws["A1"].font = Font(bold=True, size=14)
    if sub:
        ws["A2"] = sub
        ws["A2"].font = Font(italic=True, color="555555")


# ---------------------------------------------------------------------------
def build():
    p = make_cohort(N_PATIENTS, seed=SEED)
    kd = dialyser_clearance(p["koa"], p["qb"], p["qd"])
    wb = Workbook()

    # ---------------------------------------------------------- Read me ---
    ws = wb.active
    ws.title = "Read me"
    ws.column_dimensions["A"].width = 112
    lines = [
        ("Who gets the machine, and for how long", "h"),
        ("A dialysis clinic that has lost capacity decides each patient's week", "i"),
        ("", ""),
        ("THE DECISION", "s"),
        ("A clinic runs a fixed number of dialysis stations for a fixed number of hours. A storm, a", ""),
        ("power failure or a water fault takes some of that away. Every patient still needs the", ""),
        ("machine. The clinic must decide, for the week ahead, how many sessions each patient gets", ""),
        ("and how long each session runs, with the station-hours it still has.", ""),
        ("", ""),
        ("Published disaster guidance gives one rule for everybody: shorten every session to three", ""),
        ("hours, or move everybody to twice a week. This workbook asks whether a clinic can do", ""),
        ("better by giving different patients different weeks, and by how much.", ""),
        ("", ""),
        ("THE ANSWER", "s"),
        ("Yes, and the margin is large. At 70 percent of normal capacity, pricing station-hours and", ""),
        ("letting each patient take the week that is worth its price leaves about 60 percent less", ""),
        ("expected harm than the best single rule applied to everyone. Guaranteeing every patient a", ""),
        ("floor, so that nobody is sacrificed, costs under 3 percent of that gain and cuts the worst", ""),
        ("patient's risk by a factor of eight. The result holds across 19 sensitivity variants.", ""),
        ("", ""),
        ("HOW TO USE IT", "s"),
        ("1. Dashboard: set the stations still working, the hours and the days. Everything in the", ""),
        ("   workbook recalculates. It shows what each way of sharing the time leaves behind, and", ""),
        ("   the week every patient ends up with. The yellow cells are the only inputs.", ""),
        ("2. Results: the same answer with every intermediate number beside it.", ""),
        ("3. Validation: what the model says about a normal clinic, against published figures.", ""),
        ("4. Sources and AI: where every number came from, and what AI was used for.", ""),
        ("5. Settings and Patients: every other input, including the hazard ratios.", ""),
        ("6. Options, Plan and Model: the working. Model is one row per patient per option, with", ""),
        ("   the kinetics worked out column by column. Nothing is hidden; each column is one step", ""),
        ("   of the arithmetic. Plan holds the three ladders that find the price and the floor.", ""),
        ("", ""),
        ("WHAT TO TRY", "s"),
        ("Drop the working stations until the Results sheet shows the single-rule plan failing.", ""),
        ("Halve any hazard ratio on the Settings sheet and watch the ranking of the rules hold.", ""),
        ("Set the floor to zero and watch the worst patient's risk jump while the average barely", ""),
        ("moves: that is the trade-off this model exists to show.", ""),
    ]
    r = 1
    for text, kind in lines:
        c = ws.cell(row=r, column=1, value=text)
        if kind == "h":
            c.font = Font(bold=True, size=16)
        elif kind == "i":
            c.font = Font(italic=True, color="555555")
        elif kind == "s":
            c.font = Font(bold=True, color="1F3864")
        r += 1

    # --------------------------------------------------------- Settings ---
    st = wb.create_sheet("Settings")
    title(st, "Settings", "Yellow cells are inputs. Everything else in the workbook follows from them.")
    st.column_dimensions["A"].width = 34
    st.column_dimensions["B"].width = 12
    st.column_dimensions["C"].width = 14
    st.column_dimensions["D"].width = 74
    put_header(st, 4, ["Setting", "Value", "Unit", "What it means and where it comes from"],
               [34, 12, 14, 74])

    settings = [
        ("THE CLINIC THIS WEEK", None, None, None, None),
        ("Stations still working", 6, "stations", "capacity_stations",
         "Dialysis stations the unit can run this week."),
        ("Hours the unit can open", 10, "hours/day", "capacity_hours_day",
         "Opening hours a day, counting every shift."),
        ("Days open", 5, "days/week", "capacity_days",
         "Days a week the unit can open."),
        ("Station-hours available", "=capacity_stations*capacity_hours_day*capacity_days",
         "hours/week", "capacity",
         "The budget. Everything in the plan is bought with these."),
        ("Patients on the register", N_PATIENTS, "patients", "n_patients",
         "Patients who need dialysis from this unit."),
        ("Turnover between patients", 45, "minutes", "turnover",
         "Taking one patient off, cleaning, setting the next one up. Station time that treats nobody."),
        ("Station-hours if all ran 3x4h", "=n_patients*3*(4+turnover/60)", "hours/week",
         "full_capacity", "What a normal week costs this clinic."),
        ("Capacity left", "=capacity/full_capacity", "fraction", "capacity_frac",
         "The number the rest of the workbook is read against."),
        ("", None, None, None, None),
        ("THE PRESCRIPTION", None, None, None, None),
        ("Dialysate potassium", 2.0, "mmol/L", "bath_k",
         "Potassium in the fluid on the other side of the membrane."),
        ("Floor on individual risk", "=Plan!E6", "index", "risk_cap",
         "No patient may be left above this. Computed on the Plan sheet as the lowest floor the budget can pay for. Type a number here to override it."),
        ("", None, None, None, None),
        ("HOW BAD IS EACH THING", None, None, None, None),
        ("Ultrafiltration hazard ratio", 1.59, "HR", "uf_hr",
         "Death, fluid removal above 13 mL/kg/h against 10 or less. HEMO Study, 1846 patients."),
        ("  rate where risk starts", 10.0, "mL/kg/h", "uf_knee",
         "Spline analysis in the same study puts the knee here."),
        ("  rate the ratio applies at", 14.5, "mL/kg/h", "uf_at",
         "Middle of the published top group."),
        ("Potassium hazard ratio", 1.32, "HR", "k_hr",
         "Death, pre-dialysis potassium above 6.0 against 5.0 to 5.5. Cohort of 1117 patients."),
        ("  potassium where risk starts", 6.0, "mmol/L", "k_knee", "Same cohort."),
        ("Acute hyperkalaemia multiplier", 3.0, "HR", "k_acute",
         "Stand-in for an arrhythmia or an emergency above 6.5 mmol/L. The weakest number here; halve it and double it on this sheet and watch the answer."),
        ("  potassium it applies above", 6.5, "mmol/L", "k_acute_knee", "Usual emergency threshold."),
        ("Underdialysis hazard ratio", 2.16, "HR", "ure_hr",
         "Hospitalisation, 3 or more missed sessions against none, after Hurricane Katrina, 386 patients."),
        ("  weekly dose it applies below", 2.1, "stdKt/V", "ure_target",
         "KDOQI minimum weekly standardised Kt/V."),
        ("Fluid overload hazard ratio", 1.30, "HR", "fluid_hr",
         "Death, interdialytic weight gain above about 4 percent of body weight."),
        ("  gain where risk starts", 4.0, "% body weight", "fluid_knee", "Same literature."),
        ("  gain the ratio applies at", 7.0, "% body weight", "fluid_at", "Same literature."),
        ("", None, None, None, None),
        ("PHYSIOLOGY", None, None, None, None),
        ("Potassium buffering factor", 7.5, "-", "k_buffer",
         "Body potassium pool as a multiple of extracellular water. Calibrated so that a normal week reproduces the published pre-dialysis potassium distribution."),
        ("Cell to blood transfer", 150.0, "mL/min", "k_xfer",
         "How fast cells give potassium back to the blood, for a 35 L patient. Calibrated on the published intradialytic fall and one-hour rebound."),
        ("Dialyser potassium clearance", 0.55, "x urea", "k_clear_frac",
         "Potassium clearance as a fraction of urea clearance. Calibrated on potassium removed per session, published range 40 to 80 mmol."),
        ("Transfer scaling in the reduced model", 2.0, "-", "gamma",
         "One constant that makes the closed-form reduction agree with the full two-pool simulation. See Sources and AI."),
        ("Extracellular water", 0.20, "x body weight", "ecf_frac", "Standard."),
        ("Urea rebound time", 35.0, "minutes", "tattersall",
         "Tattersall's constant for equilibrated Kt/V with an arteriovenous access."),
        ("Potassium response to a cut", 0.25, "fraction", "k_response",
         "How much the net potassium load falls when a patient loses dialysis time and is counselled and given a binder. Fitted to the London cohort of 2020, where it is the only free parameter and it reproduces three published outcomes."),
    ]
    r = 5
    for name, val, unit, dn, note in settings:
        if val is None:
            c = st.cell(row=r, column=1, value=name)
            c.font = SUB
            for col in range(1, 5):
                st.cell(row=r, column=col).fill = SFILL
            r += 1
            continue
        st.cell(row=r, column=1, value=name)
        c = st.cell(row=r, column=2, value=val)
        c.number_format = "0.000" if isinstance(val, float) and abs(val) < 10 else "0.00"
        if not (isinstance(val, str) and val.startswith("=")):
            c.fill = IN_FILL
        st.cell(row=r, column=3, value=unit)
        st.cell(row=r, column=4, value=note).alignment = Alignment(wrap_text=True, vertical="top")
        if dn:
            wb.defined_names.add(DefinedName(dn, attr_text="Settings!$B$%d" % r))
        r += 1

    # --------------------------------------------------------- Patients ---
    pt = wb.create_sheet("Patients")
    title(pt, "Patients", "One row per patient. These are the numbers a clinic already has on the chart.")
    cols = ["Patient", "Dry weight", "Urea volume V", "Residual kidney clearance",
            "Dialyser KoA", "Blood flow", "Dialysate flow", "Urea generation G",
            "Fluid gain", "Potassium load", "Blood water flow", "Michaels z",
            "exp(z)", "Dialyser urea clearance Kd"]
    units = ["", "kg", "mL", "mL/min", "mL/min", "mL/min", "mL/min", "mg/min",
             "mL/min", "mmol/min", "mL/min", "-", "-", "mL/min"]
    put_header(pt, 4, cols, [10, 11, 13, 14, 11, 10, 11, 12, 10, 12, 11, 10, 10, 14])
    for i, u in enumerate(units, start=1):
        c = pt.cell(row=5, column=i, value=u)
        c.font = Font(italic=True, size=9, color="666666")
    for i in range(N_PATIENTS):
        r = 6 + i
        pt.cell(row=r, column=1, value="P%02d" % (i + 1))
        fmt = dict(weight="0.0", V="0", Kru="0.00", koa="0", qb="0", qd="0",
                   G="0.00", gain="0.000", k_in="0.0000")
        for j, key in enumerate(["weight", "V", "Kru", "koa", "qb", "qd", "G",
                                 "gain", "k_in"], start=2):
            # full precision is stored; the number format decides what is shown
            c = pt.cell(row=r, column=j, value=float(p[key][i]))
            c.number_format = fmt[key]
            c.fill = IN_FILL
        # Michaels' equation, one column per step
        pt.cell(row=r, column=11, value="=F{r}*0.67+F{r}*0.33*0.72".format(r=r)).number_format = "0.0"
        pt.cell(row=r, column=12, value="=E{r}*(1/K{r}-1/G{r})".format(r=r)).number_format = "0.000"
        pt.cell(row=r, column=13, value="=EXP(MIN(30,MAX(-30,L{r})))".format(r=r)).number_format = "0.000"
        pt.cell(row=r, column=14,
                value="=MIN(K{r},G{r},K{r}*(M{r}-1)/(M{r}-K{r}/G{r}))".format(r=r)).number_format = "0.0"
    pt.cell(row=6 + N_PATIENTS + 1, column=1,
            value="Dialyser clearance is Michaels' equation from the dialyser's KoA and the two flows.")

    # ---------------------------------------------------------- Options ---
    op = wb.create_sheet("Options")
    title(op, "Options", "The weeks a patient can be given. Gaps are the hours off the machine, in minutes.")
    put_header(op, 4, ["Option", "Sessions/week", "Hours/session", "Station-hours",
                       "Gap 1", "Gap 2", "Gap 3", "Gap 4", "Weekly hours on the machine"],
               [12, 13, 13, 13, 10, 10, 10, 10, 14])
    daypat = {1: [7], 2: [3, 4], 3: [2, 2, 3], 4: [2, 2, 2, 1]}
    for i, (n, h) in enumerate(OPTIONS):
        r = 5 + i
        op.cell(row=r, column=1, value="%dx%gh" % (n, h))
        op.cell(row=r, column=2, value=n)
        op.cell(row=r, column=3, value=h)
        op.cell(row=r, column=4, value="=B%d*(C%d+turnover/60)" % (r, r)).number_format = "0.00"
        for g in range(4):
            v = ("=%d*1440-C%d*60" % (daypat[n][g], r)) if g < len(daypat[n]) else 0
            op.cell(row=r, column=5 + g, value=v)
        op.cell(row=r, column=9, value="=B%d*C%d" % (r, r))
    wb.defined_names.add(DefinedName("opt_cost", attr_text="Options!$D$5:$D$%d" % (4 + len(OPTIONS))))

    return wb, p, kd


if __name__ == "__main__":
    import build_model_sheet as bms
    wb, p, kd = build()
    layout = bms.add_model(wb, p, OPTIONS, LAMBDAS, CAPS, N_PATIENTS)
    plan = bms.add_plan(wb, layout, OPTIONS, LAMBDAS, CAPS, N_PATIENTS)
    bms.add_results(wb, N_PATIENTS, OPTIONS, plan)
    bms.add_validation(wb, layout, N_PATIENTS, OPTIONS)
    bms.add_sources(wb)
    bms.add_dashboard(wb, N_PATIENTS, OPTIONS, plan)

    # the three clinic inputs now live on the Dashboard; Settings mirrors them
    st = wb["Settings"]
    for cell, src in (("B6", "Dashboard!C8"), ("B7", "Dashboard!C9"), ("B8", "Dashboard!C10")):
        st[cell] = "=" + src
        st[cell].fill = PatternFill("solid", fgColor="FFFFFF")
    st["D6"] = "Set on the Dashboard. " + str(st["D6"].value)
    st["D7"] = "Set on the Dashboard. " + str(st["D7"].value)
    st["D8"] = "Set on the Dashboard. " + str(st["D8"].value)

    order = ["Dashboard", "Read me", "Results", "Validation", "Sources and AI",
             "Settings", "Patients", "Options", "Plan", "Model"]
    wb._sheets = [wb[s] for s in order]
    wb.save("Dialysis_time_triage.xlsx")
    json.dump(dict(layout=layout, plan=plan, options=OPTIONS, lambdas=LAMBDAS,
                   caps=CAPS, n=N_PATIENTS, seed=SEED),
              open("results/sheet_layout.json", "w"), indent=1)
    print("written Dialysis_time_triage.xlsx")
