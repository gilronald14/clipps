# Phase 4 editorial refinement

December 8, 2026, Asia/Manila. Draft PR #3. December 13 remains the release target.

| Treatment | Activation and evidence | Composition, timing and fallback |
|---|---|---|
| Historical price comparison | Two specifically named products and explicit historical prices. Quest uses timed cues binding each spoken price to its product. A generic rule handles explicit “At launch” and “Last year” price sentences. Ambiguous, conflicting or speculative prices are omitted. | Separate stacked rows in a temporary portrait panel, timed to the second price. Typography at 360 px wide is approximately 20 px for the 1080p price lines and 14 px for the historical label. Fade in and out. Speaker remains visible. Other shots retain their base composition. |
| Recorded restart | Known spoken restart wording plus an exact ASR word timestamp for the named subject, with the named new product and duration preserved. An unknown token, no times, or an undersized result leaves the original in-point. | No generated speech, reordered dialogue or change to the original ending. |
| Demo anecdote | A named first-person demo near the opening, with a later explicit virtual action and outcome. The skipped text must not contain detected substantive questions or qualifier markers. | Move the in-point to the demo. Preserve the original ending. When drop, virtual table and shatter cues align, a small original vector diagram and text timeline, labeled as illustration, visualize the incident. If the action evidence is absent, use the speaker as usual. |
| Wide-shot panel | An annotated wide, blurred source shot overlaps an active panel. | During this overlap, recover the complete sharp center image and show it below the graphic with a neutral background. Preserve both speakers and avoid doubling the blurred frame. Other panel shots preserve their subject composition; outside the event continue with the original shot. |

These are supported techniques, not a completed creative template catalog. Existing per-clip “no graphics” feedback removes the panel and illustration together. No production preference was approved. No additional soundtrack was selected as the default, and complete listening review of the Phase 3 mix remains open.

## Held-out semantic experiment

A separate reviewer labeled five candidates from two windows in the second recording, before seeing reranker output. The reranker references only the first interview for this fold. Over two and three candidates respectively the rankings stayed the same (nDCG@5 1.0 for both systems in each group). Only one example contains an applicable question, labeled partially answered. This cannot establish an answer-completeness result or cross-source improvement. Peak process RAM 41.5–41.6 MiB, fit 170–264 ms, on NumPy CPU. The heuristic remains default. No pretrained weight inference was attempted for this increment.

## Windows installation

See WINDOWS_PREVIEW.md. Stage-only installation was tested in a fresh scratch directory, and the installer rejected an existing destination. The original E: installation was left intact. Fresh dependency and Whisper-model preparation and a manual disconnected browser import→clip count→Start→play test remain open; no wheelhouse was present. Existing HTTP regression continues to verify request-to-delivery on hosted runners.

Full independent playback and sound approval, additional independently labeled question cases, more portable visual templates, and broad graphics collision detection remain required. Preserve draft status.
