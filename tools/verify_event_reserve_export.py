"""Replay and audit event reserve in a bounded Gitless two-owner stage."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_string_timing_export import OWNER, ROOT, WRAPPER, bind_study, digest, need

STUDY = OWNER / "successors/cell-trace-event-reserve-v1"
RECEIPT = OWNER / "docs/results/2026/12-02/cell-trace-buffer-precharge-verification.json"
OWNERS = {"civilian-air-taxi", "storage-density"}


def verify(freeze_pin, study_pin, runtimes):
    freeze = STUDY / "freeze.json"
    need(digest(freeze) == freeze_pin, "pinned event reserve freeze")
    parent_pin = json.loads(freeze.read_bytes())["precharge_receipt_sha256"]
    need(digest(RECEIPT) == parent_pin, "pinned precharge verification")
    files = {ROOT / path: value for path, value in json.loads(RECEIPT.read_bytes())["files_sha256"].items()}
    files[RECEIPT] = parent_pin
    bind_study(files, STUDY, freeze_pin, study_pin)
    for path in (Path(__file__).resolve(), Path(__file__).with_name("verify_string_timing_export.py").resolve()):
        files[path] = digest(path)
    for path, expected in files.items():
        rel = path.relative_to(ROOT)
        need(path.resolve() == path and rel.parts[0] in OWNERS and ".git" not in rel.parts
             and digest(path) == expected, "confined pinned source")
    size = sum(path.stat().st_size for path in files)
    need(size < 72*1024**2, "bounded hardlinked input stage")

    with TemporaryDirectory(prefix="ae02-event-reserve-", dir="/private/tmp") as name:
        stage = Path(name)
        for source, expected in files.items():
            target = stage / source.relative_to(ROOT)
            target.parent.mkdir(parents=True, exist_ok=True)
            os.link(source, target)
            need(digest(target) == expected, "staged source matches the receipt")
        need({p.name for p in stage.iterdir()} == OWNERS and not any(stage.rglob(".git")), "two Gitless source owners")

        def check(action, runtime):
            entry = str((STUDY / "run_event_reserve.py").relative_to(ROOT))
            cmd = [runtime, "-I", "-S", "-B", "-c", WRAPPER, str(ROOT), entry, action,
                   "--producer-root", "storage-density", "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
            got = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=600)
            need(got.returncode == 0, got.stderr)
            if action == "audit":
                result = json.loads(got.stdout)
                need(result["status"] == "PASS" and result["study_sha256"] == study_pin, "verified independent audit")
                cmd[-1] = "0"*64
            else:
                need(got.stdout.strip() == study_pin, "byte-identical study replay")
                result = None
                cmd[-3] = "0"*64
            invalid = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=30)
            need(invalid.returncode != 0 and "pinned" in invalid.stderr, "incorrect pin rejected")
            print(f"Gitless event reserve {action} passed", file=sys.stderr, flush=True)
            return result

        with ThreadPoolExecutor(max_workers=2) as pool:
            replay = pool.submit(check, "replay", runtimes["replay"])
            audit = pool.submit(check, "audit", runtimes["audit"])
            replay.result()
            proof = audit.result()
    need(not stage.exists() and all(digest(src) == h for src, h in files.items()), "stage removed and inputs preserved")
    return {
        "status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin, "byte_identical_replay": True,
        "independent_audit": proof, "wrong_pin_controls": ["wrong freeze pin", "wrong study pin"],
        "source_files": len(files), "logical_bytes": size, "payload_bytes_copied": 0, "gitless": True,
        "temporary_export_removed": True, "staged_owners": sorted(OWNERS), "denial_probes_per_process": 5,
        "files_sha256": {str(path.relative_to(ROOT)): value for path, value in files.items()},
        "runtimes": {k: subprocess.check_output([p, "--version"], text=True).strip() for k, p in runtimes.items()},
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", default=sys.executable)
    args = cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256, args.study_sha256,
                            {"replay": args.replay_python, "audit": args.audit_python}), sort_keys=True, indent=2))
