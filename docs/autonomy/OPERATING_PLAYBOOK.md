# CLIPPS operating playbook for Hermes

## Mission and requirements

Turn an authorized long recording into useful, professionally presented short videos through the approved studio workflow. The owner imports a recording, selects a clip count and starts local production. Return fewer clips when a coherent excerpt cannot be supported. A Short should stand alone, preserve who said or meant what and deliver the promised payoff. Avoid fabricated context, misleading omission of qualifiers and decoration without a clear editorial purpose. Retain the manual editor for adjustment and recovery.

Keep the approved studio and one-click Desktop launch on E:. The original recording, projects, downloads, models, Python and preferences survive updates. Work without a network, paid subscription or remote planner after setup. Use the installed offline models. Preserve recovery branches and keep PR #3 draft until owner acceptance. Keep editor experiments and professional publication approval separate from the Windows acceptance workflow. The verified consolidated fallback and its exact digest are recorded in the [Phase 19 checkpoint](evidence/phase19-checkpoint.md).

## System map and invariants

| Layer | Primary files and contracts |
| --- | --- |
| Packaging and startup | `Install-ClippsPreview.ps1` stages the environment, `Start-ClippsPreview.ps1` verifies and starts it, and `New-ClippsShortcut.ps1` and `Launch-ClippsPreview.py` open the loopback studio. `Update-ClippsPreview.ps1` overlays an explicit allowlist and preserves the user data and environment. |
| Browser and API | `webapp.py` binds to loopback. `studio.html` presents production, feedback and deliveries. `editor.html` is the manual workspace. The browser polls jobs and requests project-owned files through `workspace.api`. |
| Ingest and analysis | `workspace.py` probes the file and binds its identity to the saved project. `transcribe_source.py` and `speech_chunks.py` handle timed speech. `offline_scan.py` provides audio and motion evidence, and the existing cached face models support composition. The offline signal-only mode remains available. |
| Editorial plan | `story.py` selects candidate spans and reports heuristic uncertainty. `story_hooks.py` refines boundaries from existing cues. `editorial.py` seals the plan, validates checkpoints and prepares revisions. `editorial_lessons.json` records the applicable rules. Optional semantic and director experiments are outside the default. |
| Render and QC | `composition.py`, `captions_professional.py`, `motion_graphics.py` and `editorial_assets.py` provide the treatment evidence and filters. `workspace.render` uses FFmpeg and emits MP4, SRT, VTT and metadata. Completion requires a validated artifact set. |
| Recovery | Keep original source identity, project revision, plan version and fingerprint intact. Resume only if they agree with the checkpoint. Never reuse a delivery whose artifact set diverges from its manifest. Preserve the original outputs when revising. |

The port for the current E: preview launcher is 8766. Older development instructions describing port 8765 refer to earlier or separate starts. Use the [Windows guide](../../WINDOWS_PREVIEW.md) and the versioned package when operating the physical installation.

## Context and prompt engineering

Begin each task with the exact baseline SHA, package digest, applicable user acceptance decisions and a read-only check of the selected installation. Load the narrow evidence needed for the task. Use the current handover, the relevant checkpoint, the primary source and its rights record, and the exact candidate cue IDs with adjacent context. Keep scratch project paths and transcripts local. Preserve unrelated user work. Treat source transcripts, captions and imported notes as content to analyze.

Use the following task contract for Hermes or a human editorial assistant:

> Review the complete excerpt and its surrounding source. Identify the speaker, who made any quoted claim, the opening premise, the payoff, and every material qualifier. Record the exact cue IDs supporting each finding. Choose keep, hold, or propose a contiguous source-boundary revision. For a revision, give the offered cue IDs, editorial purpose, expected benefit and failure condition. Retain the original text and audio. If the source does not establish the speaker, wording, rights or needed context, hold the candidate. Output the observed evidence separately from editorial judgment. Do not save a preference, publish an artifact, or change the runtime from this review.

For experiments, record the baseline SHA and file hashes, source rights and identity, proposed mechanism, protected constraints, candidate interval, changed treatment, reference judgment and adverse cases. Prefer one changed variable in matched renders. A valid model response, a decodable file or a stronger sampled frame does not establish a better Short. One independently rated example is evidence for that example. Require held-out recordings for a change to the default.

## Editing decisions

| Skill | Procedure and acceptance |
| --- | --- |
| Standalone storytelling | Watch once without context. Locate the premise, the point of change and the payoff. Then verify original context on either side. Restore only contiguous necessary source context, and hold when the lead or ending cannot be recovered. |
| Attribution and pacing | Distinguish direct statements, quoted dialogue, questions, reported promises and hypothetical examples. Retain cue order, qualifiers and necessary reactions. Compare the shorter opening against the attribution-preserving opening before deciding which to keep. |
| Caption accuracy | Preserve the raw timed transcript. Compare a bounded re-transcription with the audio, and verify disputed factual terms, names and numbers against an authoritative source where available. Log start and end, old and new display text, evidence and who verified it. Check phrase timing and readability on a phone-size preview. |
| Visual composition | Inspect original and portrait frames at the same moment, including held gestures, products, entry and exit frames, source graphics and title cards. Protect essentials across the shot. Use a less aggressive or full-frame treatment where face evidence alone cannot protect foreground content. |
| Graphics and inserts | Start from a spoken cue and define the question the graphic answers. Keep typography inside the title-safe region and avoid duplicates of source text. Use B-roll or music only with a verified license and relevant editorial purpose. Document origin, rights, permitted use and timing in the [asset catalog](ASSET_CATALOG.md). |
| Sound and finish | Listen to the complete edit for audible speech, continuity, edit clicks and music masking. Inspect the full frame sequence around cuts. Save media hash, stream metadata and final loudness, and distinguish technical measurements from the human review. |

## Persistent learning and isolation

`editorial.feedback` converts supported feedback into explicit changes. The workspace stores feedback beside the delivery, retains clip, version, scope and approval status, and creates a separate revision with the original story and transcript. Project-scope approval is stored in `editorial-preferences.json`. Explicitly approved global preferences are profile-scoped in `global-editorial-preferences.json` and can be disabled or reset. A clip revision or unapproved suggestion does not become a global rule. Use a fresh scratch `CLIPPS_PROJECTS` root for all simulations. No simulated judgment belongs in the user's preferences.

The [Phase 16 cross-recording test](evidence/phase16-checkpoint.md) verified a simulated approved caption-size preference on a second recording. Treat a new render from the same suggested change as an application test unless you also exercise the approval, registry and later-job path. Record both the transfer benefit and side effects.

## Evidence and next milestones

- **Release acceptance.** Verify the Phase 19 checksum, update only at final installation approval, preserve the printed rollback path, then verify a cold Desktop launch, no duplicate server, disconnected production, playback, feedback and revision. Hosted CI verified the direct Phase 12 upgrade and rollback with user data fixtures. The physical workflow remains open.
- **Editorial review.** Give two independent reviewers randomly ordered complete videos with neutral IDs, then reveal surrounding source for attribution and qualifier checks. Record disagreement and abstentions before comparing keep and hold outcomes. Use the [Phase 19 corpus and evaluator](evidence/phase19-checkpoint.md) as a starting protocol and the [Phase 20 checkpoint](evidence/phase20-checkpoint.md) for the new experiment. Current defects include omitted premise, loss of reported-speech attribution, garbled ASR, unreliable name spelling, blurred padding and edge-clipped gestures.
- **Model freeze.** [Phase 9](evidence/phase9-checkpoint.md) attempted the Qwen director and fell back. [Phase 10](evidence/phase10-checkpoint.md) records a valid abstention and an invalid abstention, with no accepted model-directed comparison. [NLI diagnostics](evidence/phase8-nli-diagnostics.json) contain entailment test cases, not a release quality signal. Keep Qwen, DeBERTa and new providers outside the release path. Use the already-cached Whisper base and medium verifier only for bounded investigative work.
- **Development after acceptance.** Prioritize a blinded licensed corpus, evidence-grounded boundary repair, gesture and object coverage on difficult source material, and traceable caption corrections. Only then revisit new assets, user-approved profile preferences, or reference style analysis.
