# Replay frozen studies

Use the [current source register](../../SOURCES.md) for new work. A frozen verifier may also check old documentation paths, instructions or report hashes. The [pre-migration revision](https://github.com/alvarovillalbaa/civilian-air-taxi/tree/41f747dea98f804574820f0847a713ea22c1ac9c) preserves those names and bytes together. The original source references in JSON are relative to that revision.

## Current checkout

Keep the 7 files below byte-identical at their registered paths. For example, [this study record](../../experiments/main-freeze.json) pins [docs/sources/registry.json](../../docs/sources/registry.json). Only [SOURCES.md](../../SOURCES.md) tracks new sources. Treat the paths below as study inputs. A change to a bound file requires a separately versioned study.

- [AGENTS.md](../../AGENTS.md)
- [docs/references/requirements.md](../../docs/references/requirements.md)
- [docs/sources/01-research-method.md](../../docs/sources/01-research-method.md)
- [docs/sources/02-interface-contracts.md](../../docs/sources/02-interface-contracts.md)
- [docs/sources/AE-02-civilian-air-taxi.md](../../docs/sources/AE-02-civilian-air-taxi.md)
- [docs/sources/registry.json](../../docs/sources/registry.json)
- [reports/thesis.md](../../reports/thesis.md)

The archive is useful for comparisons with the original publication. It cannot supply any owner files that were omitted from publication.

## Export the historical layout

From a clone containing the revision below, run this in a shell with pipeline error checking. Use a fresh directory with room for the export. For a shallow clone, fetch the revision first or use the [matching source archive](https://github.com/alvarovillalbaa/civilian-air-taxi/archive/41f747dea98f804574820f0847a713ea22c1ac9c.tar.gz).

~~~sh
set -eo pipefail
revision=41f747dea98f804574820f0847a713ea22c1ac9c
test "$(git rev-parse "$revision^{tree}")" = "bcb515fae2140a018e826f40070abbccf5dbf4b6"
stage=$(mktemp -d)
git archive --format=tar --prefix=civilian-air-taxi/ "$revision" | tar -xf - -C "$stage"
cd "$stage/civilian-air-taxi"
~~~

Use the [commands at that revision](https://github.com/alvarovillalbaa/civilian-air-taxi/blob/41f747dea98f804574820f0847a713ea22c1ac9c/README.md) inside the export. For commands requiring Git history, use a separate clone at the same revision. Supply only authorized sibling inputs at the revisions specified by the study. A published derivative cannot replace a required original. Stop on any missing input or digest mismatch. Keep new output separate from the archived receipts.

## Input locations

Each row identifies the original path, the current file and its SHA-256. The full Git archive was checked against all 396 tracked entries in the revision. The check covers the published tree only.

| Original | Current | SHA-256 |
| --- | --- | --- |
| [docs/sources/01-research-method.md](https://github.com/alvarovillalbaa/civilian-air-taxi/blob/41f747dea98f804574820f0847a713ea22c1ac9c/docs/sources/01-research-method.md) | [docs/sources/01-research-method.md](../../docs/sources/01-research-method.md) | 4b81599ed7548e9200e8efd3319737c00a8a6ad8f9478b28cfb0787c1cd59d8e |
| [docs/sources/02-interface-contracts.md](https://github.com/alvarovillalbaa/civilian-air-taxi/blob/41f747dea98f804574820f0847a713ea22c1ac9c/docs/sources/02-interface-contracts.md) | [docs/sources/02-interface-contracts.md](../../docs/sources/02-interface-contracts.md) | 0f63455ea2dc622dcb3ea37f90b3dc419acb79120f09c9a920577dc908d68499 |
| [docs/sources/AE-02-civilian-air-taxi.md](https://github.com/alvarovillalbaa/civilian-air-taxi/blob/41f747dea98f804574820f0847a713ea22c1ac9c/docs/sources/AE-02-civilian-air-taxi.md) | [docs/sources/AE-02-civilian-air-taxi.md](../../docs/sources/AE-02-civilian-air-taxi.md) | 5448a409002d1e6596aefca24ff5219efcc600a14299d39af89a09c3ff8265bb |
| [docs/sources/registry.json](https://github.com/alvarovillalbaa/civilian-air-taxi/blob/41f747dea98f804574820f0847a713ea22c1ac9c/docs/sources/registry.json) | [docs/sources/registry.json](../../docs/sources/registry.json) | 140fa4abe452773784ea18ef194aa4783ea8b98b1db07c333a5d256b47ae0bf3 |
