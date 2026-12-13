"""Research only. Score fixed action hypotheses; never create a revision."""
import argparse
import json
import statistics
import time
from pathlib import Path

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

MODEL = "MoritzLaurer/deberta-v3-base-zeroshot-v1.1-all-33"
HYPOTHESES = {
    "captions:active_word": "The viewer wants the full phrase to stay visible while each spoken word lights up as it is said.",
    "captions:progressive": "The viewer wants caption words to appear individually as they are spoken, hiding words that have not been spoken yet.",
    "captions:plain": "The viewer wants captions to stay still without highlighting or revealing individual words.",
    "caption_scale:0.8": "The viewer wants the captions to be smaller.",
    "caption_scale:1.2": "The viewer wants the captions to be larger.",
    "framing:full": "The viewer wants a wider camera view instead of the current tight crop.",
    "background:neutral": "The viewer wants a solid neutral fill instead of blurred padding.",
    "graphics:off": "The viewer wants to remove the existing graphic entirely.",
    "graphics_style:detailed_translation": "The viewer wants the existing explanatory graphic to tell the idea more clearly or in more detail.",
    "b_roll:off": "The viewer wants to remove shot inserts and stay with the speaker.",
    "music:off": "The viewer wants the music removed completely.",
    "music:quieter": "The viewer wants to keep the music but at lower volume.",
    "status:unsupported": "The viewer asks for a concrete change outside the listed editing capabilities.",
    "status:ambiguous": "The viewer expresses dissatisfaction without identifying a concrete edit.",
    "status:conflict": "The viewer asks for mutually contradictory changes to the same editing setting.",
}
FAMILIES = {"graphics_style": "graphics"}
THRESHOLD = .85
MARGIN = .15


def resolve(scores):
    groups = {}
    for name, score in scores.items():
        domain, value = name.split(":", 1)
        if domain != "status":
            groups.setdefault(FAMILIES.get(domain, domain), []).append((score, domain, value))
    actions = {}
    if scores["status:conflict"] >= THRESHOLD:
        return actions, "conflict"
    for values in groups.values():
        ranked = sorted(values, reverse=True)
        score, domain, value = ranked[0]
        if score >= THRESHOLD and (len(ranked) == 1 or score - ranked[1][0] >= MARGIN):
            actions[domain] = float(value) if domain == "caption_scale" else value
    if scores["status:unsupported"] >= THRESHOLD:
        return actions, "unsupported"
    return actions, "action" if actions else "abstain"


def evaluate(model, tokenizer, cases, index):
    results = []
    for row in cases:
        start = time.perf_counter()
        inputs = tokenizer([row["feedback"]] * len(HYPOTHESES), list(HYPOTHESES.values()),
                           padding=True, truncation=True, max_length=256, return_tensors="pt")
        with torch.inference_mode():
            values = model(**inputs).logits.softmax(dim=-1)[:, index].tolist()
        scores = dict(zip(HYPOTHESES, values))
        actions, status = resolve(scores)
        expected = row["expected_actions"]
        results.append(dict(row, scores=scores, actions=actions, status=status,
                            latency_ms=1000 * (time.perf_counter() - start),
                            exact=actions == expected,
                            wrong=any(expected.get(k) != v for k, v in actions.items())))
    return results


def report(rows):
    return dict(cases=len(rows), exact=sum(row["exact"] for row in rows),
                wrong=sum(row["wrong"] for row in rows),
                no_action=sum(not row["actions"] for row in rows),
                actionable_exact=sum(row["exact"] and bool(row["expected_actions"]) for row in rows),
                unsupported_detected=sum(row.get("kind") == "unsupported" and row["status"] == "unsupported" for row in rows),
                median_ms=statistics.median(row["latency_ms"] for row in rows))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(2)
    start = time.perf_counter()
    tokenizer = AutoTokenizer.from_pretrained(args.snapshot, local_files_only=True, trust_remote_code=False)
    model = AutoModelForSequenceClassification.from_pretrained(
        args.snapshot, local_files_only=True, trust_remote_code=False, use_safetensors=True).eval()
    load_ms = 1000 * (time.perf_counter() - start)
    index = next(i for i, label in model.config.id2label.items() if label.lower() == "entailment")
    data = {}
    for split, name in (("development", "phase23-feedback-cases.json"), ("frozen_probe", "feedback-nli-probe.json")):
        cases = json.loads(Path(__file__).with_name(name).read_text(encoding="utf-8"))
        rows = evaluate(model, tokenizer, cases, index)
        data[split] = dict(summary=report(rows), rows=rows)
        print(split, data[split]["summary"], flush=True)
    print("Historical owner request", data["development"]["rows"][0]["actions"], flush=True)
    args.output.write_text(json.dumps(dict(model=MODEL, load_ms=load_ms, splits=data), indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
