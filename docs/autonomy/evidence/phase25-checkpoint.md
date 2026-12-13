# Phase 25 semantic reliability checkpoint

Started at `6c8491377d5a0a6feb775e496e54fd555bdfdead` on `research/phase23-semantic-feedback`. See [Phase 24 and previous continuation](phase24-checkpoint.md). Leave Phase 22 at `E:\CLIPPS-Preview` unchanged, retain `release/phase22-recovery` and keep PR #3 draft.

## Failure evidence and change

The [traced ordinary browser run](https://github.com/gilronald14/clipps/actions/runs/49095326031/artifacts/16668920434) saved the complete offers, parsed model response, choices, validation result, browser status and screenshot for the unseen request. The first response was A+B (active word and progressive reveal), even though the user requested larger letters. The old review saw only A/B and proposed B. The browser correctly rejected it rather than rendering the wrong change.

A bounded caption outcome review now reconsiders the original feedback without the conflicting shortlist. It can choose size, timing, static presentation or no supported outcome; it must map back into a currently offered edit and always requires confirmation. No owner wording or keyword rules were added. Tracing is disabled by default and intended for authorized test material because its evidence includes private feedback when enabled. The prior independently tested DeBERTa screen had insufficient coverage and one wrong probe action; no verifier is qualified for automatic treatment. The hosted browser run keeps the automatic flag off.

## Offline runtimes

`CLIPPS_FEEDBACK_BACKEND=llama.cpp` uses the OpenAI-compatible llama-server endpoint at 127.0.0.1:8080. Ollama remains the development default. Both use the same Phi Q4_K_M weights and the same closed action validator. Start a separately staged llama-server with `-m PATH_TO_PHI_Q4_K_M_GGUF --alias clipps-feedback --host 127.0.0.1 --port 8080 -c 1024`. Use CPU initially; validate GPU offload only in an isolated physical test. No paid service or Hermes connection is required. See [llama-server documentation](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md).

The [hosted same-weight comparison](https://github.com/gilronald14/clipps/actions/runs/49095518476/artifacts/16668796863) used the prior renderer-independent capability fixture, including negation, multiple clauses, graphics, framing, audio, and unsupported pacing and story changes. That pre-outcome-review run scored 3/15 exact on both runtimes. llama.cpp produced 10 wrong actions, 2 no-action results, and an 8.18 s median. Ollama produced 12 wrong actions, no abstentions, and a 13.20 s median. These small CPU fixture probes establish compatibility and unacceptable breadth, not readiness or target-PC performance.

## Target-PC measurements

The Windows shell succeeded. Observed Ryzen 5 3600 and GTX 1660 SUPER, 6144 MiB, driver 621.47. GPU baseline use varied from 1631 to 2560 MiB while sampled. No cached Phi weights, Ollama, or llama-server were found in the checked locations. No model or runtime was installed into the owner's environment. Semantic startup, inference, RAM/VRAM and full revision time on this PC remain unmeasured.

`tools/phase25-transcribe-benchmark.py` reads an existing licensed clip and cached Whisper snapshot. The Ryzen used Whisper base int8 with four CPU threads. A 21.248 s clip produced 57 word timestamps on both passes (1.871 s and 1.793 s). Model load was 0.642 s, FFmpeg audio decode 0.222 s and peak working set 315.6 MiB. Source SHA-256 `15ff5f9cb43f221ea2154b3335a3d5f3c03284e67eccf5c43dc3439ed0bacffa`. The benchmark uses FFmpeg PCM because a direct faster-whisper/PyAV decode attempt failed on the installed dependency combination. This is a transcription component measurement.

## Release gates

Continue with independent intent annotation and verification on licensed clips, dedicated target-PC CPU/GPU measurements in an isolated checkout, full sound-on video review, and fresh staged update/rollback evidence. Preserve the installed app. Do not promote either backend or provide an owner update on model compatibility alone.

## Verified browser result

- The [passing browser run](https://github.com/gilronald14/clipps/actions/runs/49096134057/artifacts/16668602691) on `b1d94dfa991a0d256219d8f87cceb33c9ab0302b` used ordinary text entry and real local inference. The original report produced 80 measured highlights, zero estimated timings, at most two lines, and finished the revision in 56.48 seconds hosted wall time. It preserved the original byte-for-byte and matched the audio stream and source interval. Declared approval carried the treatment into a new licensed recording, with restart, reset and restore verified.
- The previously failing phone-readability request proposed only larger captions and rendered after confirmation. The test verified larger measured font size, successful full decode, and identical audio to the second interview baseline. The four videos, captured response, browser screenshot and QC are included. This verifies the caption outcome, not cross-domain release readiness.
- [93 Windows and Linux regressions](https://github.com/gilronald14/clipps/actions/runs/49096134075) passed. [Direct Phase 22 update and rollback](https://github.com/gilronald14/clipps/actions/runs/49096134075/artifacts/16668118824) passed on the isolated hosted Windows installation. No release package has been issued. The broader cross-domain probe predates the caption fix and is not a current release qualification. Independent sound-on evaluation and physical Phi operation remain open.
