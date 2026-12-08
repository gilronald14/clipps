# Phase 10 focused director and Windows preview

The heuristic editor remains the default and requires no model provider. The optional Qwen experiment evaluates one bounded candidate and uses separate fields for editorial judgment, adjacent source evidence, and an offered treatment. It sends the complete candidate dialogue without word timing. The validator checks offered identifiers and independently enforces duration and overlap. A boundary offer requires punctuation, proximity, no removal of dialogue, and matching speaker evidence. Without speaker evidence, the offer stays unavailable. Each request has a finite timeout and output limit. This experiment uses one inference attempt per job.

Job diagnostics record the model tag, token counts, timing, outcome, and a bounded validation code with the offending field or safe numeric identifier when present. They do not retain the raw response. Keep private project files and diagnostics local. The hosted comparison uses the previously authorized public interview and records the model digest and runtime version separately.

The original Phase 9 attempt used 7,568 prompt tokens and took 140.17 seconds of inference. Both replay sets were byte-identical and were produced with degraded camera analysis. Use the current fully provisioned heuristic baseline for the editorial comparison.

## Windows release checkpoint

The Windows CI archive contains tracked preview source and a SHA-256 checksum. Extract it before following the [isolated preview instructions](../../../WINDOWS_PREVIEW.md). The installer accepts a new destination on E: and refuses to overwrite an existing folder. The verifier now opens the offline Whisper and face detector models and performs a local FFmpeg encode.

On the target PC's existing Python environment, OpenCV 5.1.0 and MediaPipe 1.2.3 loaded BlazeFace full-range. An offline-cache replay of the previously authorized second interview completed in 74.23 seconds with two Shorts for a request of three and no camera warning. Both videos passed complete FFmpeg decoding. The source intervals were 98.44–116.84 s and 28.70–72.80 s. This replay used the existing environment. A new E: installation and disconnected browser acceptance on the target PC still require verification.

Music, graphics, B-roll and visual framing remain subject to the existing approved treatments and source evidence. Independent review with sound is required before declaring a professional release. The uncertain transcript values remain unchanged.

## Focused experiment and release decision

The [first focused run](https://github.com/gilronald14/clipps/actions/runs/48039664889) produced three fully provisioned heuristic Shorts, with no camera warning. Qwen processed 310 input tokens and generated 32 tokens in 7.43 s total, of which 1.30 s was loading, 4.57 s prompt processing, and 1.55 s generation. It returned a valid abstention. Since it produced no accepted editorial plans, there is no model render or feedback revision to compare. Keep the experimental model optional and freeze its expansion for the December 13 release. This measures a deliberately narrower one-candidate decision than Phase 9 and does not establish an editorial quality gain.

Phase 9's exact rejection cannot be reconstructed from its retained generic exception. Phase 10 preserves machine-readable failure codes for new validation failures. The 58-test Windows local suite passed, and both local camera-tracked outputs decoded fully. The [Windows preview source ZIP and SHA-256](https://github.com/gilronald14/clipps/actions/runs/48040346237/artifacts/16158812272) are available for the isolated installer. A target-PC `-WhatIf` run verified the installed Python and FFmpeg paths and resolved `E:\CLIPPS-Preview` as the proposed new destination.

The held-out [Orri Vigfusson interview replay](https://github.com/gilronald14/clipps/actions/runs/48040346316/artifacts/16158127762) produced three heuristic Shorts in 92.54 s with camera analysis provisioned. It remains a separate source and an editorial review candidate. There were no model-directed outputs on which to assess model generalization.

The initial clean hosted Windows install exposed two cache-check failures after online preparation. The speaker model's expected size was stale, and the Whisper check used a generic Hugging Face snapshot lookup. The installer now checks the observed model size and uses the same Faster Whisper cache resolver used by the runtime. The target PC's existing offline cache passed this corrected check for all four auxiliary assets and Whisper base.

The [second compact run](https://github.com/gilronald14/clipps/actions/runs/48040346096/artifacts/16159310391) used 318 prompt tokens and returned in 3.70 s. Validation reported `abstention_has_edits`. All three fallback videos had the same SHA-256 hashes and source intervals as their corresponding fully provisioned baseline videos. The focused and held-out workflows are now manual.

The next clean installer attempt identified two observed byte lengths for the same speaker model URL. The verifier accepts only those two sizes and checks whether the model loads with 512 embedding dimensions. The existing target-PC environment passed a local preflight for Whisper, BlazeFace, the speaker model, loopback configuration and an FFmpeg encode.
