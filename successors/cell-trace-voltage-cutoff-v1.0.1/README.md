# Serialize exact voltage cutoff ceilings

The first capture stopped at the JSON encoder. The inherited
encoder handles the earlier integral fraction brackets, and the
new ceiling field needs exact fractions. This successor expresses
each rational as a canonical string and keeps the numeric
calculation, source bindings, comparisons and audit unchanged.
[Original protocol](../cell-trace-voltage-cutoff-v1/README.md) ·
[Initial capture failure](../cell-trace-voltage-cutoff-v1/results/capture-failure.json)

Seal with `python3.12 -B run_cutoff_serialized.py seal`, then
`capture --freeze-sha256 PIN` once. Replay with `replay
--freeze-sha256 PIN --study-sha256 HASH`. Run
`audit_cutoff_serialized.py` with both pins. The producer defaults
to the sibling storage-density repository.
