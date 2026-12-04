# Earned Value Calculator (EVM)

A small, dependency-free Python tool that applies **Earned Value Management** — the PMP method for measuring whether a project is *truly* on schedule and on budget — and turns four numbers into a full status report with forecasts and a plain-English health check.

Percent-complete claims ("we're about 60% done") are guesses. EVM replaces them with measurements: it compares the budgeted value of the work actually accomplished against what was planned and what was actually spent, then projects where the project will land if nothing changes.

## The four inputs

| Symbol | Name | Meaning |
|---|---|---|
| **PV** | Planned Value | Budgeted cost of the work *scheduled* to be done by now |
| **EV** | Earned Value | Budgeted cost of the work *actually performed* by now |
| **AC** | Actual Cost | What the work performed actually cost |
| **BAC** | Budget at Completion | The total approved project budget |

## Formulas used

**Variances** (positive is good, negative is bad):

- Schedule Variance: `SV = EV − PV`
- Cost Variance: `CV = EV − AC`

**Performance indices** (above 1.0 is good, below 1.0 is bad):

- Schedule Performance Index: `SPI = EV / PV`
- Cost Performance Index: `CPI = EV / AC`

**Progress:**

- Percent complete: `EV / BAC × 100`
- Percent spent: `AC / BAC × 100`

**Forecasts — Estimate at Completion (EAC).** Three standard variants, because the right one depends on *why* the project is off track:

| Variant | Formula | Assumption |
|---|---|---|
| Atypical | `EAC = AC + (BAC − EV)` | The variance so far was a one-off; the rest proceeds at the planned rate |
| Typical (CPI) | `EAC = BAC / CPI` | Current cost efficiency continues to the end |
| Combined (CPI × SPI) | `EAC = AC + (BAC − EV) / (CPI × SPI)` | Both cost and schedule efficiency affect the remaining work |

Derived from any EAC:

- Estimate to Complete: `ETC = EAC − AC` — what the remaining work will cost
- Variance at Completion: `VAC = BAC − EAC` — the projected overrun (negative) or saving (positive)

**To-Complete Performance Index (TCPI)** — the cost efficiency the team must achieve on *all remaining work* to hit a target:

- Against the budget: `TCPI = (BAC − EV) / (BAC − AC)`
- Against the forecast: `TCPI = (BAC − EV) / (EAC − AC)`

A TCPI a little above 1.0 is a stretch goal; well above 1.10 is usually unrealistic and signals the project needs re-planning rather than exhortation.

Edge cases are handled rather than crashing: if PV is 0 (project just started), SPI is undefined and reported as `n/a`; negative inputs and a zero BAC are rejected with a clear error.

## How to run

Requires Python 3. No dependencies.

```bash
# Worked example: a satellite ground-station upgrade at its mid-point review
python3 main.py

# Your own numbers
python3 main.py --pv 30000000 --ev 27000000 --ac 31500000 --bac 60000000

# Load any JSON status file (keys: pv, ev, ac, bac, optional project/currency)
python3 main.py --file examples/ground_station_project.json
```

## Example output

```
========================================================================
EARNED VALUE MANAGEMENT REPORT
========================================================================
Project : Satellite Ground Station Upgrade - Antenna & Baseband Modernisation
Status  : Month 6 of 12 (mid-point status review)
Notes   : Antenna drive replacement slipped three weeks awaiting a part; overtime and expedited shipping pushed actual costs above plan.
------------------------------------------------------------------------
INPUTS
  BAC  Budget at Completion : JPY 60,000,000
  PV   Planned Value        : JPY 30,000,000
  EV   Earned Value         : JPY 27,000,000
  AC   Actual Cost          : JPY 31,500,000
------------------------------------------------------------------------
VARIANCES & INDICES
  SV   Schedule Variance (EV - PV) : JPY -3,000,000
  CV   Cost Variance     (EV - AC) : JPY -4,500,000
  SPI  Schedule Perf. Index        : 0.900
  CPI  Cost Perf. Index            : 0.857
  Percent complete (EV / BAC)      : 45.0%
  Percent spent    (AC / BAC)      : 52.5%
------------------------------------------------------------------------
FORECASTS (Estimate at Completion)
  EAC  atypical  AC + (BAC - EV)          : JPY 64,500,000   (ETC JPY 33,000,000, VAC JPY -4,500,000)
  EAC  typical   BAC / CPI                : JPY 70,000,000   (ETC JPY 38,500,000, VAC JPY -10,000,000)
  EAC  CPI x SPI combined                 : JPY 74,277,778   (ETC JPY 42,777,778, VAC JPY -14,277,778)
------------------------------------------------------------------------
TO-COMPLETE PERFORMANCE INDEX (efficiency needed from now on)
  TCPI against BAC : 1.158
  TCPI against EAC : 0.857
------------------------------------------------------------------------
HEALTH INTERPRETATION
  * Schedule: BEHIND schedule (SPI 0.90 < 1) — less work accomplished than planned.
  * Cost: OVER budget (CPI 0.86 < 1) — work is costing more than planned.
  * Forecast: if current cost efficiency continues, the project will finish at EAC 70,000,000 versus a budget of 60,000,000 (overrun of 10,000,000).
  * Recovery: finishing on the original budget now needs a TCPI of 1.16 — a major efficiency jump; in practice this usually means re-planning or added budget.
========================================================================
```

Read the story the numbers tell: halfway through the schedule, the project has spent 52.5% of its budget to earn only 45% of its value. That gap — not the calendar — is the real status, and EVM quantifies exactly how hard recovery would be.

## Use it as a library

```python
from evm import compute_evm, health_summary

r = compute_evm(pv=100, ev=80, ac=90, bac=200)
print(r["cpi"], r["eac_typical"])   # 0.888... 225.0
print(health_summary(r))
```

## Tests

```bash
python3 -m unittest discover -s tests -v
```

11 tests: hand-verified CPI/SPI/EAC/TCPI values on a round-number case, plus edge cases (PV = 0, AC = 0, on-plan project, invalid inputs).

## Project structure

```
earned-value-calculator/
├── evm.py                              # calculation engine + interpretation
├── main.py                             # CLI report
├── examples/
│   └── ground_station_project.json     # worked-example status data
└── tests/
    └── test_evm.py                     # unit tests
```

## About the author

Built by **Mohammad Monirul Islam** — Senior Satellite Network Engineer at SES Satellites, Tokyo; previously Principal Technician, NOC at Intelsat. EVM is one of the tools he applies to technical project delivery in satellite ground-systems work: upgrades and migrations run to fixed budgets and immovable launch/maintenance windows, so knowing the *real* position early is what keeps them recoverable.
