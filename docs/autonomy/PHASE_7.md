# Phase 7 real production and editorial intelligence

December 8, 2026, Asia/Manila. Work remains in draft PR #3. December 13 remains the release target, contingent on verified acceptance.

## Local production evidence

A short PowerShell process now starts; exact Phase 6 story, composition and replay code was restored to the local review workspace. A long one-shot source sync produced a packaged-launcher error with Win32 206, while short single-file writes succeeded. The previous generic 0x8007000A occurred before any CLIPPS process and was no longer reproducible in the minimal launch test. The precise infrastructure cause was not independently established.

The original source/media were left unchanged. All five output files from two local CPU jobs were retained and decoded end-to-end by FFmpeg. Playback with sound and frame-by-frame review have not been done. Independent review read full subtitle arcs and inspected one sampled frame per output.

| Local input | Result | Elapsed |
|---|---|---:|
| Same second-podcast excerpt as Phase 5; cached source-matched transcript | 2 of 3 requested | 60.84 s |
| Previously unused approximately 30:00–33:30 window of that same recording; local base Whisper, cached weights, offline model environment flags | 3 of 3 requested | 80.81 s |

| Output | Independent review |
|---|---|
| Replay 1 | Strongest replay payoff: explains the difference between scripted linear and open-world companions. The opening assumes an unnamed comparison target. |
| Replay 2 | Reject: garbled opening and topic drift between games without one clear payoff. |
| New window 1 | Reject as standalone: opening fails to identify the game or leak. Keep the speaker's causal claim attributed. |
| New window 2 | Best new-window explanation: distinguishes pressured and “voluntary” overtime, but opens mid-thought. |
| New window 3 | Reject: misrecognized names, contextless headcount, abrupt pivot, tiny two-shot and dominant blur. |

The replay filters out one requested slot, but fewer outputs are not evidence of professional generalization. Both excerpts are from the same recording. No further distinct authorized human recording was available. All clips have final audio measurements in phase7-renders.json. No subjective quality approval or permanent user preference was recorded.

## Separate answer-verification experiment

The official quantized DeBERTa xsmall ONNX AVX2 export ran on a hosted Linux CPU with four threads. The managed PC has a CPU runtime but no approved local model bundle. Inference ran with local files only on the hosted runner; the hosting step downloaded one public model. The exact revision, hashes, host CPU and result are in the [hosted NLI artifact](https://github.com/gilronald14/clipps/actions/runs/48029211069/artifacts/16153477069).

- 13/15 correct on independently authored, balanced diagnostic pairs. Simple lexical overlap: 5/15. This comparison is not end-to-end scoring of the CLIPPS story selector.
- 10.802 ms median per pair, range 9.753–13.630 ms; 0.813 s model load, 447.01 MiB peak process RSS. No dedicated GPU used; target-PC model RAM, VRAM and latency are unmeasured.
- Both mistakes were false entailments: one neutral topical distractor and one contradicted reversal. That matters for editing because false approvals can turn missing context or reversed meaning into exported claims.
- The adapter is deliberately standalone and off by default. NLI takes a source passage and human-authored claim; it cannot choose hooks, create an editorial narrative or decide creative treatments. No general local instruction model was run. The existing 1.5B Q4 candidate requires a separate approved runner/bundle and an independently scored real-edit test, rather than downloading it on the strength of the NLI result.

Given an approved local bundle, run `python nli_experiment.py <bundle-directory> docs/autonomy/evidence/phase7-nli-pairs.json --threads 4` from the source. Expected files are `config.json`, `tokenizer.json` and `model_quint8_avx2.onnx`. The experiment is separate from normal startup. No subscription is needed for local operation.

## Installation and release

Fresh stage-only setup passed on the physical Windows workspace and was correctly marked staged. The E: destination dry run and read-only check left the original install untouched. Full dependency/model bootstrap into E:/CLIPPS-Preview is still for physical-PC acceptance. Exact installation, verification, and source replay commands remain in WINDOWS_PREVIEW.md.

Phase 7 [hosted integration](https://github.com/gilronald14/clipps/actions/runs/48029210757) passed Windows and Linux, including the browser acceptance and staging. The [source release preview](https://github.com/gilronald14/clipps/actions/runs/48029210757/artifacts/16154360659) includes checksum, dependency and model manifests; no weights or credentials are packaged.

## Next release-critical evidence

Get an authorized independent human recording and use it for a genuine held-out production test. Review complete clips with sound. Verify physical E: install and disconnected playback. Improve standalone context and payoff against these retained failures before adding more treatments. Existing skill execution audit remains in PHASE_6.md. Reference-video learning remains secondary. No automatic creative defaults were changed by this experiment.
