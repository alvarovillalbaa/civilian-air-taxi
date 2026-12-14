"""Replay and audit the disconnection study in a confined Gitless source list."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

OWNER = Path(__file__).resolve().parents[1]
ROOT = OWNER.parent
METHOD = OWNER / "successors/cell-trace-string-timing-v1"
REFINEMENT = OWNER / "successors/cell-trace-string-timing-v1.1"
RECEIPT = OWNER / "docs/results/2026/11-28/cell-trace-common-series-verification.json"
MANIFEST = OWNER / "successors/cell-trace-common-series-v1/results/export-manifest.json"

WRAPPER = r'''
import os, pathlib, runpy, socket, sys
old, entry, *args = sys.argv[1:]
root = pathlib.Path(old)
script = pathlib.Path(entry).resolve()
sys.path.insert(0, str(script.parent))

def prior_path(name):
    return isinstance(name, (str, bytes, os.PathLike)) and pathlib.Path(os.fsdecode(name)).resolve().is_relative_to(root)

def guard(event, args):
    if event.startswith('socket.') or event in ('os.system', 'subprocess.Popen', 'os.posix_spawn', 'os.fork'):
        raise PermissionError(event)
    if event in ('os.mkdir', 'os.remove', 'os.rmdir', 'os.rename', 'os.link', 'os.symlink', 'os.chmod', 'os.truncate', 'os.utime'):
        raise PermissionError(event)
    if event == 'open':
        path, _, flags = args
        if prior_path(path) or flags & (os.O_RDWR | os.O_WRONLY | os.O_CREAT | os.O_TRUNC):
            raise PermissionError(event)
    if event in ('os.listdir', 'os.scandir') and prior_path(args[0]):
        raise PermissionError(event)

sys.addaudithook(guard)
for probe in (lambda: socket.socket(), lambda: socket.getaddrinfo('example.invalid', 443),
              lambda: (root / 'README.md').read_bytes(), lambda: pathlib.Path('probe').write_bytes(b'x'),
              lambda: pathlib.Path('probe-dir').mkdir()):
    try:
        probe()
    except PermissionError:
        continue
    raise RuntimeError('isolation probe permitted')
sys.argv = [str(script), *args]
runpy.run_path(str(script), run_name='__main__')
'''


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def need(condition, detail):
    if not condition:
        raise ValueError(detail)


def bind_study(files, directory, freeze, study):
    method = directory / "freeze.json"
    need(digest(method) == freeze, "exact method hash")
    files[method] = freeze
    files[directory / "results/study.json"] = study
    marker = directory / "results/first-attempt.json"
    files[marker] = digest(marker)
    files.update({directory / name: value for name, value in json.loads(method.read_text())["files_sha256"].items()})


def bindings(freeze, study, refinement):
    receipt_pin = "e734a39cedd66b6ffc37378926f860d2fb3b653e5ace620166ea425c6e5baddc"
    need(digest(RECEIPT) == receipt_pin and digest(MANIFEST) == "5c758e404d206c2db59825a085f3660a7a52fc6350af4545297de685a364251d",
         "pinned parent evidence")
    files = {ROOT / name: value for name, value in json.loads(MANIFEST.read_text())["files"].items()}
    files.update({OWNER / name: value for name, value in json.loads(RECEIPT.read_text())["files_sha256"].items()})
    files[RECEIPT] = receipt_pin
    bind_study(files, METHOD, freeze, study)
    if refinement:
        bind_study(files, REFINEMENT, *refinement)
    return files


def verify(python, freeze, study, refinement=None):
    files = bindings(freeze, study, refinement)
    active, pins = (REFINEMENT, refinement) if refinement else (METHOD, (freeze, study))
    freeze, study = pins
    size = sum(path.stat().st_size for path in files)
    need(size < 72 * 1024**2, "bounded explicit source input list")
    with TemporaryDirectory(prefix="ae02-timing-proof-", dir="/private/tmp") as name:
        staged = Path(name)
        for path, expected in files.items():
            need(path.resolve() == path and path.is_relative_to(ROOT) and digest(path) == expected, str(path))
            linked = staged / path.relative_to(ROOT)
            linked.parent.mkdir(parents=True, exist_ok=True)
            os.link(path, linked)
            need(digest(linked) == expected, str(linked))
        need(not list(staged.rglob('.git')), "isolated source list has no Git metadata")
        controls = []
        for action, interpreter in python.items():
            args = [action] if refinement or action == "replay" else []
            script = "run_refinement.py" if refinement else "run_timing.py" if action == "replay" else "audit_timing.py"
            cmd = [interpreter, "-I", "-S", "-B", "-c", WRAPPER, str(ROOT), str((active / script).relative_to(ROOT)), *args,
                   "--producer-root", "storage-density", "--freeze-sha256", freeze, "--study-sha256", study]
            result = subprocess.run(cmd, cwd=staged, text=True, capture_output=True, timeout=600)
            need(result.returncode == 0, result.stderr)
            if action == "replay":
                need(result.stdout.strip() == study, "byte-identical study replay")
            else:
                audit = json.loads(result.stdout)
                need(audit["status"] == "PASS" and audit["study_sha256"] == study, "independent pinned audit")
            cmd[-3 if action == "replay" else -1] = "0" * 64
            result = subprocess.run(cmd, cwd=staged, text=True, capture_output=True, timeout=20)
            need(result.returncode != 0 and "pinned" in result.stderr, "wrong pin refused")
            controls.append("wrong freeze" if action == "replay" else "wrong study")
    need(not staged.exists() and all(digest(path) == expected for path, expected in files.items()), "clean temporary tree and retained owner bytes")
    return {"status": "PASS", "audit": audit, "replay_sha256": study,
            "runtimes": {name: subprocess.check_output([path, "--version"], text=True).strip() for name, path in python.items()},
            "logical_bytes": size, "copied_payload_bytes": 0, "temporary_tree_removed": True,
            "isolation": ["Git metadata absent", "no network, DNS, writes, process creation or owner-tree reads"],
            "denial_probes_per_execution": 5, "incorrect_pins": controls,
            "files": {str(path.relative_to(ROOT)): expected for path, expected in files.items()}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay-python", required=True)
    parser.add_argument("--audit-python", default=sys.executable)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    parser.add_argument("--refine-freeze-sha256")
    parser.add_argument("--refine-study-sha256")
    args = parser.parse_args()
    if bool(args.refine_freeze_sha256) != bool(args.refine_study_sha256):
        parser.error("provide both refinement pins")
    refinement = (args.refine_freeze_sha256, args.refine_study_sha256) if args.refine_freeze_sha256 else None
    report = verify({"replay": args.replay_python, "audit": args.audit_python}, args.freeze_sha256, args.study_sha256, refinement)
    print(json.dumps(report, sort_keys=True, indent=2))
