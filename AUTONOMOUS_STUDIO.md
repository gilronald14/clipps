# Automatic production preview

Open the editing studio, import a recording, choose the clip count and press **Start**. Offline smart uses cached local speech models. Pure offline remains available for audio and motion analysis. Keep the local server running while the job works. Close and reopen the tab whenever needed.

After interruption, reopen the project and select **Resume** in Jobs. Resume checks source identity and project revision. It reuses a compatible editorial plan and complete clip bundles with matching hashes. If the source or edits changed, start a new job. Cancellation stops the active job. Each automatic delivery with an external destination uses a separate CLIPPS folder.

Open **Give feedback or revise** under a finished clip to leave a rating or note. Requests such as “captions are too large,” “use the full frame” and “plain captions” become structured edits. A revision reuses the original clip's source, story, transcript and timing. CLIPPS saves it as a separate delivery. On approval, **Remember these choices for this project** saves supported edits as preferences for the same content profile. Other notes remain in its feedback record.

To keep new project data on E:, set `CLIPPS_PROJECTS` to the intended project directory before launching. The default still uses the installation's existing projects directory. Continue using E: for the app installation and keep the current model cache configuration.

## Editorial lesson registry

| Lesson | Implementation | Evidence and scope |
|---|---|---|
| Keep the premise and payoff within the clip | `editorial.speech_candidates` proposes complete sentence ranges, gives preference to substantial opening questions and rejects recognized teaser language | Candidate heuristic and regression fixture. The meaning gate remains open for varied sources. |
| Keep speech edges intact | `editorial.plan` expands around intersected speech cues within duration constraints and retains source sequence | Rendered interview samples and plan evidence. Cue timing is an approximation. |
| Keep subjects visible | `editorial.plan` uses full-frame blur when speaker identity is uncertain and allows a stable two-shot | Sampled video frames. Full playback and multicamera corpus review pending. |
| Use legible, restrained captions | `editorial.plan` uses plain high-contrast captions and scales typography by output resolution. Optional word emphasis requires word timing. | Earlier sampled frames prompted the size adjustment. |
| Mix for intelligible speech | `workspace.render` normalizes dialogue and `finish_auto` measures the final file | FFmpeg loudness/true peak recorded beside real outputs. |
| Use decoration only with an editorial purpose | The plan records omissions for added music, B-roll and graphics and preserves source color | Purpose rules and evidence slots exist. Asset selection, music mixing and color correction require implementation and review. |

The preview uses transcript and signal heuristics. Professional-quality approval requires independent review of complete rendered video and sound. Hermes and ChatGPT are optional.
