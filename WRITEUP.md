# Who gets the machine, and for how long

**Track. Optimization & Decision Science**

**The decision.** A dialysis clinic has lost part of its capacity, to a storm, a power
failure or a water fault. Every patient on its register still needs the machine. For the
week ahead, how many sessions should each patient get, and how long should each session
run, with the station-hours the clinic still has?

**One key result.** At 70 percent of normal capacity, pricing station-hours and letting
each patient take the week that is worth its price leaves 63 percent less expected harm
than the best single rule applied to everyone, and cuts the worst patient's risk from 19
to 2.3 on the same index. Guaranteeing that floor for every patient costs 0.7 percent of
the gain. The result holds in all 19 sensitivity variants tested, with the margin between
36 and 76 percent. The workbook, with its own clinic of 30 patients, says the same, and at
its default setting of 6 stations for 10 hours over 5 days, the best single rule leaves
2.08 per patient and the priced plan 0.60, a fall of 71 percent, with the worst patient
going from 9.96 to 1.84.

The whole model is in `Dialysis_time_triage.xlsx`. Open it, change the stations on the
Settings sheet, and every number in it moves.

The entry people actually use is an app, [Who gets the machine, and for how
long](https://datastudio.google.com/u/0/reporting/82ad339c-2bc0-42da-ad44-500166680afd),
built in Looker Studio with no code. It is the front end, not the engine. Three sliders
set the stations, the hours and the days, and it shows the three ways of sharing the week
side by side and the week every patient ends up with. The page is written for a reader who knows no medicine and no mathematics, so it leads with one number, 71 percent less harm for the typical patient than giving everybody the same cut, and every label on it is in everyday words. It does not solve the problem while
the slider moves. The workbook model was run at twenty levels of capacity, from 20 to 397
station-hours a week, the plan at each level was written to a Google Sheet, and a
calculated field in the app picks the largest level the clinic can afford. The rows
behind the app were compared with the saved workbook for all 30 patients and agree
exactly, and the app's own totals were checked at two different slider settings against
the workbook and the Python.

---

## 1. Why this problem

When a clinic loses capacity, published disaster guidance gives one rule for everybody.
Shorten every session to three hours. Or move everybody to twice a week. The World
Congress of Nephrology spotlight session on kidney care in disasters, ASPR TRACIE's
post-disaster dialysis guidance and the one published natural experiment, a London
programme that moved 166 patients to twice-weekly dialysis in spring 2020, all work this
way, which is to pick a single reduced prescription and then choose which patients it is applied to.

That is strange, because dialysis patients are not alike in the way that matters here.
One passes 900 mL of urine a day and gains 1 percent of body weight between sessions.
The next passes none and gains 4 percent. The first can lose a session and barely notice.
The second cannot. Nobody appears to have asked how much a clinic gains by matching the
cut to the patient, or what it costs to do that fairly.

## 2. The model

### 2.1 Quantities and units

| Symbol | Meaning | Unit |
|---|---|---|
| $V$ | urea distribution volume | mL |
| $W$ | dry weight | kg |
| $K_d$ | dialyser urea clearance | mL/min |
| $K_{ru}$ | residual kidney urea clearance | mL/min |
| $G$ | urea nitrogen generation | mg/min |
| $g$ | interdialytic fluid gain | mL/min |
| $L$ | net potassium load reaching the blood | mmol/min |
| $n$, $h$ | sessions per week, hours per session | - |
| $B$ | station-hours the clinic has for the week | h/week |
| $c_j$ | station-hours option $j$ costs, turnover included | h/week |
| $R_{ij}$ | risk index of patient $i$ on option $j$ | - |

A station-hour is the unit of account. A session of $h$ hours occupies a station for
$h + 0.75$ hours, because a patient must be taken off, the station cleaned, and the next
patient set up. That 45 minutes is station time that treats nobody, and it is why four
short sessions are not free.

### 2.2 Dialyser clearance

$K_d$ comes from Michaels' equation, from the dialyser's mass transfer area coefficient
$K_oA$ and the blood and dialysate flows. It is written out column by column on the
Patients sheet.

### 2.3 Fluid

Fluid accumulates whenever the patient is off the machine, so the volume to be removed in
a session is $g$ times the preceding gap. The ultrafiltration rate is that volume divided
by the session length and the patient's weight. This is exact arithmetic, not a model,
and it is the single biggest driver of the answer, because a 4-hour session after a 3-day gap
removes fluid half as fast as a 2-hour session after the same gap.

### 2.4 Urea

Single-pool $Kt/V$ is $(K_d + K_{ru})t/V$. Tattersall's correction turns that into the
equilibrated value that accounts for rebound after the session, and Leypoldt's formula
turns the equilibrated value into the weekly standardised dose, stdKt/V, which is the
measure that lets 2-hour and 4-hour weeks be compared at all. Residual kidney clearance
is added as its own continuous clearance.

### 2.5 Potassium, and the one piece of real mathematics

Potassium sits in two pools, the blood and the cells, joined by a transfer clearance
$K_c$. During a session the dialyser pulls only from the blood, at $K_{dk}$. Those two
clearances act in series on the body as a whole, so the body behaves as one pool with

$$K_{\text{eff}} = \frac{K_{dk} K_c}{K_{dk} + K_c}$$

This matters. It is why a short session does not remove potassium in proportion to its
length, and why the cells, not the dialyser, set the ceiling on how fast potassium can
come out. With that substitution each stretch of the week is a first-order linear
equation with an exact solution.

- on the machine, $k \mapsto k_\infty + (k - k_\infty)a$, with $a = e^{-K_{\text{eff}} t / V_{\text{tot}}}$ and $k_\infty = \text{bath} + L/K_{\text{eff}}$
- off the machine, $k \mapsto k + L \cdot \text{gap} / V_{\text{tot}}$

A week is those maps composed, which is affine in $k$, so the periodic steady state is
the fixed point of an affine map and is available in closed form.

$$k_1 = \frac{\sum_{i=1}^{n} a^{\,n-i}\left[(1-a)k_\infty + L g_i / V_{\text{tot}}\right]}{1 - a^n}$$

No iteration, no solver, no time stepping. That is what makes the whole thing fit in a
spreadsheet, where columns X to AD of the Model sheet are this formula, written out.

### 2.6 The risk index

Four things can go wrong in a reduced week, and each has a published association with
harm. Each becomes an excess log-hazard, and they add.

| Term | Anchor | Source |
|---|---|---|
| ultrafiltration rate above 10 mL/kg/h | HR 1.59 at above 13 | HEMO Study, 1846 patients |
| pre-dialysis potassium above 6.0 mmol/L | HR 1.32, with a steeper term above 6.5 | cohort of 1117 patients |
| stdKt/V below 2.1 | OR 2.16 for 3 or more missed sessions | 386 patients after Hurricane Katrina |
| interdialytic gain above 4 percent of body weight | HR 1.30 | DOPPS |

The index is $\exp(\sum \text{terms}) - 1$, the excess weekly hazard, where 0 is a well
dialysed week. **It is a ranking device, not a prediction of death.** Every anchor is
halved and doubled in section 5 and the answer does not change.

## 3. The decision problem

Patient $i$ gets exactly one option $j$ from a menu of twelve, costing $c_j$
station-hours and leaving risk $R_{ij}$.

$$\min \sum_i \sum_j R_{ij}x_{ij} \quad \text{s.t.} \quad \sum_{ij} c_j x_{ij} \le B, \quad \sum_j x_{ij} = 1, \quad x_{ij} \in \{0,1\}$$

This is the multiple-choice knapsack problem. Relaxing the budget with a price $\lambda$
on station-hours breaks it into one independent choice per patient, which is to take the option
minimising $R_{ij} + \lambda c_j$. Raise $\lambda$ until the plan fits. That is the price
ladder on the Plan sheet, and it is the whole optimiser, twenty rows of arithmetic.

Weak duality gives a lower bound at the same $\lambda$, so the gap is computed rather
than assumed. Against an exact dynamic program on sub-cohorts the priced plan is within
0.6 percent of the true optimum, and usually exact.

$\lambda$ is not an artefact. It is the price of a station-hour in risk units, and it is
the one number a clinic needs to run this at the desk, because with $\lambda$ in hand, each
patient's week is decided from their own chart, with no reference to anyone else.

### The floor

Pure minimisation of the total will sacrifice someone. It does, here, and at severe shortage
it parks a few patients on one session a week, because their index saturates and they are
cheap to harm. That is both ethically wrong and outside the range where the index is
anchored, so the model carries a constraint instead of an apology. Bisecting on a cap
and asking for the cheapest option meeting it for every patient gives the lowest floor
the budget can pay for. The floor ladder on the Plan sheet does that bisection.

## 4. Validation

**Against published distributions.** Run the model on a normal week, everyone on three
4-hour sessions, and compare it with what clinics report. Eight of eight outputs land
inside the published range. Weekly dose 2.41 against a KDOQI target of 2.3. Pre-dialysis
BUN 65 mg/dL against 45 to 70. Pre-dialysis potassium mean 4.85 and SD 1.02 against 5.0
and 0.8, with 10.6 percent above 6.0 mmol/L against a published 8 percent. Potassium
removed 65 mmol a session against a published 40 to 80. Ultrafiltration 2.19 L a session
against about 2.3. Peak weight gain 3.85 percent against about 3.5.

**Against a case it was not fitted to.** In spring 2020 a London programme moved 166 of
432 patients to twice-weekly dialysis for four weeks. 19 of 166 (11.4 percent) had to be
moved back for fluid overload, 4 (2.4 percent) for hyperkalaemia, and median pre-dialysis
potassium rose 0.20 mmol/L. The model, given the same selection rule, says 11.3 percent,
2.4 percent and +0.25.

That agreement is not free, and the way it failed first is the most useful thing in this
project. The first version of the model predicted a potassium rise of +0.96 mmol/L and
22.6 percent needing to be moved back. It was missing the fact that a patient who loses
dialysis time is counselled and started on a binder. One parameter was added, the drop in
net potassium load at that point, and fitted to the potassium rise alone. It comes out at
0.25. The two fluid numbers were then left to fall where they may, and they land on 11.3
and 2.4. One fitted parameter, three published outcomes. The same cohort also shows what
the parameter is not, because there is no matching fluid response, since thirst is harder to
counsel than diet.

**Against a trial it was never shown.** The FHN Daily Trial found that more frequent,
shorter sessions beat fewer, longer ones at full capacity. Compare options here at
matched station-hours and the model agrees above about 11 station-hours a patient, which
is where that trial sat. Below 11 it reverses, and fewer, longer sessions win, because by
then the sessions are short enough that the ultrafiltration rate becomes the binding
problem. The model reproduces a known trial result and then says where it stops holding,
which is exactly the region a clinic in a shortage is in.

**Numerically.** The time-stepped simulation is converged, and halving the step changes every
output by less than 0.1 percent, and the week-to-week drift at steady state is 0.013
percent. Against that simulation the workbook's closed form is exact on fluid, and sits
at a median of 1.8 percent on weekly dose and 1.5 percent on peak potassium, with 95th
percentiles of 22.9 and 12.6 percent on the extreme one-session week that no plan should
use. The plan the workbook picks, judged by the full simulation, captures about 90
percent of the benefit the simulation's own plan would get.

**The workbook against itself.** `check_workbook.py` recalculates all 42,790 cells and
compares them with the same model written independently in Python. All 1,800 kinetic
cells and all 360 risk cells agree to 0.000000 percent, and the plan the workbook's price
ladder picks is within 1.22 percent of the exact optimum for its budget.

## 5. Sensitivity

Every anchor halved and doubled, one at a time. The risk index made additive instead of
multiplicative. The behavioural response set to 0, 0.15 and 0.35. Residual kidney
function at 15 and 65 percent of the register. Turnover at 20 and 70 minutes. And five
fresh cohorts.

| Variant | Priced plan beats the single rule by |
|---|---|
| base case | 62.6% |
| ultrafiltration anchor halved / doubled | 55.2% / 75.8% |
| potassium anchor halved / doubled | 62.5% / 63.1% |
| acute hyperkalaemia anchor halved / doubled | 62.0% / 63.8% |
| underdialysis anchor halved / doubled | 63.5% / 62.0% |
| fluid overload anchor halved / doubled | 59.7% / 67.7% |
| additive index instead of multiplicative | 36.4% |
| no behavioural response | 69.8% |
| residual kidney function 15% / 65% | 51.0% / 69.8% |
| turnover 20 / 70 minutes | 72.4% / 64.4% |
| five fresh cohorts | 59.7% to 65.2% |

Nothing reverses the conclusion. The weakest variant, 36 percent, is the one that
discards the multiplicative structure entirely, and the other eighteen run from 51 to 76
percent.

**What would change the recommendation.** Three things, and the model says how much of
each it takes.

1. *Bad data.* The plan is only as good as the numbers on the chart. With every patient
   parameter known to within 10 percent, 93 percent of the benefit survives. At 25
   percent error, 45 percent survives. At 50 percent error the plan is worse than
   treating everyone the same. A clinic without current weights and potassiums should
   not do this.
2. *Enough capacity.* The proportional gain holds up when the shortage is mild, but the
   stakes shrink. At full capacity the best single rule leaves 0.48 on the index and the
   priced plan 0.10, an 80 percent cut but a small absolute one, against 1.97 and 0.74 at
   70 percent capacity. The case for doing this rests on how much harm is on the table,
   not on the percentage.
3. *A different menu.* If the clinic cannot run four sessions a week for anyone, the
   margin falls, because a large part of the gain is moving fluid-loaded patients to
   shorter, more frequent sessions.

The good news is in the other direction, because the four numbers that drive the whole plan are
weight, weight gain between sessions, pre-dialysis potassium and urine output. All four
are already on every dialysis chart. Running the optimisation with only those, and cohort
medians for everything else, captures the full benefit.

## 6. What a clinic should do

When capacity is lost, do not shorten everyone and do not cut everyone to twice a week.
Instead, do these three things.

1. Set the floor first. Find the lowest individual risk the remaining station-hours can
   guarantee for every patient, and give every patient at least that. Nobody is
   sacrificed, and it costs under 1 percent of the achievable gain.
2. Then price the rest. Raise the price of a station-hour until the plan fits, and let
   each patient take the week that is worth its price from their own four numbers.
3. Expect the plan to be uneven and defend it. At 70 percent capacity it gives some
   patients more dialysis than a normal week, in shorter, more frequent sessions, and
   takes a whole session from patients who still pass urine. That is the point.

## 7. Limitations

The index ranks, it does not predict. The anchors come from observational cohorts, and
one of them, the acute hyperkalaemia multiplier, is a stand-in rather than a measured
hazard ratio. The patients are synthetic, drawn from published distributions, because no
individual-level register is public at this detail. The ranking survives shifting every
distribution, but the absolute numbers should not be quoted. The model assumes patients
can be scheduled freely, which ignores transport, staffing and the fact that some
patients cannot come on a Sunday. It treats a week in isolation, so it has nothing to say
about a shortage lasting a month. And it says nothing about the hardest real decision,
which is when to transfer patients to another unit rather than ration the one they are at.

## 8. Reproducing this

- Open `Dialysis_time_triage.xlsx`. It opens on a Dashboard where you set the stations, hours and
  days there, and read the answer and every patient's week off the same screen. The
  inputs are the yellow cells there and on the Settings and Patients sheets, and every
  result is a formula over them, with nothing pasted in. Behind the Dashboard are
  Results, Validation, Sources and AI, then Settings and Patients, then the working in
  Options, Plan and Model. No macros, and it opens in Excel or Google Sheets.
- `python check_workbook.py` recalculates the workbook and compares it, cell by cell,
  with the same model written independently in Python, and with the minute-by-minute
  simulation.
- `python validation.py` runs the five validation checks in section 4.
- `python run_all.py` runs everything in section 5. Seed 20261227 throughout.
- `python make_app_data.py` rebuilds the flat tables the app reads, and
  `python check_app_data.py` compares them with the saved workbook patient by patient.
  `app/looker_fields.txt` holds the two calculated fields the app uses, so the app can be
  rebuilt from the data alone.

AI assistance is disclosed in full on the Sources and AI sheet of the workbook, and in
the AI section of `DEVPOST.md`. In short, Claude proposed this problem, built the model
and wrote the workbook, built the app, and wrote the cross-check and this text. The
entrant set the bar, chose this problem from three, asked for an app built with no code
rather than a bare spreadsheet, and checked the result.
What the conclusion rests on is the cell-by-cell agreement with an independent
implementation, the published validation, and the exact optimality bound, all of which
anyone can rerun.


## Figures

![Harm against capacity](figures/fig1_capacity.png)

![More sessions or longer ones](figures/fig2_crossover.png)

![Who the plan gives time to](figures/fig3_who.png)
