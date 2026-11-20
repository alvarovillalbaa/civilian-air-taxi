# Civilian air-taxi concept workbench

<!-- project-family:start -->
> **Project family:** [Engineering Research](https://github.com/alvarovillalbaa#engineering-research) · **Area:** Aerospace
<!-- project-family:end -->

Last updated: 2026-11-05

AE-02 is an offline concept-comparison SDK for three hypothetical eVTOL
architectures and a separate lighter-than-air lower-bound screen. It produces
mass/energy inventories, local structural margins, violated/unknown constraints,
frontiers and sensitivity results. No candidate has global flight feasibility.

Python 3.11+; standard library only. From the repository root:

```sh
PYTHONPATH=src python3.12 -m civilian_air_taxi evaluate examples/mission.json architectures/catalog.json d000
PYTHONPATH=src python3.12 -m civilian_air_taxi lta --payload-kg 500 --distance-m 20000
PYTHONPATH=src python3.12 -m unittest discover -s tests/unit
PYTHONPATH=src python3.12 scripts/study.py replay pilot
PYTHONPATH=src python3.12 scripts/study.py replay main
PYTHONPATH=src python3.12 scripts/analyze.py main --check
PYTHONPATH=src python3.12 scripts/export.py --check
PYTHONPATH=src python3.12 scripts/verify.py
```

Read [model](docs/references/model.md), [requirement dossier](docs/references/requirements.md),
[source spec](docs/sources/AE-02-civilian-air-taxi.md), [thesis](reports/thesis.md),
[acceptance](docs/references/acceptance.md) and [release status](docs/release-status.json).
Inputs and code are digest-bound in immutable pilot/main freezes. Main uses
disjoint parameter worlds and weather; no empirical data or fitted surrogate.
Replay recalculates every candidate and outcome. All rejected candidates remain.

FND-01 validation is separate, using an existing compatible environment and a
pinned `research-contracts` checkout read-only:

```sh
PYTHONPATH=src python scripts/check_contracts.py --contracts-repo /path/to/research-contracts
```

The SDK itself requires no sibling repository or service. The FND-01 validator
has its own dependencies, which this work does not install. No dependency,
CI/CD, deployment, physical operation or operating-limit changes are included.
Code/fixtures are private research artifacts; no public redistribution license
is assigned. Third-party references retain their own rights.
