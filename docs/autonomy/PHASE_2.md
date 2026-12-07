# Phase 2 editorial intelligence checkpoint

December 7, 2026, Asia/Manila. Development remains in draft PR #3.

- The article-length interview selector uses an offline lexical evidence score and cue references. It checks context-dependent openings, topic continuation, matches per opening question part, source order and closing evidence. It can emit fewer results. Lexical matching does not establish semantic entailment.
- Portrait framing uses reliable source shots and validated subject positions. Low-resolution crops are limited to reduce enlargement. Full-frame fallback retains important uncertain views. Stable subject detection does not establish an audible speaker's identity.
- Production ASS captions use source words, measured width, up to two lines, restrained timed emphasis, and a minimum legible size. Review fast phrases and pre-existing graphics that compete with captions.
- Optional local assets require approved provenance and usage permission. The planner matches tags to cues, keeps evidence, verifies checksums and ducks music under dialogue. Configure `CLIPPS_ASSET_MANIFEST` with an approved local catalog. The benchmark deliveries omit added music and B-roll because a suitable approved catalog was not available. Generated QA fixtures verified timing, ducking and dialogue dominance.
- Per-clip feedback, project preferences, or explicitly scoped future-project preferences are supported. Project-specific settings win conflicts with global defaults. Global profiles require an explicit content profile, and the registry supports inspection, disabling and reset. No production feedback preference was approved on the user's behalf. A test rendered a separate podcast-profile import with a simulated approved setting.
- The optional asset enhancements and caption revision reuse the source timeline, and previously completed jobs and outputs remain available.
- Technical and editorial evidence includes per-shot choices, caption metrics, black frame intervals and measured final loudness. A failed shot render can retry with conservative full-frame framing. Independent full playback with sound remains a release requirement.

## Benchmarks

| Render | Source seconds | Duration | Integrated LUFS | True peak dBTP | Caption lines |
|---|---:|---:|---:|---:|---:|
| Avatar presence | 1127.98–1176.58 | 48.67 s | −16.03 | −2.07 | 2 |
| Quest pricing | 619.04–649.24 | 30.27 s | −15.92 | −1.45 | 2 |
| Technology change | 2293.80–2326.60 | 32.87 s | −16.14 | −1.45 | 2 |

All three are 1080 × 1920. The caption engine used 62 px at export, about 20.7 px at 360 pixels wide. Some phrases are still fast. No black intervals of at least 0.25 seconds were detected. The independent sampled-frame and subtitle review preferred Quest pricing, with its price comparison, specific payoff and visual variation. The avatar sample retained some dominant-blur wide shots. The third sample had a weak opening and ending. The first excerpts from a second podcast selected promotional material and exposed collision with a source lower third. Those results were rejected and additional source sections and promotion rules were tested. These results are development evidence, not approval.

A revision of the avatar passage from “Use plain captions” removed its 12 keyword emphases while retaining the same 48.67-second source cut. The prior version was preserved. The revision test did not approve a persistent user preference.

## Local semantic model feasibility

ONNX Runtime is present. No local LLM runner or compatible candidate weights were found in the tested environment. The Qwen vendor lists a 1.12 GB Q4_K_M 1.5B model, a candidate for a bounded CPU or GPU experiment, not a demonstrated latency or VRAM result. Weights alone do not prove that a model can distinguish a fully answered question from topical overlap. An ONNX entailment/reranking experiment should separately validate each question part against cue evidence, preserve lexical fallback and benchmark on this PC before adoption. Vendor model: https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/tree/main

Release work remains: diverse approved media, independent full playback, a measured local semantic provider, improved opening/payoff and lower-third checks, and listening approval of licensed sound beds. Preserve the December 13 release target and the draft branch.
