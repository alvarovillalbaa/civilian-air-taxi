# Earlier fixed-rate discharge erodes the modeled air-taxi power margin

Across every ledger order, the best electrical fraction falls from
**73.00–73.01%** at zero earlier discharge to **65.86–65.87%** when
the chosen rate and mass must cover any prior discharge up to 300 s.
The best fraction shared by all six cells falls from **40.39–40.40%**
to **39.34–39.35%**. With a 5 K cell-surface rise allowance, the best
single-specimen fraction falls from **42.92–42.93%** to **41.60–41.61%**.
[Study protocol](../../../../successors/cell-trace-predischarge-v1/README.md) ·
[Exact results](../../../../successors/cell-trace-predischarge-v1/results/study.json)

| Earlier discharge budget | Best electrical, listed | Best electrical, every order | All six electrical, every order | Best with 5 K, every order |
| ---: | ---: | ---: | ---: | ---: |
| 0 s | 84.64–84.65% | 73.00–73.01% | 40.39–40.40% | 42.92–42.93% |
| 60 s | 83.88–83.89% | 72.34–72.35% | 40.18–40.19% | 42.72–42.73% |
| 120 s | 83.12–83.13% | 71.67–71.68% | 39.97–39.98% | 42.51–42.52% |
| 300 s | 75.56–75.57% | 65.86–65.87% | 39.34–39.35% | 41.60–41.61% |

The all-six electrical comparison across every order still clears
40% at 60 s and excludes 40% at 120 s. At 300 s it loses the required
trace duration in 244 of the 982 window and cohort combinations
that had it at zero. The positive fraction falls in all 738 survivors.
For the best-specimen electrical comparison, all 1,518 combinations
retain a trace and have a strictly smaller fraction at 300 s. The
best electrical witness switches from the LG INR21700-M50 to the
Panasonic NCR-18650B, both at the measured 2C rate and 25 °C. The 300 s
extension requires at least 1,413.478 s even for the shortest ledger.
The longest favorable LG 2C trace at 25 °C reaches 1,367.535 s.
[Inherited measured-rate comparison](cell-trace-mission-2c-findings.md)

The joint 5 K screen has no eligible all-six trace set at any budget.
It loses seven of the 1,497 best-specimen cohort and window combinations
that have an eligible duration at zero. All four budgets exclude the
full load in every comparison. Lower bounds use an explicit installed
mass inside the structural interval. Upper bounds exclude higher
fractions across the continuous mass interval. The independent audit
enumerates the hold orders and reconstructs the expanded intervals
before checking those bounds.
[Verification](cell-trace-predischarge-verification.json) ·
[Independent audit](../../../../successors/cell-trace-predischarge-v1/results/audit.json)

Earlier discharge continues the recorded galvanostatic test and keeps
its opening sample as the reference for surface rise. The experiment
uses cell-surface measurements at controlled ambient temperatures.
Actual converter losses, variable-current operation, subsequent rest,
installed pack cooling and physical flight remain open.
[Catenaro and Onori experimental method](https://pangea.stanford.edu/ERE/pdf/OnoriPDF/Journals/57.pdf)
