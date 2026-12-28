"""Verify the frozen buffer precharge comparison in a two-owner Gitless tree."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_string_timing_export import OWNER, ROOT, WRAPPER, bind_study, digest, need

STUDY = OWNER / "successors/cell-trace-buffer-precharge-v1"
RECEIPT = OWNER / "docs/results/2026/11-28/cell-trace-string-timing-verification.json"
MANIFEST = "successors/cell-trace-string-timing-v1.1/results/export-manifest.json"
OWNERS = {"civilian-air-taxi", "storage-density"}


def verify(freeze_pin, study_pin, runtimes):
    freeze = STUDY / "freeze.json"
    need(digest(freeze) == freeze_pin, "pinned opening buffer freeze")
    method = json.loads(freeze.read_bytes())
    pin = method["timing_receipt_sha256"]
    need(digest(RECEIPT) == pin, "pinned string timing receipt")
    prior = json.loads(RECEIPT.read_bytes())["files_sha256"]
    ancestor = OWNER / MANIFEST
    need(digest(ancestor) == prior[MANIFEST], "pinned timing refinement source list")
    files = {ROOT / p: h for p, h in json.loads(ancestor.read_bytes())["files"].items()}
    for path, digest_value in prior.items():
        src = OWNER / path
        need(src not in files or files[src] == digest_value, "matching timing ancestor digests")
        files[src] = digest_value
    files[RECEIPT] = pin
    bind_study(files, STUDY, freeze_pin, study_pin)
    for path in (Path(__file__).resolve(), Path(__file__).resolve().with_name("verify_string_timing_export.py")):
        files[path] = digest(path)
    for src, expected in files.items():
        relative = src.relative_to(ROOT)
        need(src.resolve() == src and relative.parts[0] in OWNERS and ".git" not in relative.parts
             and digest(src) == expected, "confined verified source")
    size = sum(path.stat().st_size for path in files)
    need(size <= 72*1024**2, "bounded hardlinked input stage")

    with TemporaryDirectory(prefix="ae02-buffer-precharge-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for src, expected in files.items():
            path = stage / src.relative_to(ROOT)
            path.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, path)
            need(digest(path) == expected, "identical source bytes")
        need({p.name for p in stage.iterdir()} == OWNERS and not any(stage.rglob(".git")), "both Gitless source owners")

        def verify_action(action, runtime):
            entry = str((STUDY / "run_buffer_precharge.py").relative_to(ROOT))
            cmd = [runtime, "-I", "-S", "-B", "-c", WRAPPER, str(ROOT), entry, action,
                   "--producer-root", "storage-density", "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
            got = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=600)
            need(got.returncode == 0, got.stderr)
            if action == "audit":
                proof = json.loads(got.stdout)
                need(proof["status"] == "PASS" and proof["study_sha256"] == study_pin, "same independent audit")
                cmd[-1] = "0"*64
                refusal = "wrong study pin rejected"
            else:
                need(got.stdout.strip() == study_pin, "byte-identical precharge timing replay")
                proof = None
                cmd[-3] = "0"*64
                refusal = "wrong freeze pin rejected"
            bad = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=30)
            need(bad.returncode != 0 and "pinned" in bad.stderr, "incorrect freeze or outcome pin unexpectedly admitted")
            return action, refusal, proof

        audit, controls = None, {}
        with ThreadPoolExecutor(max_workers=2) as pool:
            tasks = [pool.submit(verify_action, action, runtime) for action, runtime in runtimes.items()]
            for task in as_completed(tasks):
                action, refusal, proof = task.result()
                controls[action] = refusal
                if proof:
                    audit = proof
                print(f"Gitless buffer precharge {action} passed", file=sys.stderr, flush=True)
    need(audit is not None and not stage.exists() and all(digest(src) == h for src, h in files.items()),
         "removed temporary stage and kept input bytes")
    return {
        "status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin, "byte_identical_replay": True,
        "independent_audit": audit, "wrong_pin_controls": controls, "source_files": len(files), "logical_bytes": size,
        "payload_bytes_copied": 0, "gitless": True, "temporary_export_removed": True, "staged_owners": sorted(OWNERS),
        "denial_probes_per_process": 5, "files_sha256": {str(src.relative_to(ROOT)): h for src, h in files.items()},
        "runtimes": {k: subprocess.check_output([p, "--version"], text=True).strip() for k, p in runtimes.items()},
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", default=sys.executable)
    args = cli.parse_args()
    result = verify(args.freeze_sha256, args.study_sha256, {"replay": args.replay_python, "audit": args.audit_python})
    print(json.dumps(result, sort_keys=True, indent=2))
