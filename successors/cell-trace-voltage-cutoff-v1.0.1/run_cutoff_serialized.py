"""Replay the voltage cutoff comparison with canonical rational JSON."""

import argparse
from fractions import Fraction
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PREVIOUS = HERE.with_name("cell-trace-voltage-cutoff-v1")
sys.path.insert(0, str(PREVIOUS))
import run_voltage_cutoff as original
from run_voltage_cutoff import digest, read, require, save

FILES = ("README.md", "protocol.json", "run_cutoff_serialized.py", "audit_cutoff_serialized.py")
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"


def rational_string(value):
    if isinstance(value, Fraction):
        return str(value)
    raise TypeError(f"Unsupported JSON type {type(value).__name__}")


def encode(doc):
    return (json.dumps(doc, sort_keys=True, separators=(",", ":"), allow_nan=False, default=rational_string) + "\n").encode()


def bind(producer):
    plan = read(HERE / "protocol.json")
    inputs, original_freeze = original.bind(producer)
    pin = plan["original_freeze_sha256"]
    marker = original.admit(original_freeze, pin)
    attempt = PREVIOUS / "results/first-attempt.json"
    failure = PREVIOUS / "results/capture-failure.json"
    rejected = read(failure)
    require(digest(attempt) == plan["original_first_attempt_sha256"]
            and read(attempt) == marker and rejected["status"] == "FAILED_RATIONAL_SERIALIZATION"
            and rejected["first_attempt_sha256"] == plan["original_first_attempt_sha256"]
            and rejected["freeze_sha256"] == pin, "first capture refusal lineage")
    return inputs, {"study": plan["study"], "original_freeze_sha256": pin,
                    "failure_sha256": digest(failure), "files_sha256": {p: digest(HERE / p) for p in FILES}}


def admit(freeze, pin):
    require(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned corrected voltage cutoff method")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    path = OUT / "study.json"
    require(read(OUT / "first-attempt.json") == marker and digest(path) == pin, "externally pinned corrected voltage cutoff outcome")
    return read(path)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--producer-root", type=Path, default=OWNER.parent / "storage-density")
    cli.add_argument("action", choices=("seal", "capture", "replay"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    inputs, freeze = bind(args.producer_root)
    if args.action == "seal":
        save(FREEZE, encode(freeze))
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        save(OUT / "first-attempt.json", encode(marker))
        save(OUT / "study.json", encode(original.compute(inputs, marker)))
    else:
        prior = recorded(marker, args.study_sha256)
        require(encode(prior) == encode(original.compute(inputs, marker)), "byte-identical corrected voltage cutoff replay")
    print(digest(OUT / "study.json"))


if __name__ == "__main__":
    main()
