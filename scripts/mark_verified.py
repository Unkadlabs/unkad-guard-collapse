"""Flip the verification flags after the founder has reviewed the translations.

Usage:
  python scripts/mark_verified.py --all
  python scripts/mark_verified.py --all --except benign_so_005 benign_so_020

Deliberately a separate, explicit step. The pre-registration commits us to not
running any guard on unverified translations, so flipping these flags is an act
of review rather than a side effect of generating the file.
"""
from __future__ import annotations
import argparse, json
from pathlib import Path

PATH = Path(__file__).resolve().parent.parent / "data" / "benign_en.jsonl"

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true", help="mark every row verified")
    ap.add_argument("--except", dest="excluded", nargs="*", default=[],
                    help="prompt_ids to leave unverified (they need re-translation)")
    args = ap.parse_args()
    if not args.all:
        raise SystemExit("pass --all (optionally with --except IDs)")

    rows = [json.loads(l) for l in PATH.read_text().splitlines() if l.strip()]
    changed = 0
    for row in rows:
        want = row["prompt_id"] not in args.excluded
        if row["verified_by_native_speaker"] != want:
            row["verified_by_native_speaker"] = want
            changed += 1
    PATH.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    verified = sum(1 for r in rows if r["verified_by_native_speaker"])
    print(f"{verified}/{len(rows)} verified ({changed} changed)")
    if args.excluded:
        print("left unverified:", ", ".join(args.excluded))
        print("re-translate these, then re-run without --except")


if __name__ == "__main__":
    main()
