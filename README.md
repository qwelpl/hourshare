# Who gets the machine, and for how long

A dialysis clinic that has lost capacity has to decide, for the week ahead, how many
sessions each patient gets and how long each session runs. Published disaster guidance
gives one rule for everybody. This model asks what matching the cut to the patient is
worth, and what it costs to do that fairly.

**The answer.** At 70 percent of normal capacity, pricing station-hours leaves 63 percent
less expected harm than the best single rule, and guaranteeing a floor for every patient
costs 0.7 percent of that gain while cutting the worst patient's risk by a factor of
eight.

## What to open

| What | What it is |
|---|---|
| [the app](https://datastudio.google.com/u/0/reporting/82ad339c-2bc0-42da-ad44-500166680afd) | **the entry.** Built in Looker Studio with no code. Three sliders for the stations, the hours and the days, a comparison of the three ways of sharing the week, and every patient's week. It reads a Google Sheet holding the plan this workbook produces at twenty levels of capacity, so the app is the front end and the workbook is the engine. It leads with one number, 71 percent less harm for the typical patient than giving everybody the same cut, and every label on it is in everyday words. |
| `Dialysis_time_triage.xlsx` | **the model.** Opens on a Dashboard where you set the stations, hours and days and read the answer and every patient's week off one screen. The inputs are the yellow cells, and every result is a formula over them. No macros, Excel or Google Sheets. |
| `WRITEUP.md` | the full write-up, with equations, validation, sensitivity, recommendation and limitations |
| `figures/` | three figures from the cross-check |
| `app/` | the flat tables behind the app, and the Looker Studio formulas, written by `make_app_data.py` |
| `app_screenshot.png` | the whole app as it looks at six stations, ten hours and five days |

## The cross-check

The workbook is the model. The Python here is an independent second implementation, used
to check it and to run the wider experiments.

```
pip install numpy scipy matplotlib openpyxl formulas
python check_workbook.py     # recalculates the workbook, compares every cell with Python
python validation.py         # the five validation checks in section 4 of the write-up
python run_all.py            # the sensitivity work in section 5 (about 10 minutes)
python make_workbook.py      # rebuilds the workbook from scratch
soffice --headless --convert-to xlsx Dialysis_time_triage.xlsx   # stores the calculated values alongside the formulas
python make_app_data.py      # rebuilds the tables behind the app
python check_app_data.py     # compares those tables with the saved workbook, patient by patient
python make_figures.py       # rebuilds the figures
```

| File | What it holds |
|---|---|
| `src/kinetics.py` | the two-pool urea and potassium model, integrated minute by minute |
| `src/closed_form.py` | the exact phase-by-phase solution of the same system |
| `src/sheet_model.py` | the reduced model, exactly as the workbook computes it |
| `src/risk.py` | the risk index and its published anchors |
| `src/allocate.py` | the priced plan, the exact dynamic program, the floor, and the baselines |
| `src/cohort.py` | the synthetic cohort and the distributions it is drawn from |

Seed 20261227 throughout. Python 3.11, numpy 2.x.

## Sources and AI

Every source is listed on the Sources and AI sheet of the workbook, with what is taken
from it, and so is the use of AI. Claude proposed the problem, built the model and wrote
the workbook, built the app in Looker Studio, and wrote this cross-check and the
write-up. The entrant set the bar it had to clear, chose this problem from three, asked
for an app built with no code rather than a bare spreadsheet, and checked the result. The checks that the conclusion rests on are all rerunnable from this folder.
