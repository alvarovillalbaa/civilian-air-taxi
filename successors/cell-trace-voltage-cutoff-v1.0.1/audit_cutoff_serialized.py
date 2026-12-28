"""Verify the corrected output with the independently frozen cutoff audit."""

import argparse
from pathlib import Path
from unittest.mock import patch

from run_cutoff_serialized import OWNER, admit, bind, encode, recorded
import audit_voltage_cutoff as independent


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--producer-root", type=Path, default=OWNER.parent / "storage-density")
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    args = cli.parse_args()
    inputs, freeze = bind(args.producer_root)
    marker = admit(freeze, args.freeze_sha256)
    with patch.object(independent, "encode", encode):
        result = independent.audit(inputs, marker, recorded(marker, args.study_sha256))
    print(encode(result | {"study_sha256": args.study_sha256}).decode(), end="")


if __name__ == "__main__":
    main()
