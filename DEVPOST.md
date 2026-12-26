# Who gets the machine, and for how long

**Tagline.** A dialysis clinic comes out of a storm with 70 percent of its machine time.
This app decides who gets how much of it, and leaves 63 percent less harm than the rule
the guidance gives.

---

**Track.** Optimization & Decision Science

**The decision.** A dialysis clinic has lost part of its capacity to a storm, a power
failure or a water fault. Every patient on its register still needs the machine. For the
week ahead, how many sessions should each patient get, and how long should each session
run, with the station-hours the clinic still has.

**One key result.** At 70 percent of normal capacity, pricing station-hours and letting
each patient take the week that is worth its price leaves 63 percent less expected harm
than the best single rule applied to everyone, and brings the worst patient's risk down
from 19 to 2.3 on the same index. Guaranteeing that floor for every patient costs 0.7
percent of the gain. That 63 percent is the average over 500 simulated patients. The
thirty patient clinic the app opens on gives 71 percent, which is why the app shows the
larger number.

**The app.** [Who gets the machine, and for how long](https://datastudio.google.com/u/0/reporting/82ad339c-2bc0-42da-ad44-500166680afd)
is built in Looker Studio with no code. Move three sliders to what the clinic still has,
the stations still working, the hours the unit can open and the days it opens, and the
app shows what each way of sharing the week leaves behind, and the week every one of the
30 patients ends up with, with the patients still carrying the most harm shaded. The
page leads with one number, 71 percent, written out as less harm for the typical patient
than giving everybody the same cut, and every label on the page is in everyday words
rather than clinical ones.

**What is behind the app, honestly.** The model is a spreadsheet,
Dialysis_time_triage.xlsx, where every result is a formula over the inputs and nothing is
pasted in. The spreadsheet is the thing that does the mathematics. The app does not solve
the problem while you drag a slider. The same spreadsheet model was run across twenty
levels of capacity, from 20 to 397 station-hours a week, and the plan it produces at each
level was written to a Google Sheet. The sliders multiply out to station-hours, a
calculated field picks the largest level the clinic can afford, and the app shows that
level. So the arithmetic a judge can audit is in the workbook, and the app is the front
end on it. Both are in this entry, and the numbers in the app have been compared with the
workbook cell by cell.

## Why this problem

When a clinic loses capacity, published disaster guidance gives one rule for everybody.
Shorten every session to three hours. Or move everybody to twice a week. The ASPR TRACIE
guidance, the World Congress of Nephrology session on kidney care in disasters, and the
one published natural experiment, a London programme that moved 166 patients to twice
weekly dialysis in spring 2020, all work the same way. Pick one reduced prescription,
then choose who it is applied to.

That is strange, because dialysis patients are not alike in the way that matters here.
One passes 900 mL of urine a day and gains 1 percent of body weight between sessions. The
next passes none and gains 4 percent. The first can lose a session and barely notice. The
second cannot. Nobody seems to have asked what matching the cut to the patient is worth,
or what it costs to do that fairly.

## What the model does

Four things can go wrong in a reduced week, and the workbook works out all four for every
patient against every option.

Fluid builds up whenever a patient is off the machine, so the volume to be pulled out is
the gain rate times the gap before the session, and the ultrafiltration rate is that
volume over the session length and the body weight. A four hour session after a three day
gap pulls fluid out half as fast as a two hour session after the same gap.

Urea clearance comes from Michaels' equation for the dialyser, Tattersall's correction
for the rebound after a session, and Leypoldt's formula for the weekly standardised dose,
which is the only measure that lets a two hour week and a four hour week be compared.

Potassium is the interesting one. It sits in two pools, the blood and the cells, joined by
a transfer clearance. The dialyser pulls only from the blood, so the two clearances act in
series on the body as a whole, and the effective clearance is their harmonic combination.
That is why a short session does not take out potassium in proportion to its length, and
why the cells, not the dialyser, set the ceiling. With that one substitution each stretch
of the week is a first order linear equation with an exact solution, a week is those
solutions composed, and because the composition is affine the periodic steady state is
the fixed point of an affine map. It is available in closed form, with no iteration and no
solver, which is the reason the whole model fits in a spreadsheet.

Each of the four outputs then becomes an excess log hazard, anchored to a published
association, and the four add. Ultrafiltration above 10 mL/kg/h, hazard ratio 1.59 at
above 13, from the HEMO Study of 1846 patients. Pre dialysis potassium above 6.0 mmol/L,
hazard ratio 1.32, from a cohort of 1117. Weekly dose below a standardised Kt/V of 2.1,
odds ratio 2.16 for three or more missed sessions, from 386 patients after Hurricane
Katrina. Weight gain above 4 percent of body weight, hazard ratio 1.30. The index is a
ranking device built from those numbers, not a prediction of death, and every anchor is
halved and doubled in the sensitivity work.

## The decision problem, and why a spreadsheet can solve it

Each patient takes exactly one option from a menu of twelve, costing station-hours and
leaving a risk. Minimising total risk under the budget is the multiple choice knapsack
problem. Relaxing the budget with a price on station-hours breaks it into one independent
choice per patient, take whichever option minimises risk plus price times cost, and
raising the price until the plan fits gives the answer. That is the price ladder on the
Plan sheet of the workbook, twenty rows of arithmetic, and it is the entire optimiser.

The price is not an artefact. It is what a station-hour is worth in risk, and it is the
one number a clinic needs at the desk. With it in hand, each patient's week is decided
from their own chart with no reference to anyone else.

Pure minimisation of a total will sacrifice someone, and it does here. At severe shortage
it parks a few patients on one session a week, because their index saturates and they are
cheap to harm. That is wrong, and it is also outside the range the index is anchored in,
so the model carries a constraint rather than an apology. Bisecting on a cap and asking
for the cheapest option that meets it for every patient gives the lowest floor the budget
can pay for. That is the floor ladder, and it is the rule I would actually recommend.

## Validation

Eight of eight outputs land inside the published range for a normal week where everyone
gets three four hour sessions. Weekly dose 2.41 against a KDOQI target of 2.3. Pre
dialysis BUN 65 mg/dL against 45 to 70. Pre dialysis potassium mean 4.85 and SD 1.02
against 5.0 and 0.8, with 10.6 percent above 6.0 against a published 8 percent. Potassium
removed 65 mmol a session against a published 40 to 80. Ultrafiltration 2.19 L a session
against about 2.3. Peak weight gain 3.85 percent against about 3.5.

Then a case the model was not fitted to. In spring 2020 a London programme moved 166 of
432 patients to twice weekly dialysis for four weeks. 19 of 166, or 11.4 percent, had to
be moved back for fluid overload, 4, or 2.4 percent, for hyperkalaemia, and median pre
dialysis potassium rose 0.20 mmol/L. Given the same selection rule, the model says 11.3
percent, 2.4 percent and plus 0.25.

That agreement was not free, and how it failed first is the most useful thing in this
project. The first version predicted a potassium rise of 0.96 mmol/L and 22.6 percent
needing to go back. It was missing the fact that a patient who loses dialysis time is
counselled and started on a binder. One parameter was added for that, fitted to the
potassium rise alone, and it comes out at 0.25. The two fluid numbers were left to fall
where they may, and they land on 11.3 and 2.4. One fitted parameter, three published
outcomes. The same cohort also shows what the parameter is not, because there is no
matching fluid response. Thirst is harder to counsel than diet.

Then a trial the model was never shown. The FHN Daily Trial found that more frequent
shorter sessions beat fewer longer ones at full capacity. Compared at matched station
hours the model agrees above about 11 station-hours a patient, which is where that trial
sat, and reverses below it, because by then the sessions are short enough that the
ultrafiltration rate becomes the binding problem. The model reproduces a known trial
result and then says where it stops holding, which is the region a clinic in a shortage
is actually in.

Finally the workbook against itself. A second implementation in Python, written from the
differential equations rather than the closed form, recalculates all 42,790 cells and
compares them. All 1800 kinetic cells and all 360 risk cells agree to 0.000000 percent,
and the plan the price ladder picks is within 1.22 percent of the exact optimum, proved
against a dynamic program.

## Sensitivity, and what would change the recommendation

Every anchor halved and doubled one at a time, the index made additive instead of
multiplicative, the behavioural response set to 0, 0.15 and 0.35, residual kidney
function at 15 and 65 percent of the register, turnover at 20 and 70 minutes, and five
fresh cohorts. Nineteen variants. In every one the priced plan beats the best single
rule, by between 36 and 76 percent. The weakest of them, 36 percent, is the one that
throws away the multiplicative structure of the index entirely. Leaving that aside, the
other eighteen run from 51 to 76 percent.

Three things would change the advice, and the model says how much of each it takes.

Bad data. The plan is only as good as the chart. With every patient number known to
within 10 percent, 93 percent of the benefit survives. At 25 percent error, 45 percent
survives. At 50 percent error the plan is worse than treating everyone the same. A clinic
without current weights and potassiums should not do this.

Enough capacity. The proportional gain does not fade away when the shortage is mild, but
the stakes do. At full capacity the best single rule leaves 0.48 on the index and the
tailored plan 0.10, which is 80 percent less harm but a small absolute difference. At 70
percent capacity the same comparison is 1.97 against 0.74. So the case for doing this
rests on how much harm is on the table, not on the percentage, and a clinic that has lost
little has little to gain.

A narrower menu. If a clinic cannot run four sessions a week for anybody, the margin
falls, because a large part of the gain is moving fluid loaded patients to shorter, more
frequent sessions.

The good news runs the other way. The four numbers that drive the whole plan are weight,
weight gain between sessions, pre dialysis potassium and urine output, and all four are
already on every dialysis chart. Running the optimisation with only those, and cohort
medians for everything else, captures essentially the full benefit.

## What a clinic should do

Do not shorten everyone, and do not cut everyone to twice a week.

Set the floor first. Find the lowest individual risk the remaining station-hours can
guarantee for every patient, and give every patient at least that. Nobody is sacrificed,
and it costs under 1 percent of the achievable gain.

Then price the rest. Raise the price of a station-hour until the plan fits, and let each
patient take the week that is worth its price from their own four numbers.

Expect the plan to look uneven, and defend it. At 70 percent capacity it gives some
patients more dialysis than a normal week, in shorter and more frequent sessions, and
takes a whole session away from patients who still pass urine. That is the point.

## Limitations

The index ranks, it does not predict. Its anchors come from observational cohorts, and
one of them, the acute hyperkalaemia multiplier, is a stand in rather than a measured
hazard ratio. The patients are synthetic, drawn from published distributions, because no
register is public at this level of detail. The ranking survives shifting every
distribution, but the absolute numbers should not be quoted. The model assumes patients
can be scheduled freely, which ignores transport, staffing, and the fact that some
patients cannot come on a Sunday. It treats one week in isolation, so it has nothing to
say about a shortage lasting a month. And it is silent on the hardest real decision,
which is when to move patients to another unit instead of rationing the one they are at.

## How to reproduce it

Open the app and move the sliders. Six stations, ten hours and five days is 300
station-hours, which is the 70 percent week the result above is quoted at.

Open Dialysis_time_triage.xlsx for the model itself. Nothing in it is pasted in. Change
the stations, the hours or the days on its Dashboard or Settings sheet and read the
Results sheet.

With Python 3.11 and the packages in requirements.txt, check_workbook.py recalculates the
workbook and compares every cell with an independent implementation, check_app_data.py
compares the rows behind the app with the workbook, validation.py runs the five
validation checks, and run_all.py runs the sensitivity work. The seed is 20261227
throughout.

## Credits

Every source is on the Sources and AI sheet of the workbook, with what is taken from it.
The main ones are the HEMO Study for ultrafiltration rate, Kutner and colleagues for
missed sessions after Hurricane Katrina, KDOQI for the dose target, Michaels, Tattersall
and Leypoldt for the clearance formulas, and the London twice weekly cohort of 2020 for
the case the model is tested against.

## AI assistance, disclosed

Claude, by Anthropic, did most of the work on this entry, and the disclosure should be
read that way. It searched the literature for a decision in disaster medicine that
nobody had modelled, proposed this problem as one of three, built the risk index from the
published hazard ratios, derived the series clearance reduction and the pricing argument,
wrote the workbook, built the app in Looker Studio, wrote the independent Python cross
check, and drafted this text.

My part was setting the bar it had to clear, picking this problem from the three it put
in front of me, deciding the entry had to be something a judge could open and change rather than code,
asking for an app rather than a bare spreadsheet, and reading and checking what came
back.

What the result rests on rather than on trust. Every published figure quoted here was
read from its source rather than recalled. The workbook is checked cell by cell against a
second implementation written from the differential equations instead of the closed form,
and all 1800 kinetic cells agree to 0.000000 percent. That simulation is checked against
published distributions, and against a cohort it was not fitted to. The optimiser's
answer is checked against an exact dynamic program, which bounds the gap at 1.22 percent.
The rows behind the app were compared with the workbook for all 30 patients
and agree exactly. Anyone can rerun all of that from the files.
