# CLIPPS autonomy audit — December 7, 2026

## Outcome
Preserve the application. Build podcast/interview autonomy on the existing persistent workspace and retain the legacy renderer through adapters. Current capabilities are substantial, but neither pipeline demonstrates professional autonomous editorial judgment. This is an audit and implementation plan, not an implementation release.

## Provenance and method
- GitHub main examined at 131519d2eeaafaf8a3d77e76de6f539851acb8f9.
- Local installation examined read-only: E:/Download/clipps-offline-clipping-studio/clipps-offline-clipping-studio.
- Isolated source copies were used for execution. Production projects/uploads/source media were not changed.
- Compared Git blob hashes of local files with the GitHub tree. Numerous substantive differences exist; do not replace local code with main.
- Local-only additions include offline_scan.py, composition.py, speech_chunks.py, OFFLINE_STUDIO.md, extra tests and a regression workflow. Shared changed files include workspace.py, editor.html, webapp.py, make_shorts.py, shortsmith.py and transcription/setup code. Full comparison is in evidence.
- Two specialized read-only audits covered editorial decisions and architecture. These are code audits, not independent editorial evaluation of complete videos.
- Native shell DNS prevented git clone; connected GitHub reads supplied the remote text snapshot. Source text matched Git hashes allowing terminal-newline normalization before tests; test-generated verification fixtures are not immutable source.
- Writes to E: and C:/workspace are unavailable in this managed session. Scratch execution therefore used the authorized current workspace. No new software/model installation occurred. Existing E: Python and FFmpeg were reused. Later development must keep installs/models/data on E: when execution permissions permit.

## Fresh baseline
| Check | Result |
|---|---|
| GitHub snapshot unittest discovery | 12 passed, 1 error; 13 total, 6.173 seconds |
| Local source unittest discovery | 25 passed, 1 error; 26 total, 12.498 seconds |
| Remaining error in both | HTTP integration cannot connect to loopback: WinError 10013 |
| Initial local run | 10 passed, 16 errors; 15 atomic-replace errors caused by sandbox TEMP mapping, plus loopback denial |
| Repeat with TEMP/TMP in workspace | Atomic-replace errors disappear without source changes; only loopback denial remains |
| Python compileall, local source | Passed |
| editor.html and webui.html JavaScript syntax | Passed node --check |
| doctor with existing copied model files | Reports READY; required libraries and face/diarization files present |
| Model inference | Not exercised; doctor CUDA capability is not successful Whisper inference |
| Existing real rendered sample | 01_HYPE_TEST.mp4: 12.033333 s, 720x1280, H.264/AAC, 1,993,816 bytes; full decode passed |

Tests include actual synthetic caption/crop/EDL, silent portrait, audio waveform and follow/stack/webcam exports. These establish technical behavior only. The HTTP test is unresolved, not skipped or counted as passing. No full GUI journey, clean installation, hour-long benchmark or independent editorial quality evaluation was completed.

The model-less isolated copy initially failed doctor for absent face assets. Existing assets in the E: installation were then copied into the isolated audit copy; the fresh doctor passed. This is not evidence that a newly installed user environment or Whisper weights are ready.

## Existing real-output inspection
The existing sample sidecar identifies source seconds 8–20 of the Zuckerberg recording and has suggestion=null. Sampled frames at 0 and 5 seconds were visually inspected. At 0, the vertical crop displays the table/microphones with speakers outside the frame; at 5, a speaker is visible. Captions appear over both. This is a specific framing concern and shows why decode checks are insufficient. No complete motion/audio review or independent rating occurred. Blank cells in the generated contact sheet are unused tile slots, not detected black frames in the source. The sample is historical output, not a newly generated autonomous semantic edit.

## Architecture
| Path | Existing behavior | Limitation |
|---|---|---|
| make_shorts → highlights_heuristic / highlights_llm → shortsmith | Transcript ranker, boundary refinement, face tracking, word captions, overlays/SFX | Separate legacy job state, some decorative motion and source-specific assumptions |
| workspace.worker → offline_scan.rank → composition → workspace.render | Persistent EDL, bounded signal analysis, editable project, layouts, validation | Signal/punctuation ranking does not establish hook/setup/payoff; simpler editorial plan |
| editor find/export | Browser queues export after completed scan | Continuation lives in JS pendingAuto; closing/reloading tab can stop the pipeline |

### Preserve
Atomic JSON writes, revision conflict checks, schema migration, source identity, caption remapping through ordered EDL, manual edits, rescans that preserve edits, cancellation, interrupted-job marking, previews/proxies/waveforms, offline signal mode, local transcription interface, optional OpenAI-compatible ranking, face/layout components, validated exports and sidecars.

### Prioritized findings
1. P0: Durable automatic orchestration is missing. editor.html pendingAuto/poll owns scan-to-export continuation; workspace.start has no composite autonomous action.
2. P0: Repeated auto runs can select unrelated existing suggestions. Browser fallback selects prior suggestions without using pendingAuto.profile.
3. P1: No common versioned editorial plan. Ranking, captions, framing and audio targets diverge between render paths.
4. P1: Selection is principally interval scoring. Energy, lexical patterns, motion and punctuation cannot reliably establish standalone meaning, necessary context or payoff. LLM interval output is also insufficient evidence by itself.
5. P1: Caption literal escaping needs correction. workspace.render brace replacements are ineffective; backslash/ASS overrides need literal-text regression and actual render inspection.
6. P1: worker.run overwrites process.log for every subprocess; earlier diagnostics vanish. Keep per-stage commands, versions, times, metrics and stderr.
7. P1: MP4 and subtitle/JSON sidecars plus external destination copies are not atomically published as one validated deliverable bundle.
8. P1: requirements are unpinned; setup checks import presence rather than reproducible compatible versions. No clean-install smart-inference manifest.
9. P1: E: policy is inconsistent. Project/upload/work folders are app-relative; Whisper model preparation may use a default C: cache.
10. P2: recover marks interruption, but cannot resume verified stages; retaining only 30 job records does not reclaim orphan job folders.
11. P2: Startup remains manual-editor oriented; advanced controls should remain available behind the simple import/count/Start/results flow.

## Professional editing gap analysis
| Area | Foundation | Needed decision behavior |
|---|---|---|
| Story/hook | Transcript windows, lexical ranking, optional LLM prompt | Evidence-linked hook/setup/payoff; preserve qualifiers and question context; reject incomplete stories |
| Retention/cuts | Silence/sentence snapping, EDL | Remove only justified dead time; protect breaths, consonants, emotional pauses and meaning |
| Composition | Smoothed faces, scene cuts, follow/stack | Shot awareness; off-screen/overlap fallback; verify subject visibility; no assumed voice/face identity |
| Typography/captions | ASS and word timing, phrase grouping | Measured legibility, safe margins, restrained hierarchy, true timing and literal escaping |
| Motion graphics | Keyword/brand/number graphics | Explain relevance and avoid random cycling/emphasis |
| B-roll | Local artwork/overlay assets | Optional semantic asset selection with provenance, suitability and no misleading illustrative claims |
| Music/sound | Procedural SFX and loudness tools | Optional licensed local music, mood/beat intent, dialogue ducking, restrained effects and final mix measurements |
| Audio engineering | Whole-program normalization | Diagnose noise/clipping; conservative EQ/denoise; final loudness/true peak after all mixing |
| Color | Render/filter foundation | Source-aware correction and shot consistency; preserve good existing grades; no blanket LUT |
| QC | Probe/full decode | Meaning, caption/face visibility, sync, final sound and independent full-video review |

Legacy motion_scale alternating pushes and stress_peaks RMS emphasis, plus workspace hype_events color rotation, are not semantic editorial evidence. SpeakerTracker turn switching lacks verified voice-to-face correspondence. Specific-source constants need corpus validation.

## Research status
Initial verified reference seeds, accessed December 7:
- FFmpeg filters: https://ffmpeg.org/ffmpeg-filters.html — implementation reference for loudness, mixing, captions and image filters.
- faster-whisper upstream: https://github.com/SYSTRAN/faster-whisper — transcription and deployment reference; benchmark upstream claims separately on this PC.
- YouTube creator interview: https://blog.youtube/creator-and-artist-stories/youtube-shorts-deep-dive/ — hook and mini-story practice from a creator discussion, not universal causal retention evidence.

This is not comprehensive editing research. Audit unverified retention statistics in legacy comments before turning them into lessons. Each lesson needs its source, scope, counterexample, implementation rule and rendered evaluation evidence.
