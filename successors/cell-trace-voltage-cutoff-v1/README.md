# Effect of voltage cutoff on the LG M50 ledger screen

Reuse the six Stanford LG M50 specimens, 36 fixed-rate traces
and 253 continuous structural mass windows in the predecessor.
Compare 3.0, 3.1 and 3.2 V under the existing ±25 mV diagnostics
at 5 and 25 °C. Keep the original ledger order, the every-order
comparison, and prior discharge from zero through 300 seconds.
The joint screen retains the 5 K measured surface-rise allowance.
[Experimental archive](https://data.mendeley.com/datasets/kxsbr4x3j2/2)

For a trace with a long enough record, its duration-only cutoff
ceiling is the smallest shifted voltage through the required
end time. The ceiling is included only if that voltage is first
touched exactly at the end time. A common rate across all six
cells uses the smallest ceiling of the six, with equality allowed
only if each cell attaining that smallest ceiling allows equality.
Choose the greatest duration ceiling among the allowed rates or
specimens. These ceilings quantify time support independent of
any requested positive load fraction.

Cutoff changes the eligible options. For an eligible trace the
available power over every hold is the same at every cutoff.
Recompute the greatest supported common fraction on the same
continuous mass interval for each surviving family. Reconcile the
3.0 V result exactly with the prior audit. The independent audit
enumerates hold orders, reconstructs voltage contacts and checks
the continuous mass constraints directly.

The retained thermal criterion uses measured surface rise
relative to the original opening. The ledger and structural
windows remain hypothetical. Fixed-rate measurement, ideal
surplus diversion and a mass fraction assumption define this
screen. Variable-current chemistry, installed cooling, actual
control and flight qualification remain open.

Seal with `python3.12 -B run_voltage_cutoff.py seal` and capture
once with `capture --freeze-sha256 PIN`. Use `replay
--freeze-sha256 PIN --study-sha256 HASH` and
`audit_voltage_cutoff.py` with both pins. The producer defaults
to the sibling storage-density repository.
