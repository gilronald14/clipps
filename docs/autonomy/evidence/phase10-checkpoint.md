# Phase 10 focused director and Windows preview

The heuristic editor remains the default and requires no model provider. The optional Qwen experiment evaluates one bounded candidate and uses separate fields for editorial judgment, adjacent source evidence, and an offered treatment. It sends the complete candidate dialogue without word timing. The validator checks offered identifiers and independently enforces duration and overlap. A boundary offer requires punctuation, proximity, no removal of dialogue, and matching speaker evidence. Without speaker evidence, the offer stays unavailable. Each request has a finite timeout and output limit. This experiment uses one inference attempt per job.

Job diagnostics record the model tag, token counts, timing, outcome, and a bounded validation code with the offending field or safe numeric identifier when present. They do not retain the raw response. Keep private project files and diagnostics local. The hosted comparison uses the previously authorized public interview and records the model digest and runtime version separately.

The original Phase 9 attempt used 7,568 prompt tokens and took 140.17 seconds of inference. Both replay sets were byte-identical and were produced with degraded camera analysis. Use the current fully provisioned heuristic baseline for the editorial comparison.

## Windows release checkpoint

The Windows CI archive contains tracked preview source and a SHA-256 checksum. Extract it before following the [isolated preview instructions](../../../WINDOWS_PREVIEW.md). The installer accepts a new destination on E: and refuses to overwrite an existing folder. The verifier now opens the offline Whisper and face detector models and performs a local FFmpeg encode.

On the target PC's existing Python environment, OpenCV 5.1.0 and MediaPipe 1.2.3 loaded BlazeFace full-range. An offline-cache replay of the previously authorized second interview completed in 74.23 seconds with two Shorts for a request of three and no camera warning. Both videos passed complete FFmpeg decoding. The source intervals were 98.44–116.84 s and 28.70–72.80 s. This replay used the existing environment. A new E: installation and disconnected browser acceptance on the target PC still require verification.

Music, graphics, B-roll and visual framing remain subject to the existing approved treatments and source evidence. Independent review with sound is required before declaring a professional release. The uncertain transcript values remain unchanged.
