# Post-acceptance feedback correction

The owner reported that the physical workflow passed except the review/revision request. Keep the installed Phase 19 candidate and its backup unchanged until a replacement is verified. The original review rated the clip 2 and asked for stationary captions to follow the speech and for less basic graphics.

This development change recognizes that exact request and bounded paraphrases. Progressive captions reveal only measured words, with future text transparent to preserve layout; untimed phrases retain the phrase fallback and are counted in QC. Existing source-bound translation cards can request a three-stage detailed variant. Other creative redesign requests are explicitly reported as unsupported; no arbitrary graphic or external model is introduced. The mixed request is stored with its clip scope, and preference changes require explicit approval. Existing renders and raw transcript are preserved.

Regression tests cover the original feedback, paraphrases and negation, partial handling, plan preservation, timestamped ASS events and FFmpeg decoding. Real source sound-on and visual validation, CI, browser revision and upgrade acceptance against the installed Phase 19 baseline remain necessary before distribution. Do not claim generalized natural-language editing or professional publication quality.
