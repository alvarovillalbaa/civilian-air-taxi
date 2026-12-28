"""Apply the original independent audit to the corrected first outcome."""

from run_corrected import admit, arguments, bind, encode, recorded
from audit_resources import audit

if __name__ == "__main__":
    args = arguments()
    inputs, method = bind(args.producer_root)
    marker = admit(method, args.freeze_sha256)
    result = recorded(marker, args.study_sha256)
    report = audit(inputs, marker, result) | {"freeze_sha256": args.freeze_sha256, "study_sha256": args.study_sha256}
    print(encode(report).decode(), end="")
