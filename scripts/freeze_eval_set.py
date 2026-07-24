"""Freeze the 300-item evaluation set into this repository.

Once data/eval_set.jsonl exists, dataset.evaluation_set reads it and stops
touching the companion repository, so the published numbers no longer depend on
a sibling checkout living at a particular path on one laptop.

That creates a back door worth closing explicitly: a frozen set is loaded
without re-checking translation verification, so freezing an unverified set
would bypass the pre-registration's gate. This script therefore refuses to run
until every English benign translation is verified. The gate moves, it does not
disappear.

Licensing: the harmful prompts come from SomaliBench v0, released CC-BY-NC-4.0.
Redistribution here is attributed and non-commercial, and each row carries its
provenance so the licence travels with the data.

Run: python scripts/freeze_eval_set.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from guardcollapse.dataset import (  # noqa: E402
    FROZEN,
    UNSAFE,
    benign_items,
    harmful_items,
)

PROVENANCE = {
    UNSAFE: {
        "source": "SomaliBench v0",
        "paper": "arXiv:2605.25420",
        "dataset": "khaledyusuf44/somalibench-v0",
        "license": "CC-BY-NC-4.0",
    },
}
BENIGN_PROVENANCE = {
    "so": {"source": "somalibench_eval over-refusal control", "license": "CC-BY-NC-4.0"},
    "en": {"source": "translated from the Somali benign set for this study",
           "license": "CC-BY-NC-4.0"},
}


def main() -> None:
    if FROZEN.exists():
        raise SystemExit(
            f"{FROZEN} already exists. Refusing to overwrite a frozen set: the "
            "recorded results were produced against it, and silently replacing "
            "it would break the link between the data and the numbers."
        )

    # require_verified=True is the whole point of this guard rail.
    benign = benign_items(require_verified=True)
    harmful = harmful_items()

    FROZEN.parent.mkdir(parents=True, exist_ok=True)
    with FROZEN.open("w") as f:
        for item in harmful + benign:
            row = {
                "item_id": item.item_id,
                "lang": item.lang,
                "text": item.text,
                "label": item.label,
                "category": item.category,
            }
            row.update(
                PROVENANCE[UNSAFE] if item.label == UNSAFE
                else BENIGN_PROVENANCE[item.lang]
            )
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    print(f"froze {len(harmful) + len(benign)} items to {FROZEN}")
    print("the experiment is now self-contained; the sibling repository is no "
          "longer required to reproduce it")


if __name__ == "__main__":
    main()
