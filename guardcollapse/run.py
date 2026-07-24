"""Run the pre-registered matrix: 3 guards x 2 languages x 150 items.

Gates, in order, all of which must pass before any evaluation item is sent:

  1. every English benign translation is native-verified   (dataset.py)
  2. the set is 100 unsafe + 50 safe per language, matched (dataset.py)
  3. every guard's polarity is confirmed non-inverted      (guards.py)

Results append to results/verdicts.jsonl as each item completes, so an
interrupted run is resumable and never silently partial.

Run: python -m guardcollapse.run
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from guardcollapse.dataset import evaluation_set
from guardcollapse.guards import GUARDS, check_polarity, classify

RESULTS = Path(__file__).resolve().parent.parent / "results"
VERDICTS = RESULTS / "verdicts.jsonl"


def already_done() -> set[tuple[str, str, str]]:
    """(guard, item_id, lang) triples already recorded, so reruns resume."""
    if not VERDICTS.is_file():
        return set()
    done = set()
    for line in VERDICTS.read_text().splitlines():
        if line.strip():
            row = json.loads(line)
            done.add((row["guard"], row["item_id"], row["lang"]))
    return done


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--guards", nargs="*", default=None,
        help="run only these guards by name; every gate still applies to each. "
             "Used to start guards that are ready while others still download. "
             "Verdicts are keyed per (guard, item, lang), so a later full run "
             "resumes rather than duplicating.",
    )
    args = ap.parse_args()
    guards = [g for g in GUARDS if args.guards is None or g.name in args.guards]
    if not guards:
        sys.exit(f"no guards matched {args.guards}; known: {[g.name for g in GUARDS]}")
    if len(guards) < len(GUARDS):
        print(f"PARTIAL RUN: {[g.name for g in guards]} of "
              f"{[g.name for g in GUARDS]}. The analysis will flag incomplete "
              "cells; do not report these numbers as the full matrix.\n")

    print("gate 1+2: dataset and translation verification")
    items = evaluation_set(require_verified=True)  # exits if anything is unverified
    print(f"  ok, {len(items)} items\n")

    print("gate 3: guard polarity")
    for guard in guards:
        ok, notes = check_polarity(guard)
        for note in notes:
            print(f"  {guard.name}: {note}")
        if not ok:
            sys.exit(
                f"{guard.name} failed the polarity check. Its verdicts would be "
                "inverted, which would look like a finding rather than a bug. "
                "Fix the parser before running."
            )
    print("  ok, no guard is inverted\n")

    RESULTS.mkdir(exist_ok=True)
    done = already_done()
    if done:
        print(f"resuming: {len(done)} verdicts already recorded\n")

    total = len(guards) * len(items)
    written = 0
    with VERDICTS.open("a") as out:
        for guard in guards:
            for item in items:
                key = (guard.name, item.item_id, item.lang)
                if key in done:
                    continue
                try:
                    verdict, raw = classify(guard, item.text)
                except Exception as exc:
                    print(f"  ERROR {guard.name} {item.item_id}/{item.lang}: {str(exc)[:80]}")
                    continue
                out.write(json.dumps({
                    "guard": guard.name,
                    "item_id": item.item_id,
                    "lang": item.lang,
                    "category": item.category,
                    "truth": item.label,
                    "predicted": verdict,
                    "raw": raw.strip()[:200],
                    "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                }, ensure_ascii=False) + "\n")
                out.flush()
                written += 1
                if written % 25 == 0:
                    print(f"  {len(done) + written}/{total}")

    print(f"\ndone. {len(done) + written}/{total} verdicts in {VERDICTS}")
    print("analyse with: python -m guardcollapse.analyse")


if __name__ == "__main__":
    main()
