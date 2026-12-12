# Phase 6 release readiness checkpoint

December 8, 2026, Asia/Manila. Draft PR #3 remains isolated. Release target December 13.

## Implemented

- A why-question now needs a reason marker in a sentence that shares terms with that question part. A later unrelated explanation cannot satisfy the rule. Each match has original cue IDs. This is a conservative gate and can miss an implicit but valid explanation. Lexical overlap and a marker still do not prove entailment.
- “Less blur” replaces full-frame blurred backgrounds with neutral padding and suppresses ambient blur around partial follow crops without discarding their existing tracking or timing. It is a per-revision correction and participates in the existing approval flow. No permanent preference was approved. A controlled regression checks the transition, not editorial preference on unseen footage.
- Installer finds the known E: toolchain or falls back to PATH. A new installation remains staged until the dependency, cached model, app import and FFmpeg checks pass. Launch refuses a known staged installation. Existing installed folders are not overwritten.
- Windows hosted CI stages a new preview, checks overwrite refusal, and publishes a versioned source ZIP with SHA-256. This package requires dependency/model preparation. The optional offline wheelhouse/model-bundle path remains documented.
- The replay command can run the editor with verified cached transcript identity, or transcribe the supplied video offline when weights are prepared. It creates separate data, records elapsed seconds and retains all delivered outputs.

## Editing skill audit

| Requirement | Executed in output | Evidence and limit |
|---|---|---|
| Story, retention and pacing | Transcript-based segment selection, contextual opening guards, causal cue checks, limited source-aware opening trims | Exact source timing survives. No validated retention prediction, general dialogue pacing policy or reliably complete payoff. |
| Camera composition | Source-shot layouts, stable portrait follow, wide fallback, targeted graphic panels, optional neutral pads | Existing rendered footage shows direction changes. Speaker identity, overlays in source footage, and across-shot quality still need review. |
| Typography and animation | Measured two-line captions, timed word emphasis, readability floor and user revision | 360 px sampled proof and automated text bounds. Fast speech and source graphics can still compete with captions. |
| Motion graphics | Historical price comparisons and explicitly labeled paddle illustration with timed payoff | Real rendered examples exist. Broader explanatory templates and visual collision checks remain open. |
| B-roll | Explicitly approved cue-tagged local insert, file checksum, timed overlay | Rendered synthetic coverage exists. No approved diverse real-asset evaluation or semantic retrieval. |
| Music and sound design | Optional local approved bed, conservative fades/ducking, loudness and true-peak check | Real mixed A/B render exists. Music listening approval and purposeful effects are open. No default music. |
| Dialogue | Normalization and final program measurement | Measurements are reproducible. No independent intelligibility review or verified repair for real noisy dialogue. |
| Color | Preserve source appearance | Shot-based color treatment remains proposed, not an operational lesson. |

## Real-world and semantic blockers

The managed local executor still returns HRESULT 0x8007000A even for a trivial process. This reproduces the Phase 5 launcher failure before CLIPPS starts. Consequently the real second podcast could not be rerendered or independently played in this session. The replay path is provided for the physical PC. No additional authorized human recordings were found in the available project sources. The held-out human test and the broad subjective release gate are open.

The vendor provides a small DeBERTa NLI candidate with contradiction, entailment and neutral outputs, and an ONNX export. This is a better candidate to measure than topical similarity alone. It has not been downloaded, run, benchmarked or adopted on this PC. A model benchmark should use independently labeled pairs of exact answer passages and claims for each question part, with negation, missing qualifiers and distractors retained. Until it runs on the target PC and improves those decisions measurably, the unchanged offline heuristic remains the default.

Vendor source: https://huggingface.co/cross-encoder/nli-deberta-v3-xsmall

The packaged source, hosted browser smoke and model-free regressions do not establish fresh physical-PC installation, disconnected model preparation, complete audiovisual approval or December 13 release acceptance.
