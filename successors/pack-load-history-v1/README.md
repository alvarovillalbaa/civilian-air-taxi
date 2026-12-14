# Fixed-witness battery load histories

Read [protocol](protocol.json), [new authored card](inputs.json),
[electrical/thermal and order derivation](reference.md) and
[findings](../../docs/results/2026/11-19/pack-load-findings.md).
All1884parent compatible-interval witnesses keep their original battery mass.
The new circuit/temperature matrix tests three authored resistance alternatives.
No physical calibration,flight chronology or served-power trajectory is created.

From this directory,after the local freeze:

```sh
python3.11 -B study.py capture --freeze-sha256 FREEZE
python3.11 -B audit.py capture --freeze-sha256 FREEZE --study-sha256 STUDY
python3.11 -B study.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
python3.11 -B audit.py replay --freeze-sha256 FREEZE --study-sha256 STUDY --audit-sha256 AUDIT
python3.11 -B -m unittest discover -s tests
```

Use actual pins from the [verification receipt](../../docs/results/2026/11-19/pack-load-verification.json).
Profiles are newly materialized fixed-load contracts,not copies of source trees
or independent observations. The sdk uses only existing Python stdlib runtimes.
