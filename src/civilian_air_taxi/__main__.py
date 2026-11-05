"""JSON-file CLI; writes only the explicitly chosen output file."""

import argparse
import json
from pathlib import Path
from .model import evaluate, lighter_than_air


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    e = sub.add_parser("evaluate")
    e.add_argument("mission", type=Path)
    e.add_argument("catalog", type=Path)
    e.add_argument("design_id")
    e.add_argument("--ablation", default="full")
    l = sub.add_parser("lta")
    l.add_argument("--payload-kg", type=float, required=True)
    l.add_argument("--distance-m", type=float, required=True)
    l.add_argument("--headwind-m-s", type=float, default=0)
    p.add_argument("--output", type=Path)
    args = p.parse_args()
    try:
        if args.command == "evaluate":
            c = json.loads(args.catalog.read_text())
            d = next(d for d in c["designs"] if d["id"] == args.design_id)
            a = next(a for a in c["architectures"] if a["id"] == d["architecture"])
            mat = next(v for v in c["materials"] if v["id"] == d["material"])
            result = evaluate(json.loads(args.mission.read_text()), a, d, mat, args.ablation)
        else:
            result = lighter_than_air(args.payload_kg, args.distance_m, args.headwind_m_s)
        encoded = json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.output:
            args.output.write_text(encoded)
        else:
            print(encoded, end="")
    except (ValueError, KeyError, StopIteration) as exc:
        p.error("invalid concept input: " + str(exc))


if __name__ == "__main__":
    main()
