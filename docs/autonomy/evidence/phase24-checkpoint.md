# Phase 24 experimental semantic feedback

Development candidate engine `6a40f1ae7aac26a34205242c667e8949567b562f`. It extends the [previous model evidence](feedback-continuation.md) and the verified [active-word renderer](phase23b-handover.md). Phase 22 remains installed and recoverable at `release/phase22-recovery`. PR #3 stays draft on `dev/autonomous-studio`.

## Contract and operational behavior

- `CLIPPS_EXPERIMENTAL_FEEDBACK=1` enables local Phi-4-mini 3.8B Q4_K_M through the fixed loopback Ollama endpoint. Ordinary feedback remains unchanged with the flag unset. The Phi benchmark's `actionable` status alias is normalized to `action`. Unknown fields, unavailable action IDs and conflicts are rejected. The model cannot send FFmpeg commands, URLs, arbitrary values or timeline mutations.
- Workspace derives the offers from the validated plan and measured source word timing. Context includes the current fit and captions and applicable approved preferences. Inference runs before acquiring the workspace lock. The bounded interpreter transmits only to the fixed localhost service. Staging the model requires internet once. Feedback inference and rendering use local resources thereafter.
- The server records unconfirmed proposals separately from applied edits. The browser shows their labels in a simple confirmation. The job API rejects a pending proposal without explicit confirmation; rendering uses server-recorded changes. Render approval is a separate step and remains the only path to persistent personalization.
- `CLIPPS_EXPERIMENTAL_FEEDBACK_AUTO=1` additionally permits an automatic revision for a capability-eligible active-word-only action when a second intent check agrees. This is a separate prompt using the same model, with correlated error risk. A negative or malformed vote requires confirmation. Treat the automatic flag as a test switch only. No calibrated independent model or reliability claim is supported.
- Missing timing, a missing plan, rejected output and ambiguous feedback have no render authorization. No new runtime Python dependency was added. The updater allowlists the one new module and the rollback test removes it only if absent from the old installation.

## Reproducing without touching the installed copy

Use a separate checkout, Python environment or the already-authorized dependencies read-only, add an isolated `CLIPPS_PROJECTS` root, choose a separate loopback port, and use the project Windows guide. Keep the installation at `E:\CLIPPS-Preview` out of the update destination. A standalone Ollama installation may cache the model on E: using `OLLAMA_MODELS`. Prepare `ollama pull phi4-mini:3.8b-q4_K_M` while online. Then run the development server with the experimental flag and a local Ollama listener. Keep automatic mode disabled except for controlled tests.

Run `python -m unittest discover -s tests -v`. The [hosted Windows/Linux workflow](https://github.com/gilronald14/clipps/actions/runs/49089107010) checks the exact Phase 22 update and rollback and preservation of protected files. The [browser workflow](https://github.com/gilronald14/clipps/actions/runs/49089106969) tests the ordinary Studio feedback form, original preservation, audio-stream hash, approved carry-forward, and unseen phone readability feedback on a second licensed interview. It does not inject a structured action.

Physical-PC model speed, memory, independent semantic evaluation, licensing and full sound-on review remain release gates. No owner update is approved.
