"""Verify exact final-window zero-retention decisions in a Gitless stage."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_string_timing_export import OWNER, ROOT, WRAPPER, bind_study, digest, need

STUDY = OWNER / "successors/cell-trace-zero-retention-v1"


def verify(freeze_pin,study_pin,runtimes):
    files = {}
    bind_study(files,STUDY,freeze_pin,study_pin)
    method = json.loads((STUDY/"freeze.json").read_bytes())
    files.update({ROOT/p:h for p,h in method["source_sha256"].items()})
    here = Path(__file__).resolve()
    files[here] = digest(here)
    owners = {"civilian-air-taxi","storage-density"}
    size = sum(path.stat().st_size for path in files)
    need(size < 80*1024**2,"bounded hardlinked input stage")
    with TemporaryDirectory(prefix="ae02-zero-retention-",dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for source,expected in files.items():
            path = source.relative_to(ROOT)
            need(path.parts[0] in owners and ".git" not in path.parts and source.resolve() == source
                 and digest(source) == expected,"verified confined inputs")
            dst = stage/path
            dst.parent.mkdir(parents=True,exist_ok=True)
            os.link(source,dst)
            need(digest(dst) == expected,"byte-identical hardlink")
        need({p.name for p in stage.iterdir()} == owners and not any(stage.rglob(".git")),"Gitless producer and consumer")
        entry = str((STUDY/"run_zero.py").relative_to(ROOT))
        outputs = {}
        for action,index in (("replay",-3),("audit",-1)):
            cmd = [runtimes[action],"-I","-S","-B","-c",WRAPPER,str(ROOT),entry,action,
                   "--producer-root","storage-density","--freeze-sha256",freeze_pin,"--study-sha256",study_pin]
            got = subprocess.run(cmd,cwd=stage,text=True,capture_output=True,timeout=240)
            need(got.returncode == 0,got.stderr)
            outputs[action] = got.stdout.strip()
            cmd[index] = "0"*64
            bad = subprocess.run(cmd,cwd=stage,text=True,capture_output=True,timeout=30)
            need(bad.returncode != 0 and "pinned zero-retention" in bad.stderr,"incorrect pin refused")
    audit = json.loads(outputs["audit"])
    need(outputs["replay"] == study_pin and audit["status"] == "PASS" and audit["study_sha256"] == study_pin,
         "byte-identical replay and independent exact audit")
    need(not stage.exists() and all(digest(src) == h for src,h in files.items()),"stage removed and inputs retained")
    return {"status":"PASS","freeze_sha256":freeze_pin,"study_sha256":study_pin,"byte_identical_replay":True,
            "independent_audit":audit,"gitless":True,"wrong_pin_controls":{"replay":"freeze","audit":"study"},
            "denial_probes_per_process":5,"staged_owners":sorted(owners),"source_files":len(files),
            "logical_source_bytes":size,"payload_bytes_copied":0,"temporary_export_removed":True,
            "files_sha256":{str(src.relative_to(ROOT)):h for src,h in files.items()},
            "runtimes":{k:subprocess.check_output([p,"--version"],text=True).strip() for k,p in runtimes.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256",required=True)
    cli.add_argument("--study-sha256",required=True)
    cli.add_argument("--replay-python",required=True)
    cli.add_argument("--audit-python",default=sys.executable)
    args = cli.parse_args()
    proof = verify(args.freeze_sha256,args.study_sha256,{"replay":args.replay_python,"audit":args.audit_python})
    print(json.dumps(proof,sort_keys=True,indent=2))
