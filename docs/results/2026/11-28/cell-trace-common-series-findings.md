# Common series counts under a disconnected string

In the authored **600–850 V** band, each fixed series count
from **200 through 208** retains all **2,495 nominal witnesses**
at 50 Wh/kg and 2,000 W/kg. With one parallel string disconnected
from the beginning, **201 cells in series** gives the highest
coverage for a fixed count, at **2,134 of 2,495**. Each
comparison can choose its own installed parallel count and
buffer mass before either availability case is checked.
[Measured LG M50 traces](https://data.mendeley.com/datasets/kxsbr4x3j2/2)

| Buffer rating and availability | Best fixed series count | Cases certified with that count | Cases certified with any of the nine |
|---|---:|---:|---:|
| 20 Wh/kg, 1,000 W/kg, nominal | 201 | 2,182 | 2,372 |
| 20 Wh/kg, 1,000 W/kg, one disconnected | 200 | 624 | 629 |
| 50 Wh/kg, 2,000 W/kg, nominal | 200–208 | 2,495 | 2,495 |
| 50 Wh/kg, 2,000 W/kg, one disconnected | 201 | 2,134 | 2,472 |

The denominator is 2,544 duration-eligible comparisons. The
parent's 172 and 49 exclusions for the two ratings apply across
all series counts. Among the nine counts in the wider band,
three are sufficient and necessary to cover all **2,472** of
the higher-rating disconnected-string witnesses. The counts
202, 203 and 204 attain that coverage. Exhaustive subset
enumeration proves that any pair covers at most **2,431**,
including unresolved outcomes as possible. Its best pair is
200 and 201. The narrower 600–800 V band's registered 196/202
pair certifies 2,495 nominal and 2,213 disconnected-string
cases at the higher rating. Two disconnected-string
comparisons remain indeterminate for that pair.

One window still reaches **86.87% of modeled full demand**
at 25 °C with zero prior discharge and one string
disconnected. It has 200 cells in series, 109 parallel
strings installed, 108 live strings and **37.88 kg** allocated
to the higher-rated buffer. The disconnected string still
uses its original mass. The other live cells keep the same
current and voltage histories as in the nominal replay.

These statements cover the registered intermediate target
and authored voltage, mass and buffer sensitivities. The
higher target stays excluded by the previous continuous
relaxation. Hardware isolation, current and temperature
redistribution, contactor transients and mission operation
remain unverified. [Method](../../../../successors/cell-trace-common-series-v1/README.md) ·
[Exact results](../../../../successors/cell-trace-common-series-v1/results/study.json) ·
[Verification](cell-trace-common-series-verification.json)
