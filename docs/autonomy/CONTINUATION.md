# Continuation directive implementation record

December 7, 2026. The existing roadmap and release gates remain the working sequence through December 13, Asia/Manila. The master directive expands acceptance as follows.

| Priority | Implemented now | Still needed |
|---|---|---|
| P0 production | Browser-independent automatic run, source-bound checkpoint resume, duplicate handling, controlled cancellation, validated export, traceable edit plan | Normal Windows browser journey, automatic duration, better long-input benchmarking and packaging |
| P0 editing | Standalone speech candidate heuristics, source-preserving cuts, full-frame/split composition, readable caption defaults, final dialogue measurements | Semantic payoff validation, more diverse footage and complete independent viewing/listening |
| P1 lessons and feedback | Runtime catalog with researched guidance and applicable references per plan, per-clip feedback, ratings, timestamp, supported plain-language revisions, approval/rejection and profile-scoped preferences | Inspect/reset/disable preferences UI, feedback categories, additional supported corrections, expanded research and skill verification |
| P1 enhancements | Intent/source slots for optional assets, graphics, music and color | Licensed local asset manifest, semantic asset matching, final mix and source-aware color implementation |
| P2 reference analysis | Reference contract described below | Optional analyzer, review and style profile promotion |

The knowledge catalog distinguishes rules already implemented from proposed guidance. Publication approval requires full video and sound review. Early previews should be checked for session-level coherence, viewer context, readability and dialogue intelligibility. This is especially relevant to multipart questions where a technically valid excerpt might answer only the first part.

Review and revision records keep source job and clip index, feedback ID, correction, technical result and approvals. The original and each revision remain separate files and plans. Selecting the earlier delivery is the current way to use the previous version. Final acceptance also needs the requested playback controls, supported style profiles, repair evidence and E: release installation.

## Reference-video integration contract

Future inputs should identify authorized source, permission basis, media hash and analyzer version. Analysis should emit source-time tracks for shots, caption typography, audio/music events, graphics and color statistics. Store proposed general style observations with source evidence and review status. A future style profile may use reviewed observations as suggestions. Reference footage or assets need separate permissions before any reuse.

## Environment verified on the development PC

Python 3.12.10 and the existing E: FFmpeg build dated 2026-11-19. Observed packages: numpy 2.5.5, opencv-python 5.1.0.95, mediapipe 1.2.3, Pillow 13.0.0, faster-whisper 1.2.1, CTranslate2 4.9.0, sherpa-onnx 2.0.2. This is an observed inventory, not a clean-install lock. Base Whisper was used with cached weights. Existing face assets: blaze_face_full_range.tflite and yunet.onnx. The audit also found seg_pyannote3.onnx and embed_en_campplus.onnx. The tested local app tree and original E: installation remain distinct under managed write permissions.
