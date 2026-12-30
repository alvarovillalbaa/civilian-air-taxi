# AE-02 replay verification · 30 December 2026

The [v2 study](../../../../successors/source-layout-v2/README.md) recovered all 396 entries in [the published revision](https://github.com/alvarovillalbaa/civilian-air-taxi/tree/41f747dea98f804574820f0847a713ea22c1ac9c). An independent comparison checked the path set and every Git blob against the export. The [observations](../../../../successors/source-layout-v2/results/study.json) report zero mismatches. All five [negative controls](../../../../successors/source-layout-v2/test_controls.py) and 18 project unit tests passed.

The original project verifier passed on the staged publication under Python 3.12.

Use the [replay guide](../../../runbooks/frozen-replay.md) to reproduce the export. These checks cover the published software and synthetic evidence. The [study limitations](../../../../GAPS.md) still apply.
