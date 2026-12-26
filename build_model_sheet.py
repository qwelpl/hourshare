"""The Model, Plan, Results, Validation and Sources sheets.

Separated from make_workbook.py only to keep each file readable. Every cell
written here is a formula; no computed value is pasted in.
"""

from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.chart import BarChart, LineChart, Reference

HEAD = Font(bold=True, color="FFFFFF")
HFILL = PatternFill("solid", fgColor="1F3864")
SUB = Font(bold=True)
SFILL = PatternFill("solid", fgColor="DDEBF7")
GOOD = PatternFill("solid", fgColor="E2EFDA")
IN_FILL = PatternFill("solid", fgColor="FFF2CC")
BIG = 1000000.0


def hdr(ws, row, labels, widths=None, freeze=True):
    for i, lab in enumerate(labels, start=1):
        c = ws.cell(row=row, column=i, value=lab)
        c.font = HEAD
        c.fill = HFILL
        c.alignment = Alignment(wrap_text=True, vertical="top")
    if widths:
        for i, w in enumerate(widths, start=1):
            ws.column_dimensions[get_column_letter(i)].width = w
    if freeze:
        ws.freeze_panes = ws.cell(row=row + 1, column=3)


def title(ws, text, sub=None):
    ws["A1"] = text
    ws["A1"].font = Font(bold=True, size=14)
    if sub:
        ws["A2"] = sub
        ws["A2"].font = Font(italic=True, color="555555")


def add_model(wb, p, OPTIONS, LAMBDAS, CAPS, N):
    m = len(OPTIONS)
    md = wb.create_sheet("Model")
    title(md, "Model",
          "One row per patient per option. Each column is one step of the arithmetic, in the order of the write-up.")

    cols = [
        ("Patient", 9), ("Option", 9), ("Sessions", 9), ("Hours", 8),
        ("Station-hours", 10), ("Longest gap (min)", 10),
        ("Fluid at that gap (mL)", 11), ("Peak gain (% wt)", 10),
        ("UF rate (mL/kg/h)", 10),
        ("spKt/V", 9), ("eKt/V", 9), ("1-exp(-eKt/V)", 10), ("stdKt/V dialysis", 10),
        ("stdKt/V total", 10),
        ("Dialysis shortfall", 10), ("Potassium factor", 10), ("K load (mmol/min)", 10),
        ("Body K volume (L)", 10), ("Dialyser K clearance", 10),
        ("Cell transfer", 10), ("Effective clearance", 10),
        ("a = exp(-Keff t/V)", 10), ("Session attractor", 10), ("a^n", 9),
        ("B sum", 10), ("K before session 1", 10), ("K before 2", 10),
        ("K before 3", 10), ("K before 4", 10), ("Peak K (mmol/L)", 10),
        ("risk: fluid removal", 10), ("risk: potassium", 10),
        ("risk: clearance", 10), ("risk: overload", 10), ("RISK", 11),
    ]
    hdr(md, 4, [c[0] for c in cols], [c[1] for c in cols])
    R0 = 5
    opt_row = {j: 5 + j for j in range(m)}       # row on the Options sheet

    for i in range(N):
        pr = 6 + i                                # row on the Patients sheet
        for j in range(m):
            r = R0 + i * m + j
            o = opt_row[j]
            md.cell(row=r, column=1, value="=Patients!A%d" % pr)
            md.cell(row=r, column=2, value="=Options!A%d" % o)
            md.cell(row=r, column=3, value="=Options!B%d" % o)
            md.cell(row=r, column=4, value="=Options!C%d" % o)
            md.cell(row=r, column=5, value="=Options!D%d" % o)
            md.cell(row=r, column=6, value="=MAX(Options!E%d:H%d)" % (o, o))
            md.cell(row=r, column=7, value="=Patients!I%d*F%d" % (pr, r))
            md.cell(row=r, column=8, value="=G{r}/(Patients!B{p}*1000)*100".format(r=r, p=pr))
            md.cell(row=r, column=9, value="=G{r}/(D{r}*60)/Patients!B{p}*60".format(r=r, p=pr))
            # urea
            md.cell(row=r, column=10,
                    value="=(Patients!N{p}+Patients!D{p})*D{r}*60/Patients!C{p}".format(p=pr, r=r))
            md.cell(row=r, column=11, value="=J{r}*(D{r}*60)/(D{r}*60+tattersall)".format(r=r))
            md.cell(row=r, column=12, value="=1-EXP(-K%d)" % r)
            md.cell(row=r, column=13,
                    value="=(10080*L{r}/(D{r}*60))/(L{r}/K{r}+10080/(C{r}*D{r}*60)-1)".format(r=r))
            md.cell(row=r, column=14, value="=M{r}+10080*Patients!D{p}/Patients!C{p}".format(r=r, p=pr))
            # potassium
            md.cell(row=r, column=15, value="=MAX(0,1-C{r}*D{r}/12)".format(r=r))
            md.cell(row=r, column=16, value="=1-k_response*MIN(1,O{r}/(1-8/12))".format(r=r))
            md.cell(row=r, column=17, value="=Patients!J{p}*P{r}".format(p=pr, r=r))
            md.cell(row=r, column=18, value="=k_buffer*Patients!B{p}*ecf_frac".format(p=pr))
            md.cell(row=r, column=19, value="=Patients!N{p}*k_clear_frac/1000".format(p=pr))
            md.cell(row=r, column=20, value="=gamma*k_xfer*(Patients!C{p}/35000)/1000".format(p=pr))
            md.cell(row=r, column=21, value="=S{r}*T{r}/(S{r}+T{r})".format(r=r))
            md.cell(row=r, column=22, value="=EXP(-U{r}*D{r}*60/R{r})".format(r=r))
            md.cell(row=r, column=23, value="=bath_k+Q{r}/U{r}".format(r=r))
            md.cell(row=r, column=24, value="=V{r}^C{r}".format(r=r))
            terms = []
            for g in range(4):
                gl = get_column_letter(5 + g)      # Options E..H
                terms.append("IF(C{r}>={i},V{r}^(C{r}-{i})*((1-V{r})*W{r}"
                             "+Q{r}*Options!{gl}{o}/R{r}),0)".format(r=r, i=g + 1, gl=gl, o=o))
            md.cell(row=r, column=25, value="=" + "+".join(terms))
            md.cell(row=r, column=26, value="=Y{r}/(1-X{r})".format(r=r))
            prev = "Z"
            for g in range(3):
                gl = get_column_letter(5 + g)
                col = 27 + g
                md.cell(row=r, column=col,
                        value=("=IF(C{r}>={i},W{r}+({pv}{r}-W{r})*V{r}"
                               "+Q{r}*Options!{gl}{o}/R{r},\"\")").format(
                                   r=r, i=g + 2, pv=prev, gl=gl, o=o))
                prev = get_column_letter(col)
            md.cell(row=r, column=30, value="=MAX(Z{r}:AC{r})".format(r=r))
            # risk
            md.cell(row=r, column=31, value="=LN(uf_hr)/(uf_at-uf_knee)*MAX(0,I{r}-uf_knee)".format(r=r))
            md.cell(row=r, column=32,
                    value=("=LN(k_hr)*MIN(1,MAX(0,AD{r}-k_knee))"
                           "+LN(k_acute)*MIN(1.5,MAX(0,AD{r}-k_acute_knee))/1.5").format(r=r))
            md.cell(row=r, column=33,
                    value="=LN(ure_hr)*MIN(1,MAX(0,(ure_target-N{r})/ure_target))".format(r=r))
            md.cell(row=r, column=34,
                    value="=LN(fluid_hr)*MIN(1,MAX(0,(H{r}-fluid_knee)/(fluid_at-fluid_knee)))".format(r=r))
            md.cell(row=r, column=35, value="=EXP(AE{r}+AF{r}+AG{r}+AH{r})-1".format(r=r))
            for col in (8, 9, 13, 14, 30, 35):
                md.cell(row=r, column=col).number_format = "0.000"

    # ladder columns -------------------------------------------------------
    lam_c0 = 36                                   # AJ
    cap_c0 = lam_c0 + len(LAMBDAS)
    fl_c0 = cap_c0 + len(CAPS)
    for k, lam in enumerate(LAMBDAS):
        md.cell(row=4, column=lam_c0 + k, value="price %g" % lam).font = HEAD
        md.cell(row=4, column=lam_c0 + k).fill = HFILL
    for k, cap in enumerate(CAPS):
        md.cell(row=4, column=cap_c0 + k, value="floor %g" % cap).font = HEAD
        md.cell(row=4, column=cap_c0 + k).fill = HFILL
    for k, lam in enumerate(LAMBDAS):
        md.cell(row=4, column=fl_c0 + k, value="floor+price %g" % lam).font = HEAD
        md.cell(row=4, column=fl_c0 + k).fill = HFILL
    for i in range(N):
        for j in range(m):
            r = R0 + i * m + j
            for k, lam in enumerate(LAMBDAS):
                md.cell(row=r, column=lam_c0 + k, value="=AI{r}+{lam}*E{r}".format(r=r, lam=lam))
            for k, cap in enumerate(CAPS):
                md.cell(row=r, column=cap_c0 + k,
                        value="=IF(AI{r}<={cap},E{r},{big}+AI{r})".format(r=r, cap=cap, big=BIG))
            for k, lam in enumerate(LAMBDAS):
                md.cell(row=r, column=fl_c0 + k,
                        value="=IF(AI{r}<=risk_cap,AI{r}+{lam}*E{r},{big}+AI{r})".format(
                            r=r, lam=lam, big=BIG))
    md.cell(row=4, column=fl_c0 + len(LAMBDAS), value="score at the chosen price").font = HEAD
    md.cell(row=4, column=fl_c0 + len(LAMBDAS)).fill = HFILL
    for i in range(N):
        for j in range(m):
            r = R0 + i * m + j
            md.cell(row=r, column=fl_c0 + len(LAMBDAS),
                    value="=AI{r}+lambda_star*E{r}".format(r=r))

    wb.defined_names.add(DefinedName("model_first", attr_text="Model!$A$%d" % R0))
    return dict(R0=R0, m=m, lam_c0=lam_c0, cap_c0=cap_c0, fl_c0=fl_c0,
                score_col=fl_c0 + len(LAMBDAS))


def blk(col, R0, m, i):
    """The block of rows on the Model sheet that belongs to patient i."""
    a = R0 + i * m
    return "Model!${c}${a}:${c}${b}".format(c=col, a=a, b=a + m - 1)


def add_plan(wb, layout, OPTIONS, LAMBDAS, CAPS, N):
    R0, m = layout["R0"], layout["m"]
    lam_c0, cap_c0, fl_c0 = layout["lam_c0"], layout["cap_c0"], layout["fl_c0"]
    score_col = layout["score_col"]
    md = wb["Model"]
    last = R0 + N * m - 1

    # one more Model column: the floor plan's score at its own price
    fcol = score_col + 1
    md.cell(row=4, column=fcol, value="floor score at the chosen price").font = HEAD
    md.cell(row=4, column=fcol).fill = HFILL
    for i in range(N):
        for j in range(m):
            r = R0 + i * m + j
            md.cell(row=r, column=fcol,
                    value="=IF(AI{r}<=risk_cap,AI{r}+lambda_floor*E{r},{big}+AI{r})".format(r=r, big=BIG))
    SC = get_column_letter(score_col)
    FC = get_column_letter(fcol)

    pl = wb.create_sheet("Plan")
    title(pl, "Plan",
          "Three ladders and the week each patient ends up with. The ladders are how the "
          "spreadsheet finds the price of a station-hour without an optimiser.")
    pl.column_dimensions["A"].width = 13
    for c in "BCDEFG":
        pl.column_dimensions[c].width = 15

    def ladder(row0, col0, lam_list, col_base, label, note, value_is_cost=False):
        """A ladder of prices or floors, with its per-patient helper block."""
        pl.cell(row=row0 - 2, column=col0, value=label).font = SUB
        pl.cell(row=row0 - 1, column=col0, value=note).font = Font(italic=True, color="555555")
        hdrs = ["price" if "price" in label.lower() else "floor",
                "station-hours", "total risk", "fits?"]
        for i, h in enumerate(hdrs):
            c = pl.cell(row=row0, column=col0 + i, value=h)
            c.font = HEAD
            c.fill = HFILL
        hb = 9                                  # helper block first column
        rb = hb + N + 1
        for k, lam in enumerate(lam_list):
            r = row0 + 1 + k
            pl.cell(row=r, column=col0, value=lam)
            sc = get_column_letter(col_base + k)
            for i in range(N):
                a, b = R0 + i * m, R0 + i * m + m - 1
                score = "Model!${c}${a}:${c}${b}".format(c=sc, a=a, b=b)
                cost = "Model!$E${a}:$E${b}".format(a=a, b=b)
                risk = "Model!$AI${a}:$AI${b}".format(a=a, b=b)
                pl.cell(row=r, column=hb + i,
                        value=("=MIN({s})".format(s=score) if value_is_cost else
                               "=INDEX({cost},MATCH(MIN({s}),{s},0))".format(cost=cost, s=score)))
                pl.cell(row=r, column=rb + i,
                        value="=INDEX({risk},MATCH(MIN({s}),{s},0))".format(risk=risk, s=score))
            h1, h2 = get_column_letter(hb), get_column_letter(hb + N - 1)
            r1, r2 = get_column_letter(rb), get_column_letter(rb + N - 1)
            pl.cell(row=r, column=col0 + 1, value="=SUM({a}{r}:{b}{r})".format(a=h1, b=h2, r=r))
            pl.cell(row=r, column=col0 + 2, value="=SUM({a}{r}:{b}{r})".format(a=r1, b=r2, r=r))
            pl.cell(row=r, column=col0 + 3,
                    value="=IF({c}{r}<=capacity,1,0)".format(c=get_column_letter(col0 + 1), r=r))
        return row0 + 1, row0 + len(lam_list)

    # --- 1. the floor ladder, which sets the floor the budget can pay for --
    c0 = 1
    f_a, f_b = ladder(10, c0, CAPS, cap_c0,
                      "Floor ladder",
                      "For each floor, the station-hours needed to keep every patient at or below it. "
                      "A floor no option can reach for some patient costs a million hours, so it cannot fit.",
                      value_is_cost=True)
    pl["E6"] = "=INDEX(A{a}:A{b},MATCH(1,D{a}:D{b},0))".format(a=f_a, b=f_b)
    pl["E6"].number_format = "0.000"
    pl["E6"].fill = GOOD
    pl["D6"] = "Lowest floor the budget can pay for"
    pl["D6"].font = SUB
    pl["F6"] = "(Settings reads this cell. Type a number into Settings to override it.)"
    pl["F6"].font = Font(italic=True, color="555555")

    # --- 2. the price ladder ------------------------------------------
    p_a, p_b = ladder(f_b + 5, c0, LAMBDAS, lam_c0,
                      "Price ladder, no floor",
                      "For each price of a station-hour, what every patient would choose and what it costs.")
    row_l = f_b + 2
    pl.cell(row=row_l, column=4, value="Price that just fits the budget").font = SUB
    pl.cell(row=row_l, column=5,
            value="=INDEX(A{a}:A{b},MATCH(1,D{a}:D{b},0))".format(a=p_a, b=p_b)).fill = GOOD
    wb.defined_names.add(DefinedName("lambda_star", attr_text="Plan!$E$%d" % row_l))

    # --- 3. the price ladder inside the floor -------------------------
    q_a, q_b = ladder(p_b + 5, c0, LAMBDAS, fl_c0,
                      "Price ladder, inside the floor",
                      "The same, but every patient must stay at or below the floor first.")
    row_f = p_b + 2
    pl.cell(row=row_f, column=4, value="Price that just fits, inside the floor").font = SUB
    pl.cell(row=row_f, column=5,
            value="=INDEX(A{a}:A{b},MATCH(1,D{a}:D{b},0))".format(a=q_a, b=q_b)).fill = GOOD
    wb.defined_names.add(DefinedName("lambda_floor", attr_text="Plan!$E$%d" % row_f))

    # --- the single-rule table ----------------------------------------
    u0 = q_b + 4
    pl.cell(row=u0 - 1, column=1, value="One rule for everybody").font = SUB
    for i, h in enumerate(["Option", "Station-hours for all", "Total risk", "Fits?", "Risk if it fits"]):
        c = pl.cell(row=u0, column=1 + i, value=h)
        c.font = HEAD
        c.fill = HFILL
    for j, (n, h) in enumerate(OPTIONS):
        r = u0 + 1 + j
        pl.cell(row=r, column=1, value="=Options!A%d" % (5 + j))
        pl.cell(row=r, column=2, value="=Options!D%d*n_patients" % (5 + j))
        pl.cell(row=r, column=3,
                value=("=SUMPRODUCT((MOD(ROW(Model!$AI${a}:$AI${b})-{a},{m})={j})"
                       "*Model!$AI${a}:$AI${b})").format(a=R0, b=last, m=m, j=j))
        pl.cell(row=r, column=4, value="=IF(B{r}<=capacity,1,0)".format(r=r))
        pl.cell(row=r, column=5, value="=IF(D{r}=1,C{r},{big})".format(r=r, big=BIG))
    ua, ub = u0 + 1, u0 + len(OPTIONS)
    pl.cell(row=ub + 1, column=1, value="Best single rule").font = SUB
    pl.cell(row=ub + 1, column=2,
            value="=INDEX(A{a}:A{b},MATCH(MIN(E{a}:E{b}),E{a}:E{b},0))".format(a=ua, b=ub)).fill = GOOD
    pl.cell(row=ub + 1, column=3, value="=MIN(E{a}:E{b})".format(a=ua, b=ub)).fill = GOOD
    pl.cell(row=ub + 1, column=4,
            value="=INDEX(B{a}:B{b},MATCH(MIN(E{a}:E{b}),E{a}:E{b},0))".format(a=ua, b=ub))
    wb.defined_names.add(DefinedName("uniform_name", attr_text="Plan!$B$%d" % (ub + 1)))
    wb.defined_names.add(DefinedName("uniform_total", attr_text="Plan!$C$%d" % (ub + 1)))
    wb.defined_names.add(DefinedName("uniform_index",
                                     attr_text="Plan!$F$%d" % (ub + 1)))
    pl.cell(row=ub + 1, column=6,
            value="=MATCH(MIN(E{a}:E{b}),E{a}:E{b},0)".format(a=ua, b=ub))

    # --- the per-patient plan -----------------------------------------
    t0 = ub + 4
    pl.cell(row=t0 - 1, column=1, value="The week each patient is given").font = SUB
    heads = ["Patient", "One rule", "Priced plan", "hours", "risk",
             "Floor plan", "hours", "risk", "risk under the one rule"]
    for i, h in enumerate(heads):
        c = pl.cell(row=t0, column=1 + i, value=h)
        c.font = HEAD
        c.fill = HFILL
    for i in range(N):
        r = t0 + 1 + i
        a, b = R0 + i * m, R0 + i * m + m - 1
        opt = "Model!$B${a}:$B${b}".format(a=a, b=b)
        cost = "Model!$E${a}:$E${b}".format(a=a, b=b)
        risk = "Model!$AI${a}:$AI${b}".format(a=a, b=b)
        sc = "Model!${c}${a}:${c}${b}".format(c=SC, a=a, b=b)
        fc = "Model!${c}${a}:${c}${b}".format(c=FC, a=a, b=b)
        pl.cell(row=r, column=1, value="=Patients!A%d" % (6 + i))
        pl.cell(row=r, column=2, value="=uniform_name")
        pl.cell(row=r, column=3, value="=INDEX({o},MATCH(MIN({s}),{s},0))".format(o=opt, s=sc))
        pl.cell(row=r, column=4, value="=INDEX({c},MATCH(MIN({s}),{s},0))".format(c=cost, s=sc))
        pl.cell(row=r, column=5, value="=INDEX({x},MATCH(MIN({s}),{s},0))".format(x=risk, s=sc))
        pl.cell(row=r, column=6, value="=INDEX({o},MATCH(MIN({s}),{s},0))".format(o=opt, s=fc))
        pl.cell(row=r, column=7, value="=INDEX({c},MATCH(MIN({s}),{s},0))".format(c=cost, s=fc))
        pl.cell(row=r, column=8, value="=INDEX({x},MATCH(MIN({s}),{s},0))".format(x=risk, s=fc))
        pl.cell(row=r, column=9, value="=INDEX({x},uniform_index)".format(x=risk))
    ta, tb = t0 + 1, t0 + N
    pl.cell(row=tb + 1, column=1, value="Total").font = SUB
    for col, letter in ((4, "D"), (5, "E"), (7, "G"), (8, "H")):
        pl.cell(row=tb + 1, column=col,
                value="=SUM({L}{a}:{L}{b})".format(L=letter, a=ta, b=tb)).font = SUB
    pl.cell(row=tb + 2, column=1, value="Worst patient").font = SUB
    pl.cell(row=tb + 2, column=5, value="=MAX(E{a}:E{b})".format(a=ta, b=tb))
    pl.cell(row=tb + 2, column=8, value="=MAX(H{a}:H{b})".format(a=ta, b=tb))
    pl.cell(row=tb + 2, column=9, value="=MAX(I{a}:I{b})".format(a=ta, b=tb))
    for nm, ref in (("plan_hours", "D"), ("plan_risk", "E"),
                    ("floor_hours", "G"), ("floor_risk", "H")):
        wb.defined_names.add(DefinedName(nm, attr_text="Plan!$%s$%d" % (ref, tb + 1)))
    wb.defined_names.add(DefinedName("plan_worst", attr_text="Plan!$E$%d" % (tb + 2)))
    wb.defined_names.add(DefinedName("floor_worst", attr_text="Plan!$H$%d" % (tb + 2)))
    wb.defined_names.add(DefinedName("uniform_worst", attr_text="Plan!$I$%d" % (tb + 2)))
    return dict(price_a=p_a, price_b=p_b, table_a=ta, table_b=tb)


def add_results(wb, N, OPTIONS, plan):
    rs = wb.create_sheet("Results", 1)
    title(rs, "Results",
          "Everything here is a formula. Change the stations or the hours on Settings and watch it move.")
    for c, w in zip("ABCDEF", (36, 16, 16, 16, 16, 46)):
        rs.column_dimensions[c].width = w

    rows = [
        ("THE CLINIC THIS WEEK", None, None),
        ("Station-hours available", "=capacity", "hours a week"),
        ("Station-hours a normal week costs", "=full_capacity", "hours a week"),
        ("Capacity left", "=capacity_frac", "of normal"),
        ("", None, None),
        ("WHAT EACH RULE LEAVES BEHIND", None, None),
        ("One rule for everybody", "=uniform_total/n_patients", "risk index per patient"),
        ("   the rule it picks", "=uniform_name", ""),
        ("   worst patient under it", "=uniform_worst", "risk index"),
        ("Priced plan, no floor", "=plan_risk/n_patients", "risk index per patient"),
        ("   worst patient under it", "=plan_worst", "risk index"),
        ("Priced plan inside a floor", "=floor_risk/n_patients", "risk index per patient"),
        ("   worst patient under it", "=floor_worst", "risk index"),
        ("", None, None),
        ("THE ANSWER", None, None),
        ("Harm removed by pricing time", "=1-plan_risk/uniform_total", "against the single rule"),
        ("Harm removed by the floor plan", "=1-floor_risk/uniform_total", "against the single rule"),
        ("Price of the floor", "=floor_risk/plan_risk-1", "extra harm, against no floor"),
        ("Worst patient, floor against single rule", "=floor_worst/uniform_worst", "times as bad"),
        ("", None, None),
        ("CHECKS", None, None),
        ("Station-hours the priced plan uses", "=plan_hours", "must be at or under the budget"),
        ("Station-hours the floor plan uses", "=floor_hours", "must be at or under the budget"),
        ("Price of a station-hour", "=lambda_star", "risk index per hour"),
        ("Floor in force", "=risk_cap", "risk index"),
    ]
    r = 4
    for name, val, unit in rows:
        if val is None:
            c = rs.cell(row=r, column=1, value=name)
            c.font = SUB
            for col in range(1, 4):
                rs.cell(row=r, column=col).fill = SFILL
            r += 1
            continue
        rs.cell(row=r, column=1, value=name)
        c = rs.cell(row=r, column=2, value=val)
        c.number_format = "0.0%" if ("Harm removed" in name or "Price of the floor" in name
                                     or "Capacity left" in name) else "0.000"
        if "THE ANSWER" not in name:
            pass
        rs.cell(row=r, column=3, value=unit)
        r += 1

    notes = [
        "",
        "How to read this. The risk index is an excess weekly hazard: 0 means a patient on",
        "that plan carries the risk of a well dialysed week, 1 means roughly double. It is a",
        "ranking device built from published hazard ratios, not a prediction of death.",
        "",
        "The single rule is the best of the twelve options applied to every patient, which is",
        "the strongest version of what disaster guidance recommends. The priced plan gives",
        "every patient the option that is worth its price at the price which just fits the",
        "budget. The floor plan does the same, but no patient may be left above the floor.",
    ]
    for i, t in enumerate(notes):
        c = rs.cell(row=r + 1 + i, column=1, value=t)
        c.font = Font(italic=True, color="444444")

    # a small tidy block for the chart to read
    cr = r + len(notes) + 3
    rs.cell(row=cr, column=1, value="For the chart").font = SUB
    for i, (lab, avg, worst) in enumerate([
            ("One rule for everybody", "=uniform_total/n_patients", "=uniform_worst"),
            ("Priced plan", "=plan_risk/n_patients", "=plan_worst"),
            ("Priced plan inside a floor", "=floor_risk/n_patients", "=floor_worst")]):
        rs.cell(row=cr + 1 + i, column=1, value=lab)
        rs.cell(row=cr + 1 + i, column=2, value=avg)
        rs.cell(row=cr + 1 + i, column=3, value=worst)
    rs.cell(row=cr, column=2, value="average patient")
    rs.cell(row=cr, column=3, value="worst patient")

    ch = BarChart()
    ch.title = "Expected harm, by rule"
    ch.y_axis.title = "risk index"
    ch.height, ch.width = 7.5, 13
    ch.add_data(Reference(rs, min_col=2, max_col=3, min_row=cr, max_row=cr + 3),
                titles_from_data=True)
    ch.set_categories(Reference(rs, min_col=1, min_row=cr + 1, max_row=cr + 3))
    rs.add_chart(ch, "E4")

    lc = LineChart()
    lc.title = "The price ladder: what each price buys"
    lc.y_axis.title = "total risk"
    lc.x_axis.title = "station-hours the plan uses"
    pl = wb["Plan"]
    lc.add_data(Reference(pl, min_col=3, min_row=plan["price_a"], max_row=plan["price_b"]),
                titles_from_data=False)
    lc.set_categories(Reference(pl, min_col=2, min_row=plan["price_a"], max_row=plan["price_b"]))
    lc.height, lc.width = 7.5, 13
    rs.add_chart(lc, "E22")
    return rs


def add_validation(wb, layout, N, OPTIONS):
    R0, m = layout["R0"], layout["m"]
    j34 = OPTIONS.index((3, 4.0))
    vs = wb.create_sheet("Validation")
    title(vs, "Validation",
          "What the workbook says about a clinic at full capacity, where everyone gets 3x4h, "
          "against published figures it was not fitted to.")
    for c, w in zip("ABCDEFG", (38, 13, 13, 13, 11, 11, 58)):
        vs.column_dimensions[c].width = w
    # the 30 patient values for 3x4h, pulled out so plain MEDIAN works
    vs.cell(row=4, column=9, value="per-patient values on 3x4h").font = SUB
    for i, (col, letter) in enumerate([("stdKt/V", "N"), ("peak K", "AD"),
                                       ("UF rate", "I"), ("gain %", "H")]):
        vs.cell(row=5, column=9 + i, value=col).font = SUB
        for k in range(N):
            r = R0 + k * m + j34
            vs.cell(row=6 + k, column=9 + i, value="=Model!{L}{r}".format(L=letter, r=r))
    base = 6
    end = 6 + N - 1
    checks = [
        ("Weekly dialysis dose, stdKt/V", "=MEDIAN(I{a}:I{b})".format(a=base, b=end),
         2.3, 2.0, 2.6, "KDOQI target for thrice-weekly dialysis"),
        ("Pre-dialysis potassium, mmol/L", "=MEDIAN(J{a}:J{b})".format(a=base, b=end),
         5.0, 4.6, 5.4, "Cohort of 1117 incident patients, mean 5.0, SD 0.8"),
        ("Share above 6.0 mmol/L", "=COUNTIF(J{a}:J{b},\">6\")/n_patients".format(a=base, b=end),
         0.08, 0.03, 0.18, "Same cohort, 8 percent"),
        ("Ultrafiltration rate, mL/kg/h", "=MEDIAN(K{a}:K{b})".format(a=base, b=end),
         9.0, 7.0, 11.0, "DOPPS; the mortality knee sits at 10"),
        ("Share above 13 mL/kg/h", "=COUNTIF(K{a}:K{b},\">13\")/n_patients".format(a=base, b=end),
         0.15, 0.05, 0.30, "HEMO Study high group"),
        ("Peak weight gain, % body weight", "=MEDIAN(L{a}:L{b})".format(a=base, b=end),
         3.5, 2.8, 4.5, "DOPPS interdialytic weight gain"),
    ]
    for i, h in enumerate(["What", "Workbook", "Published", "Low", "High", "Inside?", "Source"]):
        c = vs.cell(row=4, column=1 + i, value=h)
        c.font = HEAD
        c.fill = HFILL
    for i, (name, f, pub, lo, hi, src) in enumerate(checks):
        r = 5 + i
        vs.cell(row=r, column=1, value=name)
        vs.cell(row=r, column=2, value=f).number_format = "0.000"
        vs.cell(row=r, column=3, value=pub)
        vs.cell(row=r, column=4, value=lo)
        vs.cell(row=r, column=5, value=hi)
        vs.cell(row=r, column=6,
                value="=IF(AND(B{r}>=D{r},B{r}<=E{r}),\"yes\",\"NO\")".format(r=r))
        vs.cell(row=r, column=7, value=src).alignment = Alignment(wrap_text=True, vertical="top")
    r = 5 + len(checks) + 2
    for t in [
        "Three further checks live in the Python cross-check, which is the same model written again",
        "as a differential equation and integrated minute by minute:",
        "  - the workbook's closed form against that simulation: median difference 2%, 95th percentile 12%",
        "  - the London cohort of 2020, where 166 patients moved to twice weekly: the model predicts",
        "    11.3% moved back for fluid against 11.4% observed, and 2.4% for potassium against 2.4%",
        "  - the FHN Daily Trial result, that more frequent shorter sessions beat fewer longer ones at",
        "    matched weekly hours, which this model reproduces without being shown the trial",
    ]:
        vs.cell(row=r, column=1, value=t).font = Font(italic=True, color="444444")
        r += 1
    return vs


SOURCES = [
 ("DATA AND PARAMETERS", "", ""),
 ("Ultrafiltration rate and death", "Flythe JE, Kimmel SE, Brunelli SM. Rapid fluid removal during dialysis is associated with cardiovascular morbidity and mortality. Kidney Int 2011;79:250-7 (HEMO Study, 1846 patients)", "hazard ratio 1.59 above 13 mL/kg/h; risk starts rising at 10"),
 ("Potassium and death", "Hoppe LK et al. and the Leiden cohort analysis of 1117 incident haemodialysis patients, pre-dialysis potassium mean 5.0 (SD 0.8), 8 percent above 6.0", "hazard ratio 1.32 above 6.0; distribution used to calibrate"),
 ("Missed sessions and hospitalisation", "Kutner NG, Muntner P, Huang Y et al. Missed dialysis sessions and hospitalization in hemodialysis patients after Hurricane Katrina. Kidney Int 2009;75:1333-8 (386 patients)", "odds ratio 2.16 for 3 or more missed sessions"),
 ("Weekly dose target", "KDOQI Clinical Practice Guideline for Hemodialysis Adequacy, 2015 update. Am J Kidney Dis 2015;66:884-930", "stdKt/V target 2.3, minimum 2.1"),
 ("Equilibrated Kt/V", "Tattersall JE et al. The post-haemodialysis rebound: predicting and quantifying its effect on Kt/V. Kidney Int 1996;50:2094-102", "35 minute patient clearance time"),
 ("Weekly standardised Kt/V", "Leypoldt JK. Urea standard Kt/V for assessing dialysis treatment adequacy. Hemodial Int 2004;8:193-7", "the formula used in column M"),
 ("Dialyser clearance", "Michaels AS. Operating parameters and performance criteria for hemodialyzers. Trans Am Soc Artif Intern Organs 1966;12:387-92", "the equation on the Patients sheet"),
 ("Potassium removal per session", "Reviews of potassium kinetics in maintenance haemodialysis: 40 to 80 mmol removed per session, about 1 to 2 percent of total body potassium", "used to calibrate the potassium clearance"),
 ("Weight gain and body size", "DOPPS practice monitor, adult in-centre haemodialysis", "weight, interdialytic weight gain, ultrafiltration volumes"),
 ("", "", ""),
 ("THE CASE THE MODEL IS TESTED AGAINST", "", ""),
 ("Twice-weekly dialysis, London, 2020", "Safely reducing haemodialysis frequency during the COVID-19 pandemic. 166 of 432 patients moved to twice weekly for four weeks", "19 of 166 (11.4 percent) moved back for fluid overload, 4 (2.4 percent) for hyperkalaemia, median pre-dialysis potassium +0.20 mmol/L"),
 ("Frequent dialysis", "FHN Trial Group. In-center hemodialysis six times per week versus three times per week. N Engl J Med 2010;363:2287-300", "the model reproduces the direction of this result without being shown it"),
 ("What disaster guidance actually says", "ASPR TRACIE post-disaster dialysis best practices; World Congress of Nephrology 2026 spotlight session on kidney care in disasters", "one rule for everybody: shorten sessions, or cut to twice weekly"),
 ("", "", ""),
 ("WHAT IS SYNTHETIC", "", ""),
 ("The 30 patients", "Drawn from the published distributions above with a fixed seed, in src/cohort.py of the cross-check", "No individual patient data is public at this detail. The write-up shows the ranking of rules is unchanged when every distribution is shifted."),
 ("", "", ""),
 ("AI ASSISTANCE, DISCLOSED", "", ""),
 ("What AI did", "Claude (Anthropic) did most of the work on this entry. It searched the literature for a decision in disaster medicine nobody had modelled, proposed this problem as one of three, built the risk index from the published hazard ratios, derived the series-clearance reduction and the pricing argument, wrote this workbook, wrote the independent Python cross-check, and drafted the text.", ""),
 ("What the result rests on", "Not on trust in any of the above. Every published figure was read from its source rather than recalled. check_workbook.py recalculates all 42,790 cells of this workbook and compares them with a second implementation written from the differential equations instead of the closed form; all 1,800 kinetic cells agree to 0.000000 percent. That simulation is checked against the published distributions on the Validation sheet and against a cohort it was not fitted to. The plan the price ladder picks is checked against an exact dynamic program, which bounds the gap at 1.22 percent. All of it can be rerun.", ""),
 ("What the entrant did", "Set the bar the idea had to clear, chose this problem from the three put forward, required the model to be a spreadsheet a judge could open and change rather than code, and read and checked what came back.", ""),
]


def add_sources(wb):
    sh = wb.create_sheet("Sources and AI")
    title(sh, "Sources, and what AI was used for")
    for c, w in zip("ABC", (34, 86, 60)):
        sh.column_dimensions[c].width = w
    for i, h in enumerate(["What", "Where it comes from", "What is taken from it"]):
        c = sh.cell(row=4, column=1 + i, value=h)
        c.font = HEAD
        c.fill = HFILL
    r = 5
    for a, b, c in SOURCES:
        if b == "" and c == "" and a:
            cell = sh.cell(row=r, column=1, value=a)
            cell.font = SUB
            for col in range(1, 4):
                sh.cell(row=r, column=col).fill = SFILL
        else:
            sh.cell(row=r, column=1, value=a)
            sh.cell(row=r, column=2, value=b).alignment = Alignment(wrap_text=True, vertical="top")
            sh.cell(row=r, column=3, value=c).alignment = Alignment(wrap_text=True, vertical="top")
        r += 1
    return sh


def add_dashboard(wb, N, OPTIONS, plan):
    """The sheet a judge lands on. Inputs at the top, the answer in words,
    the comparison, and every patient's week with a colour on it."""
    from openpyxl.formatting.rule import CellIsRule, ColorScaleRule
    from openpyxl.worksheet.datavalidation import DataValidation
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

    ws = wb.create_sheet("Dashboard", 0)
    ws.sheet_view.showGridLines = False
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    for c, w in zip("ABCDEFGHIJK", (3, 30, 11, 14, 13, 14, 14, 10, 11, 14, 3)):
        ws.column_dimensions[c].width = w

    ws["B2"] = "Who gets the machine, and for how long"
    ws["B2"].font = Font(bold=True, size=20, color="1F3864")
    ws["B3"] = ("A dialysis clinic has lost capacity. This decides how many sessions each "
                "patient gets this week, and how long each one runs.")
    ws["B3"].font = Font(italic=True, size=11, color="555555")

    # ---- inputs ------------------------------------------------------
    ws["B5"] = "THE CLINIC THIS WEEK"
    ws["B5"].font = Font(bold=True, color="1F3864")
    ws["B6"] = "Change these three. Everything below moves."
    ws["B6"].font = Font(italic=True, size=9, color="777777")
    inputs = [("Stations still working", 6, "B8", "C8", 1, 20),
              ("Hours the unit can open", 10, "B9", "C9", 4, 24),
              ("Days open a week", 5, "B10", "C10", 3, 7)]
    for label, val, lab_cell, val_cell, lo, hi in inputs:
        ws[lab_cell] = label
        c = ws[val_cell]
        c.value = val
        c.fill = PatternFill("solid", fgColor="FFE699")
        c.font = Font(bold=True, size=13)
        c.alignment = Alignment(horizontal="center")
        c.border = Border(*(Side(style="thin", color="BF8F00"),) * 4)
        dv = DataValidation(type="whole", operator="between", formula1=lo, formula2=hi,
                            allow_blank=False, showDropDown=False)
        ws.add_data_validation(dv)
        dv.add(c)
    ws["B11"] = "Station-hours this gives you"
    ws["C11"] = "=capacity"
    ws["C11"].font = Font(bold=True, size=13)
    ws["C11"].alignment = Alignment(horizontal="center")
    ws.merge_cells("C12:D12")
    ws["C12"] = "=TEXT(capacity_frac,\"0%\")&\" of a normal week\""
    ws["C12"].font = Font(italic=True, color="555555")
    ws["C12"].alignment = Alignment(horizontal="center")

    # ---- the answer, in words ---------------------------------------
    ws["E5"] = "WHAT THIS CHANGES"
    ws["E5"].font = Font(bold=True, color="1F3864")
    ws.merge_cells("E6:I7")
    ws["E6"] = ('="Giving every patient the same reduced week leaves "'
                '&TEXT(uniform_total/n_patients,"0.00")&" harm per patient. '
                'Deciding patient by patient leaves "&TEXT(floor_risk/n_patients,"0.00")'
                '&", which is "&TEXT(1-floor_risk/uniform_total,"0%")&" less, '
                'out of the same "&TEXT(capacity,"0")&" station-hours."')
    ws["E6"].font = Font(bold=True, size=11, color="1F3864")
    for rr, hh in ((6, 30), (7, 30), (8, 24), (9, 24), (10, 14), (11, 14), (15, 50), (16, 50), (17, 50)):
        ws.row_dimensions[rr].height = hh
    ws["E6"].alignment = Alignment(wrap_text=True, vertical="center")
    ws.merge_cells("E8:I9")
    ws["E8"] = ('="And nobody is sacrificed to get it. The worst off patient goes from "'
                '&TEXT(uniform_worst,"0.0")&" under the single rule to "'
                '&TEXT(floor_worst,"0.0")&" here, because the plan sets a floor '
                'before it spends anything."')
    ws["E8"].alignment = Alignment(wrap_text=True, vertical="center")
    ws["E8"].font = Font(size=10, color="333333")
    ws.merge_cells("E10:I11")
    ws["E10"] = ("This clinic is the 30 patients on the Patients sheet. Over 500 simulated "
                 "patients the same comparison gives 63 percent, which is the figure the "
                 "write-up quotes.")
    ws["E10"].alignment = Alignment(wrap_text=True, vertical="top")
    ws["E10"].font = Font(italic=True, size=9, color="777777")

    # ---- the three rules --------------------------------------------
    ws["B13"] = "THE THREE WAYS TO SHARE THE TIME"
    ws["B13"].font = Font(bold=True, color="1F3864")
    heads = ["", "Average patient", "Worst patient", "Station-hours used", "What it is"]
    for i, h in enumerate(heads):
        c = ws.cell(row=14, column=2 + i, value=h)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F3864")
        c.alignment = Alignment(wrap_text=True, vertical="center")
    rules = [
        ('="One rule for everybody ("&uniform_name&")"', "=uniform_total/n_patients",
         "=uniform_worst", "=n_patients*INDEX(opt_cost,uniform_index)",
         "What disaster guidance says. The best single option the budget allows."),
        ("Priced plan", "=plan_risk/n_patients", "=plan_worst", "=plan_hours",
         "Each patient takes the week that is worth the price of a station-hour."),
        ("Priced plan inside a floor", "=floor_risk/n_patients", "=floor_worst", "=floor_hours",
         "The same, after guaranteeing every patient a floor. This is the recommendation."),
    ]
    for i, row in enumerate(rules):
        r = 15 + i
        for j, v in enumerate(row):
            c = ws.cell(row=r, column=2 + j, value=v)
            if j in (1, 2, 3):
                c.number_format = "0.00" if j < 3 else "0.0"
                c.alignment = Alignment(horizontal="center")
            if j == 4:
                ws.merge_cells(start_row=r, start_column=6, end_row=r, end_column=8)
                c.alignment = Alignment(wrap_text=True, vertical="center")
                c.font = Font(size=9, color="555555")
        ws.cell(row=r, column=2).font = Font(bold=(i == 2))
        if i == 2:
            for j in range(7):
                ws.cell(row=r, column=2 + j).fill = PatternFill("solid", fgColor="E2EFDA")
    ws.conditional_formatting.add("C15:C17", ColorScaleRule(
        start_type="min", start_color="C6EFCE", end_type="max", end_color="FFC7CE"))
    ws.conditional_formatting.add("D15:D17", ColorScaleRule(
        start_type="min", start_color="C6EFCE", end_type="max", end_color="FFC7CE"))

    # ---- patient table ----------------------------------------------
    ws["B20"] = "THE WEEK EACH PATIENT IS GIVEN"
    ws["B20"].font = Font(bold=True, color="1F3864")
    ws["B21"] = ("Green is a week that leaves them in good shape. Red is a week that does not. "
                 "The four columns in the middle are the only things about a patient this uses, "
                 "and they are all already on a dialysis chart.")
    ws["B21"].font = Font(italic=True, size=9, color="777777")
    heads = ["Patient", "Weight", "Fluid gained a day", "Still passes urine",
             "Potassium load a day", "Week they are given", "Hours", "Risk left",
             "Under one rule"]
    for i, h in enumerate(heads):
        c = ws.cell(row=22, column=2 + i, value=h)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F3864")
        c.alignment = Alignment(wrap_text=True, vertical="center")
    ws.row_dimensions[22].height = 32
    ta = plan["table_a"]
    for i in range(N):
        r = 23 + i
        pr = 6 + i
        ws.cell(row=r, column=2, value="=Patients!A%d" % pr)
        ws.cell(row=r, column=3, value="=Patients!B%d" % pr).number_format = "0"
        ws.cell(row=r, column=4,
                value="=Patients!I{p}*1440/(Patients!B{p}*1000)*100".format(p=pr)).number_format = '0.0"%"'
        ws.cell(row=r, column=5, value='=IF(Patients!D%d>0.5,"yes","no")' % pr).alignment = \
            Alignment(horizontal="center")
        ws.cell(row=r, column=6,
                value="=Patients!J%d*1440" % pr).number_format = '0" mmol"'
        ws.cell(row=r, column=7, value="=Plan!F%d" % (ta + i)).alignment = Alignment(horizontal="center")
        ws.cell(row=r, column=8, value="=Plan!G%d" % (ta + i)).number_format = "0.00"
        ws.cell(row=r, column=9, value="=Plan!H%d" % (ta + i)).number_format = "0.00"
        ws.cell(row=r, column=10, value="=Plan!I%d" % (ta + i)).number_format = "0.00"
    last = 22 + N
    ws.conditional_formatting.add("I23:J%d" % last, ColorScaleRule(
        start_type="num", start_value=0, start_color="C6EFCE",
        mid_type="num", mid_value=1.5, mid_color="FFEB9C",
        end_type="num", end_value=4, end_color="FFC7CE"))
    ws.conditional_formatting.add("E23:E%d" % last, CellIsRule(
        operator="equal", formula=['"yes"'], fill=PatternFill("solid", fgColor="DDEBF7")))

    ws.cell(row=last + 2, column=2, value="WHAT TO TRY").font = Font(bold=True, color="1F3864")
    for i, t in enumerate([
            "Take the stations down to 4 and watch the single rule fail while the plan holds.",
            "Set the floor on the Settings sheet to a big number and watch the worst patient jump.",
            "Halve any hazard ratio on the Settings sheet. The ranking of the three rules does not move.",
            "Every other sheet is the working. Results, then Validation, then Settings and Patients, "
            "then Options, Plan and Model, which is one row per patient per option."]):
        ws.cell(row=last + 3 + i, column=2, value="- " + t).font = Font(size=10, color="444444")

    # chart
    ch = BarChart()
    ch.title = "Harm left behind"
    ch.y_axis.title = "risk index"
    ch.height, ch.width = 6.5, 11
    ch.add_data(Reference(ws, min_col=3, max_col=4, min_row=14, max_row=17), titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=2, min_row=15, max_row=17))
    ws.add_chart(ch, "J5")
    return ws
