# Replay frozen studies

## Current checkout

From the repository root, use Python 3.11 or later with the standard library. The [v2 study](../../successors/source-layout-v2/README.md) checks the full published inventory. The stage command verifies it again while writing a new directory. No Git history, credentials or network access are needed for this step.

~~~sh
python3 -B successors/source-layout-v2/study.py replay
python3 -B successors/source-layout-v2/test_controls.py
work=$(mktemp -d)
python3 -B successors/source-layout-v2/study.py stage "$work/civilian-air-taxi" && cd "$work/civilian-air-taxi"
~~~

Use the [original commands](https://github.com/alvarovillalbaa/civilian-air-taxi/blob/41f747dea98f804574820f0847a713ea22c1ac9c/README.md) inside the export. Stop on any error. Keep outputs separate from archived results. A frozen command that reads Git history needs a separate clone at [the original revision](https://github.com/alvarovillalbaa/civilian-air-taxi/tree/41f747dea98f804574820f0847a713ea22c1ac9c) with tree `bcb515fae2140a018e826f40070abbccf5dbf4b6`. Supply any authorized sibling repositories or original owner records at their specified revisions. A public projection cannot replace an original.

## Bound inputs

The [complete mapping](../../successors/source-layout-v2/bindings.json) also covers earlier publication moves and exact snapshots of edited files. Each row below opens the original and the corresponding input in this revision. Update the [live source register](../../SOURCES.md) separately.

| Published name | Current input |
| --- | --- |
| [AGENTS.md](https://github.com/alvarovillalbaa/civilian-air-taxi/blob/41f747dea98f804574820f0847a713ea22c1ac9c/AGENTS.md) | [successors/source-layout-v2/originals/AGENTS.md.snapshot](../../successors/source-layout-v2/originals/AGENTS.md.snapshot) |
| [docs/references/requirements.md](https://github.com/alvarovillalbaa/civilian-air-taxi/blob/41f747dea98f804574820f0847a713ea22c1ac9c/docs/references/requirements.md) | [successors/source-layout-v2/originals/docs/references/requirements.md.snapshot](../../successors/source-layout-v2/originals/docs/references/requirements.md.snapshot) |
| [docs/sources/01-research-method.md](https://github.com/alvarovillalbaa/civilian-air-taxi/blob/41f747dea98f804574820f0847a713ea22c1ac9c/docs/sources/01-research-method.md) | [docs/provenance/01-research-method.md](../../docs/provenance/01-research-method.md) |
| [docs/sources/02-interface-contracts.md](https://github.com/alvarovillalbaa/civilian-air-taxi/blob/41f747dea98f804574820f0847a713ea22c1ac9c/docs/sources/02-interface-contracts.md) | [docs/provenance/02-interface-contracts.md](../../docs/provenance/02-interface-contracts.md) |
| [docs/sources/AE-02-civilian-air-taxi.md](https://github.com/alvarovillalbaa/civilian-air-taxi/blob/41f747dea98f804574820f0847a713ea22c1ac9c/docs/sources/AE-02-civilian-air-taxi.md) | [docs/provenance/AE-02-civilian-air-taxi.md](../../docs/provenance/AE-02-civilian-air-taxi.md) |
| [docs/sources/registry.json](https://github.com/alvarovillalbaa/civilian-air-taxi/blob/41f747dea98f804574820f0847a713ea22c1ac9c/docs/sources/registry.json) | [docs/provenance/registry.json](../../docs/provenance/registry.json) |
| [reports/thesis.md](https://github.com/alvarovillalbaa/civilian-air-taxi/blob/41f747dea98f804574820f0847a713ea22c1ac9c/reports/thesis.md) | [successors/source-layout-v2/originals/reports/thesis.md.snapshot](../../successors/source-layout-v2/originals/reports/thesis.md.snapshot) |
