# Buffer retention over the complete modeled mission

The first 300 seconds set the maximum retained-stock requirement
in **all 193 precharge-dependent cases**. Extending the possible
time of permanent string disconnection to mission completion
leaves the cohort-wide requirement between **89.14714% and
89.14721%**, rounded outward. Retaining **90%** of the buffer
stock available immediately before disconnection supports all
193 cases for the complete event window. At 75%, 80% and 85%,
the respective certified counts are **3, 155 and 192**.
[Exact case bounds](../../../../successors/cell-trace-event-mission-v1/results/study.json)

Late reserve needs can reappear. The table shows the largest required
retention fraction over all cases in each window and the zero-stock
decisions from the quantitative stock enclosures.

| Possible time of disconnection | Largest required retention | Zero retention passes | Zero retention excluded | Unresolved |
|---|---:|---:|---:|---:|
| 300–600 s | 0% | 193 | 0 | 0 |
| 600–900 s | 8.975–9.043% | 174 | 19 | 0 |
| 900 s to mission completion | 14.246–14.253% | 98 | 90 | 5 |

An exact power comparison resolves all five open zero-retention
cases in the final window. Their reduced source power falls short
by 36.8–119.1 W at the limiting points of their respective holds,
rounded outward.
Thus **98 cases pass and 95 fail** when any disconnection after
900 s can remove all stock. The power proof verifies the minimum
source margin on 1,809 clipped holds. The fractional retention
enclosures remain the ones in the table.
[Zero-retention proof](../../../../successors/cell-trace-zero-retention-v1/README.md) ·
[Verification](cell-trace-zero-retention-verification.json)

The largest late lower witness occurs at **1,030 s** in the
5 °C all-cell electrical comparison identified by case 106
with 300 s of prior discharge. Even this late requirement is lower
than the first 300 s requirement for that case. The late
600–900 s brackets exceed the registered width target in 19
cases. They still suffice for the strict early-versus-late
comparison and the zero-retention decisions in that window.

The proof reuses the audited first 300 s and covers the remaining
continuous time on all 1,206 trace and hold-order paths. The
independent audit verified 240,387 late intervals, 579 lower
witnesses and all 1,206 completion endpoints, where the required
suffix stock is zero. It reproduced the evidence in a Gitless
stage with network denial. The native AE-02 tests, pilot and main
replay, accounting, analysis and FND-01 checks passed.
[Method](../../../../successors/cell-trace-event-mission-v1/README.md) ·
[Verification](cell-trace-event-mission-verification.json)

The cases keep their original installed pack, modeled demand,
10% opening buffer stock and trace assumptions. The result
covers one modeled permanent string disconnection and a one-time
stock reduction. It leaves physical isolation and transient,
installed thermal and flight behavior open.
