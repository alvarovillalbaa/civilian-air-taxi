"""Gitless replay with a second existing interpreter; deny sockets; remove temp files."""

import argparse
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
from study import ROOT, write


def check(python):
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    with tempfile.TemporaryDirectory(prefix="ae02-source-") as temp:
        t = Path(temp); archive = t / "source.tar"
        subprocess.run(["git", "archive", "--format=tar", "HEAD", "-o", str(archive)], cwd=ROOT, check=True)
        source = t / "source"; source.mkdir()
        with tarfile.open(archive) as tar: tar.extractall(source, filter="data")
        block = t / "block"; block.mkdir()
        (block / "sitecustomize.py").write_text(
            "import socket\nclass DeniedSocket(socket.socket):\n def __init__(self,*a,**k): raise RuntimeError('AE02 network disabled')\n"
            "def deny(*a,**k): raise RuntimeError('AE02 network disabled')\nsocket.socket=DeniedSocket\nsocket.create_connection=deny\nsocket.getaddrinfo=deny\n")
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONPATH=str(block) + os.pathsep + str(source / "src"))
        commands = [["-m", "unittest", "discover", "-s", "tests/unit"],
                    ["-m", "civilian_air_taxi", "evaluate", "examples/mission.json", "architectures/catalog.json", "d000"],
                    ["-m", "civilian_air_taxi", "lta", "--payload-kg", "500", "--distance-m", "20000"],
                    ["scripts/study.py", "replay", "pilot"], ["scripts/study.py", "replay", "main"],
                    ["scripts/analyze.py", "pilot", "--check"], ["scripts/analyze.py", "main", "--check"],
                    ["scripts/export.py", "--check"], ["scripts/verify.py"],
                    ["-c", "import socket; socket.socket()"]]
        logs = []
        for command in commands:
            r = subprocess.run([python] + command, cwd=source, env=env, capture_output=True, text=True, timeout=180)
            expected = 1 if command == commands[-1] else 0
            logs.append({"command": command, "exit_code": r.returncode, "expected_exit_code": expected,
                         "stdout_tail": r.stdout[-1200:], "stderr_tail": r.stderr[-1200:]})
            print(command[:3], r.returncode, flush=True)
            if r.returncode != expected: raise ValueError(logs[-1])
        return {"status": "PASS", "source_revision": revision, "python": subprocess.check_output([python, "--version"], text=True).strip(),
                "commands": logs, "network": "socket type-compatible denial and DNS denied; explicit negative probe",
                "temporary_export": "removed on context exit", "fresh_installation": False,
                "hosted_CI": False, "empirical_validation": False}


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("--python", required=True); p.add_argument("--save", action="store_true"); a = p.parse_args()
    receipt = check(a.python)
    if a.save: write("docs/results/2026/11-05/source-export.json", receipt)
