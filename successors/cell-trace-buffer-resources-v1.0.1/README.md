# Finite-buffer resource study, corrected capture

The [original protocol](../cell-trace-buffer-resources-v1/README.md) defines
the question, exact inputs, numerical bounds and independent audit scope.
Its [first capture failure](../cell-trace-buffer-resources-v1/results/capture-failure.json)
records a missing result dictionary. This version initializes that dictionary
and each target's arm dictionary before storing values from the same numerical
kernel. A regression fixture checks a complete panel. The same cohort, targets
and audit acceptance rules apply to the corrected capture.

Run with CPython 3.12 and the pins in the owning verification receipt.

```sh
python3.12 -B run_corrected.py replay --freeze-sha256 <freeze> --study-sha256 <study>
python3.12 -B audit_corrected.py --freeze-sha256 <freeze> --study-sha256 <study>
```
