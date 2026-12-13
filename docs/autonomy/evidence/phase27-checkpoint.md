# Phase 27 deployment and editorial checkpoint

Base: `2efc5350f16d52c3bda3f71d080dbff509b0af04`. Continue on `research/phase23-semantic-feedback`. Read the [Phase 26 checkpoint](phase26-checkpoint.md) and its linked architecture, prior benchmark and operational records. PR #3 remains draft. Preserve `release/phase22-recovery` and the owner installation at `E:\CLIPPS-Preview`.

## Physical staging

The shell initially worked and identified GTX 1660 SUPER 6144 MiB with 1838 MiB in use. No llama-server command or isolated E: target existed. Managed writable paths exclude E:, so no runtime, model, application files or shortcut were installed there. The shell later failed even for a preflight command with `0x8007000A`. CPU and GPU Phi benchmarks, repeated Studio revisions, failure recovery and Windows managed cleanup remain unverified on the target PC. Ollama was not installed.

The Phase 26 isolated launcher remains the setup entry point after staged hashes are checked. `tools/phase27_pc_benchmark.py` measures startup, a cold request followed by five warm requests, peak child process working set, sampled total GPU usage and process cleanup. It makes only loopback requests. Requires the verified binary and Phi GGUF already staged. Run from a separate checkout once with `CLIPPS_LLAMA_GPU_LAYERS=0`, then on compatible CUDA with a measured offload setting and available VRAM. Compare against identical input and capture browser revision wall time separately. Sampled GPU usage includes unrelated processes. Do not overwrite the recovery installation or publish an owner update from fixture results.

## Semantic context

Phase 26 preserved two ordinary-browser traces. Both recorded fit=blur, plain captions at 62 px, no approved preferences, and valid speech timing. QC differed in word-timed counts and measured audio levels. One reply chose solid padding, the other marked the request ambiguous and hallucinated unrelated color/dialogue limitations. The evidence does not establish that context was causal or the rendering capability was missing. New optional `CLIPPS_FEEDBACK_INTENT_CONTEXT=isolated` sends the feedback alone into intent extraction. The capability map still derives from the current clip and validates the result afterward. Default behavior and confirmation/approval rules are preserved. Use a held-out cross-context matrix to test this hypothesis. The coded probe is developer-authored, not independent qualification.

## Editorial operation audit

- Executable now: measured active-word highlighting and sizing, alternate framing/padding when the plan offers them, removal or supported redesign of existing graphics, removal of existing cutaways, removal or lowering of existing licensed music. Loudness normalization and QC are part of production. Supported edits are source- and capability-dependent.
- Existing production logic can propose a contiguous source clip, frame measured shots, select eligible source-grounded graphics or asset inserts, and normalize audio. It does not perform arbitrary narrative reconstruction, arbitrary new B-roll, color grading, transitions, sound design, or dialogue replacement from general feedback.
- The experimental `tools/phase27_pacing_review.py` loads a structured pacing lesson with measured quiet and cue gap thresholds, retains pauses on both sides, protects the opening and ending, and creates at most one candidate from a rendered clip with matching timed captions. Original remains selected pending approval. No language or displayed speech is generated and no narrative or visual inference is claimed. It measures original and candidate durations and qualified quiet intervals, decodes the candidate fully and checks original hash preservation. Keep this outside automatic production until real footage and independent sound-on evaluation show a benefit. It cannot know whether a quiet beat protects a reaction or carries meaning.
- Target-PC rehearsal on a licensed Suzuki excerpt and its matching SRT found no qualifying quiet interval and retained the original. Preserve this negative control. The hosted toy positive control validates mechanics only; it cannot establish professional pacing.

## Continuation gate

Use independent annotators and authorized full sound-on comparisons. For a real candidate, preserve clip and source identities, selected cut, before/after speech continuity, gesture coverage and payoff evidence. Reference-video analysis may later propose explicit editorial hypotheses for comparison. No reference-video learning or neural training has been implemented. Do not construct an owner acceptance shortcut or consolidated update before physical inference, browser acceptance, independent selection and rollback are verified.
