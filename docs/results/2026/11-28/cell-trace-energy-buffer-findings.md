# LG M50 energy can arrive after the modeled demand

At 25 °C, a 3.0 V cutoff, and zero prior discharge, the highest
electrical best-cell fraction is **83.88–83.89%** with direct delivery
and **91.54–91.56%** with an initially empty ideal buffer. The maxima
come from two different archived designs. For the window that reaches
91.54–91.56% with a buffer, direct delivery reaches **82.20–82.21%**
and full-ledger energy alone gives a ceiling of **94.33–94.34%**.
[Measured LG M50 source](https://data.mendeley.com/datasets/kxsbr4x3j2/2)

In **45 of 253** best-cell electrical windows at 25 °C and zero prior
discharge, total work covers full demand but an earlier ledger prefix
excludes it, even with the ideal buffer. For example, the lift-plus-cruise
window with parent index 26 has enough total work for 100%, while its
continuous buffer bracket is 64.34–64.35%. In one allowed order at
270 s, the source has produced 26.89 kWh of the 41.79 kWh demanded
through that instant in the transition proxy. Each comparison keeps the
previous study's selected battery mass, rate, and specimen or six-specimen
cohort. All two or four orders admitted by the launch and reserve
constraints must pass.

| Chamber and arm | At 0 s | At 300 s | Eligible at 0 s / 300 s |
|---|---:|---:|---:|
| 25 °C, electrical, best cell | 91.54–91.56% | 34.29–34.30% | 253 / 21 |
| 25 °C, electrical, all six | 46.36–46.37% | 45.33–45.34% | 253 / 253 |
| 25 °C, 5 K, best cell | 49.02–49.03% | 34.09–34.10% | 253 / 21 |
| 5 °C, electrical, best cell | 48.12–48.13% | 47.25–47.26% | 253 / 253 |
| 5 °C, electrical, all six | 44.16–44.17% | 43.24–43.25% | 253 / 232 |
| 5 °C, 5 K, best cell | 44.78–44.79% | 43.85–43.87% | 253 / 246 |

The table reports the largest continuous ideal-buffer fraction across
eligible windows for each arm. The two all-six 5 K arms had no parent
witnesses at either temperature. At exactly 300 s, the inherited
voltage/recording gate disqualifies 232 of the fixed best-cell
electrical designs at 25 °C. The separate 5 K comparison at that
temperature loses 232 designs to the surface-rise gate. The 300 s
results are conditioned on the fixed zero-offset designs. They
leave rate selection after prior discharge open.

Across both offsets the ideal buffer gives a strict increase over
instantaneous power in all 2,544 eligible comparisons. Every
continuous bracket is at most two basis points wide. The independent
audit checked 18,776 specimen–order pairs and 2,394,118 prefix intervals.
The energy
integral uses the product of interpolated measured voltage and
current, including the inherited voltage offsets. The buffer starts
with zero stock at mission start and has ideal capacity and power.
The study addresses the modeled load schedule. Actual pack and buffer
mass, converter limits and losses, and variable-current cell behavior
still require evidence. [Method](../../../../successors/cell-trace-energy-buffer-v1/README.md) ·
[Exact results](../../../../successors/cell-trace-energy-buffer-v1/results/study.json) ·
[Verification](cell-trace-energy-buffer-verification.json)
