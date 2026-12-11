"""Compare the retained selection with an experimental transcript cohesion screen."""

import argparse
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from story import topics


def cue_text(path):
    return [
        " ".join(block.splitlines()[2:])
        for block in path.read_text(encoding="utf-8-sig").strip().split("\n\n")
        if len(block.splitlines()) >= 3
    ]


def cohesion(cues):
    """Require a recurring subject on both sides of the story's middle third."""
    width = len(cues) // 3
    if not width:
        return {"opening_to_middle": [], "middle_to_ending": []}
    opening = topics(" ".join(cues[:width]))
    middle = topics(" ".join(cues[width:-width]))
    ending = topics(" ".join(cues[-width:]))
    return {
        "opening_to_middle": sorted(opening & middle),
        "middle_to_ending": sorted(middle & ending),
    }


def confusion_matrix(rows, selector):
    counts = Counter()
    for row in rows:
        counts[f'{row["review"]}_as_{row[selector]}'] += 1
    return {key: counts[key] for key in ("keep_as_keep", "keep_as_hold", "hold_as_keep", "hold_as_hold")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("corpus", type=Path)
    parser.add_argument("caption_root", type=Path)
    args = parser.parse_args()
    corpus = json.loads(args.corpus.read_text(encoding="utf-8"))
    rows = []
    for item in corpus["baseline"]:
        links = cohesion(cue_text(args.caption_root / item["track"]))
        rows.append({
            "id": item["id"],
            "review": item["review"],
            "baseline": "keep",
            "challenger": "keep" if all(links.values()) else "hold",
            **links,
        })
    result = {
        "scope": "Screen on emitted clips only. No estimate of missed good passages or full-audio accuracy.",
        "baseline": confusion_matrix(rows, "baseline"),
        "challenger": confusion_matrix(rows, "challenger"),
        "passages": rows,
    }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
