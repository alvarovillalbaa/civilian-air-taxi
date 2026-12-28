# Opening buffer energy helps after an early string loss

Starting the installed buffer at **10% of its usable capacity**
raises time-zero coverage from **2,134 to 2,327 of 2,495**
modeled cases. A full buffer gives the same timing brackets
for every case. The 193 extra cases need a median of **32.55 Wh**
of opening stock. The largest requirement is **105.92 Wh**.
The largest ratio of required opening stock to installed
capacity is **8.915%** after rounding.
[Fixed design and timing comparison](../11-28/cell-trace-string-timing-findings.md) ·
[Catenaro and Onori, measured cell discharges](https://pmc.ncbi.nlm.nih.gov/articles/PMC7941039/)

| Buffer stock at mission start | Loss at start | Loss after 60 s | Loss after 120 s | Loss after 300 s |
|---|---:|---:|---:|---:|
| Empty | 2,134 | 2,295 | 2,372 | 2,472 |
| 1% | 2,181 | 2,312 | 2,372 | 2,472 |
| 5% | 2,292 | 2,327 | 2,372 | 2,472 |
| 10% | 2,327 | 2,327 | 2,372 | 2,472 |
| 25%, 50% or 100% | 2,327 | 2,327 | 2,372 | 2,472 |

With one string lost at the start, the other **168 cases**
each have a later energy drawdown larger than the installed
buffer capacity. Ten of those cases also exceed the buffer's
output power. The 23 cases excluded with loss at 900 seconds
still need later disconnection with a full buffer.
[Exact case enclosures](../../../../successors/cell-trace-buffer-precharge-v1/results/study.json)

The study keeps each previous nominal 201-series design and
its reference cell traces, installed buffer mass and ratings.
The opening energy is supplied externally before the modeled
horizon. The 2,134 cases already covered with an empty buffer
carry forward by monotonicity. The independent audit checked
2,527 enclosures on the other 361 cases, including all 18
refined empty-buffer bounds. Every enclosure spans at most
one second. Gitless runs using the pinned AE-02 and EN-02
artifacts reproduced the aggregate bytes and rejected
incorrect method and result pins.
[Method](../../../../successors/cell-trace-buffer-precharge-v1/README.md) ·
[Verification](cell-trace-buffer-precharge-verification.json)

These are model bounds for source availability at unchanged
live-cell current. Current redistribution, installed thermal
response, switching transients and aircraft operation remain
unverified.

## Reproduce the verification

```sh
python3.12 -B tools/verify_buffer_precharge_export.py \
  --freeze-sha256 6ccc43e55704837b8c2a3d3bb440d8f248f0a36a00b12429002fe085c299cfa4 \
  --study-sha256 7d0bfbf0c3f44c9ee5489d3a391e74cd229350f297696568406964f26fafd3b0 \
  --replay-python python3.11 --audit-python python3.12
```
