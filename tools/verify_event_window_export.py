"""Verify the continuous event study from both pinned artifact owners."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_string_timing_export import OWNER, ROOT, WRAPPER, bind_study, digest, need

STUDY = OWNER / "successors/cell-trace-event-window-v1"
RECEIPT = OWNER / "docs/results/2026/12-03/cell-trace-event-reserve-verification.json"


def verify(freeze_pin, study_pin, runtimes):
    files = {}
    bind_study(files, STUDY, freeze_pin, study_pin)
    pin = json.loads((STUDY / "freeze.json").read_bytes())["checkpoint_receipt_sha256"]
    need(digest(RECEIPT) == pin, "pinned checkpoint evidence")
    receipt = json.loads(RECEIPT.read_bytes())
    files.update({ROOT / p: h for p, h in receipt["files_sha256"].items()})
    for path in (Path(__file__).resolve(), Path(__file__).with_name("verify_string_timing_export.py").resolve()):
        files[path] = digest(path)
    files[RECEIPT] = pin
    owners = {"civilian-air-taxi", "storage-density"}
    for source, expected in files.items():
        path = source.relative_to(ROOT)
        need(path.parts[0] in owners and ".git" not in path.parts and source.resolve() == source
             and digest(source) == expected, "verified confined inputs")
    size = sum(path.stat().st_size for path in files)
    need(size < 72*1024**2, "bounded hardlinked input stage")
    with TemporaryDirectory(prefix="ae02-event-window-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for source, expected in files.items():
            path = stage / source.relative_to(ROOT)
            path.parent.mkdir(parents=True, exist_ok=True)
            os.link(source, path)
            need(digest(path) == expected, "byte-identical hardlink")
        need({p.name for p in stage.iterdir()} == owners and not any(stage.rglob(".git")), "Gitless producer and consumer")

        def verify_action(action):
            entry = str((STUDY / "run_event_window.py").relative_to(ROOT))
            command = [runtimes[action], "-I", "-S", "-B", "-c", WRAPPER, str(ROOT), entry, action,
                       "--producer-root", "storage-density", "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
            got = subprocess.run(command, cwd=stage, text=True, capture_output=True, timeout=600)
            need(got.returncode == 0, got.stderr)
            command[-3 if action == "replay" else -1] = "0"*64
            bad = subprocess.run(command, cwd=stage, text=True, capture_output=True, timeout=30)
            need(bad.returncode != 0 and "pinned continuous event" in bad.stderr, "incorrect pin refused")
            return got.stdout.strip()

        with ThreadPoolExecutor(max_workers=2) as pool:
            replay, independent = pool.map(verify_action, ("replay", "audit"))
    audit = json.loads(independent)
    need(replay == study_pin and audit["status"] == "PASS" and audit["study_sha256"] == study_pin,
         "byte-identical replay and independent exact audit")
    need(not stage.exists() and all(digest(src) == h for src, h in files.items()), "stage removed and inputs retained")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin,
            "byte_identical_replay": True, "independent_audit": audit, "gitless": True,
            "wrong_pin_controls": {"replay": "freeze", "audit": "study"}, "denial_probes_per_process": 5,
            "staged_owners": sorted(owners), "source_files": len(files), "logical_source_bytes": size,
            "payload_bytes_copied": 0, "temporary_export_removed": True,
            "files_sha256": {str(src.relative_to(ROOT)): h for src, h in files.items()},
            "runtimes": {k: subprocess.check_output([p, "--version"], text=True).strip() for k, p in runtimes.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", default=sys.executable)
    args = cli.parse_args()
    report = verify(args.freeze_sha256, args.study_sha256, {"replay": args.replay_python, "audit": args.audit_python})
    print(json.dumps(report, sort_keys=True, indent=2))
