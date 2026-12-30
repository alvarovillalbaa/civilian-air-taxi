# Working in civilian-air-taxi

Last updated: 2026-11-05

Implement AE-02 only. Read README.md, docs/provenance/AE-02-civilian-air-taxi.md,
docs/references/model.md and the selected experiments/*-protocol.json.
The workbench is offline and Python-standard-library only. All aircraft and
material cards are hypothetical sensitivity inputs, never validated allowables.
Preserve freezes and outcomes. Changed computation requires a new study version.
Unknown transition, fatigue and fault behavior prevents global feasibility.
Do not install dependencies, build large environments or operate hardware.

The requested spec requires invariant tests and reproduction. Run
`PYTHONPATH=src python3.12 -m unittest discover -s tests/unit`,
`PYTHONPATH=src python3.12 scripts/verify.py`, and `git diff --check`.
Keep evidence in docs/ and reports/; never write other portfolio repositories.

For frozen commands, follow the [replay guide](docs/runbooks/frozen-replay.md).
Preserve the [source-layout-v2 freeze](successors/source-layout-v2/freeze.json) and prior evidence.
