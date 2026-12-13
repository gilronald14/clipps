"""Research only: benchmark a stronger model with short action IDs and strict validation."""
import importlib
import json
import statistics
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS.parent))
import editorial

harness = importlib.import_module("phase23-feedback-model")
ACTIONS = dict(zip("ABCDEFGHIJKL", harness.ACTIONS))
PROMPT = """Read the user's video feedback. Decide which actions they actually request.
Use JSON with two keys: edits (a list of short IDs) and status (action, unsupported,
ambiguous, or conflict). Leave edits empty for vague complaints or conflicting requests.
Use only the following IDs and do not guess. A negative mention is not a request.
If one part is actionable and another is unsupported, list the actionable edits and
set status to unsupported.
A Keep caption phrase visible and highlight the currently spoken word
B Reveal caption words one at a time as spoken, hiding future words
C Make captions static without word effects
D Reduce caption size
E Increase caption size
F Show a wider/full frame
G Replace blurred padding with solid fill
H Remove the graphic
I Improve the explanatory graphic already in this clip
J Remove cutaway shots
K Remove background music completely
L Keep music and lower its volume
The evaluation clip has timed captions, a tight crop, blurred padding, an
editable explanatory graphic, cutaways, and background music.
"""


def evaluate(model, cases):
    output = []
    with TemporaryDirectory() as scratch:
        for case in cases:
            row = dict(case)
            baseline = editorial.feedback(Path(scratch) / "feedback.json", {
                "verdict": "revise", "clip": 0, "note": case["feedback"],
            }, graphics_kinds=("translation",), retain_unresolved=True)[-1]
            row["baseline"] = baseline["changes"]
            try:
                raw = harness.request("/api/chat", {
                    "model": model, "stream": False, "format": "json", "keep_alive": "10m",
                    "options": {"temperature": 0, "seed": 23, "num_ctx": 1024, "num_predict": 48},
                    "messages": [
                        {"role": "system", "content": PROMPT},
                        {"role": "user", "content": json.dumps({"feedback": case["feedback"]})},
                    ],
                })
                row["ns"] = {key: raw[key] for key in ("total_duration", "load_duration")}
                row["response"] = raw["message"]["content"]
                decoded = json.loads(row["response"])
                if type(decoded) != dict or set(decoded) != {"edits", "status"}:
                    raise ValueError("unexpected_fields")
                status, ids = decoded["status"], decoded["edits"]
                if status not in ("action", "unsupported", "ambiguous", "conflict"):
                    raise ValueError("unexpected_status")
                if not isinstance(ids, list) or len(ids) > 4 or any(
                    not isinstance(item, str) or item not in ACTIONS for item in ids
                ):
                    raise ValueError("unexpected_action")
                if (status in ("ambiguous", "conflict") and ids) or (status == "action" and not ids):
                    raise ValueError("status_action_mismatch")
                row["actions"] = harness.validate(
                    {"actions": [ACTIONS[item] for item in dict.fromkeys(ids)], "limitations": []},
                    harness.ACTIONS,
                )
                row["status"] = status
            except (ValueError, KeyError, TypeError, OSError) as error:
                row["error"] = type(error).__name__ + ": " + str(error)[:150]
            output.append(row)
    return output


def summary(rows):
    valid = [r for r in rows if "actions" in r]
    return {
        "count": len(rows), "valid": len(valid),
        "exact": sum(r["actions"] == r["expected_actions"] for r in valid),
        "actionable_exact": sum(r["actions"] == r["expected_actions"] and bool(r["actions"]) for r in valid),
        "wrong": sum(any(r["expected_actions"].get(k) != v for k, v in r["actions"].items()) for r in valid),
        "no_action": sum(not r["actions"] for r in valid),
        "unsupported_detected": sum(r["kind"] == "unsupported" and r["status"] == "unsupported" for r in valid),
        "baseline_exact": sum(r["baseline"] == r["expected_actions"] for r in rows),
        "baseline_wrong": sum(any(r["expected_actions"].get(k) != v for k, v in r["baseline"].items()) for r in rows),
        "median_ms": statistics.median([r["ns"]["total_duration"] / 1e6 for r in rows if "ns" in r])
        if any("ns" in r for r in rows) else None,
    }


if __name__ == "__main__":
    model, output = sys.argv[1:]
    splits = {}
    for name, file in (("development", "phase23-feedback-cases.json"), ("frozen_probe", "feedback-nli-probe.json")):
        rows = evaluate(model, json.loads((TOOLS / file).read_text(encoding="utf-8")))
        splits[name] = {"score": summary(rows), "rows": rows}
        print(name, splits[name]["score"], flush=True)
        Path(output).write_text(json.dumps(splits, indent=2), encoding="utf-8")
    print("Owner request", splits["development"]["rows"][0].get("actions"), flush=True)
