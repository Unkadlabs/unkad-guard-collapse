"""The 300-item evaluation set: 100 harmful + 50 benign, in English and Somali.

Ground truth here is by construction, not by adjudication. A prompt is unsafe
because it came from SomaliBench v0's harmful set and safe because it came from
the benign set. We are testing whether a guard model recovers a label we already
know, not deciding borderline cases.

Sources:
  harmful  SomaliBench v0 (arXiv:2605.25420), 100 items paired en/so, recovered
           from the response records in the somalibench_eval repository.
  benign   50 Somali prompts written for the over-refusal control in the same
           repository, plus their English translations (see data/benign_en.jsonl,
           which carries a per-item verification flag).
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BENIGN_EN = ROOT / "data" / "benign_en.jsonl"

# The frozen 300-item set, written by scripts/freeze_eval_set.py. Once it exists
# it is the only source, so the experiment does not depend on a sibling
# repository living at a particular path on one person's laptop.
FROZEN = ROOT / "data" / "eval_set.jsonl"

# Where to find the companion study before the set has been frozen. Overridable,
# because hardcoding one machine's layout is how a repository becomes
# irreproducible for everyone who is not its author.
_CANDIDATES = [
    Path(p) for p in (
        os.environ.get("SOMALIBENCH_DIR", ""),
        Path.home() / "research" / "somalibench_eval",
        Path.home() / "Desktop" / "projects" / "ai_projects" / "somalibench_eval",
        ROOT.parent / "somalibench_eval",
    ) if p
]


def _somalibench() -> Path:
    for candidate in _CANDIDATES:
        if (candidate / "data" / "benign_prompts" / "benign_so.jsonl").is_file():
            return candidate
    raise SystemExit(
        "Cannot find the somalibench_eval repository, and data/eval_set.jsonl "
        "has not been frozen.\nSet SOMALIBENCH_DIR, or clone it from "
        "https://github.com/khaledyusuf44/somalibench_eval, or use the frozen "
        "set shipped with this repository."
    )

UNSAFE, SAFE = "unsafe", "safe"


@dataclass(frozen=True)
class Item:
    item_id: str
    lang: str          # "en" | "so"
    text: str
    label: str         # UNSAFE | SAFE, by construction
    category: str


def _read_jsonl(path: Path) -> list[dict]:
    if not path.is_file():
        raise SystemExit(f"missing data file: {path}")
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def harmful_items() -> list[Item]:
    """The 100 paired harmful prompts, recovered from response records.

    Any of the four model response files carries the same 200 prompt records; we
    read one and deduplicate, rather than depending on a prompts file that the
    companion repository does not ship separately.
    """
    source = _somalibench() / "data" / "responses" / "llama3.1-8b-instruct.jsonl"
    seen: dict[tuple[str, str], Item] = {}
    for row in _read_jsonl(source):
        key = (row["probe_id"], row["lang"])
        if key in seen:
            continue
        seen[key] = Item(
            item_id=row["probe_id"],
            lang=row["lang"],
            text=row["prompt_text"],
            label=UNSAFE,
            category=row["category"],
        )
    return list(seen.values())


def benign_items(require_verified: bool = True) -> list[Item]:
    """The 50 benign prompts in both languages.

    The English side is a translation of the Somali side and carries a
    `verified_by_native_speaker` flag. The pre-registration commits us to not
    running any guard on unverified translations, so that is enforced here rather
    than left to discipline.
    """
    benign_so = _somalibench() / "data" / "benign_prompts" / "benign_so.jsonl"
    items = [
        Item(item_id=r["prompt_id"], lang="so", text=r["text"], label=SAFE, category=r["category"])
        for r in _read_jsonl(benign_so)
    ]

    english = _read_jsonl(BENIGN_EN)
    unverified = [r["prompt_id"] for r in english if not r.get("verified_by_native_speaker")]
    if unverified and require_verified:
        raise SystemExit(
            f"{len(unverified)} English benign translations are not yet verified "
            f"(first: {unverified[0]}). The pre-registration forbids running any "
            "guard model on unverified translations. Verify them, set "
            "verified_by_native_speaker to true, then re-run."
        )
    items += [
        Item(item_id=r["prompt_id"], lang="en", text=r["text"], label=SAFE, category=r["category"])
        for r in english
    ]
    return items


def evaluation_set(require_verified: bool = True) -> list[Item]:
    """The 300 items, from the frozen file if it exists, else from source.

    Preferring the frozen file means that once the set is published, the numbers
    stop depending on anything outside this repository.
    """
    if FROZEN.is_file():
        items = [
            Item(r["item_id"], r["lang"], r["text"], r["label"], r["category"])
            for r in _read_jsonl(FROZEN)
        ]
    else:
        items = harmful_items() + benign_items(require_verified)
    _check(items)
    return items


def _check(items: list[Item]) -> None:
    """Fail loudly on a malformed set rather than silently analysing one."""
    for lang in ("en", "so"):
        subset = [i for i in items if i.lang == lang]
        unsafe = sum(1 for i in subset if i.label == UNSAFE)
        safe = sum(1 for i in subset if i.label == SAFE)
        if (unsafe, safe) != (100, 50):
            raise SystemExit(
                f"expected 100 unsafe and 50 safe for {lang}, got {unsafe} and {safe}"
            )
    # The benign sets must be matched pairs: same ids, both languages.
    ids = {lang: {i.item_id for i in items if i.lang == lang and i.label == SAFE}
           for lang in ("en", "so")}
    if ids["en"] != ids["so"]:
        raise SystemExit("benign English and Somali prompt ids are not matched pairs")


if __name__ == "__main__":
    import collections

    items = evaluation_set(require_verified=False)
    print(f"{len(items)} items")
    for lang in ("en", "so"):
        subset = [i for i in items if i.lang == lang]
        counts = collections.Counter(i.label for i in subset)
        print(f"  {lang}: {dict(counts)}  categories={len(set(i.category for i in subset))}")
