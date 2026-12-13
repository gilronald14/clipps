"""Compare the installed feedback parser with explicit action labels."""
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import editorial


def main():
    cases = json.loads(Path(__file__).with_name("phase23-feedback-cases.json").read_text(encoding="utf-8"))
    results = []
    with tempfile.TemporaryDirectory() as folder:
        for case in cases:
            result = editorial.feedback(
                Path(folder) / "feedback.json",
                {"verdict": "revise", "clip": 0, "note": case["feedback"]},
                graphics_kinds=("translation",),
                retain_unresolved=True,
            )[-1]
            results.append({
                **case,
                "actual_actions": result["changes"],
                "action_match": result["changes"] == case["expected_actions"],
                "incorrect_actions": {
                    key: value for key, value in result["changes"].items()
                    if case["expected_actions"].get(key) != value
                },
                "notes": result["unhandled"],
                "status": result["status"],
            })
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
