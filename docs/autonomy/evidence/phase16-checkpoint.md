# Phase 16 release candidate checkpoint

The approved UI and installed preview were preserved. No interim release was requested. This consolidated work remains on draft PR #3.

## Editorial comparison

The translation Short restores the adjacent cue that names automatic real-time translation before the analogy. The source interval changed from 1483.70–1507.00 s to 1479.68–1507.00 s. The ending remains unchanged. The rule requires a complete named cue, a matching analogy, a short measured gap and enough time under the existing maximum duration. The plan retains both source cue IDs. The Phase 15 speech-flow panel is still selected and follows its spoken evidence after the start changes.

Targeted separate base and medium Whisper passes recovered the topic and analogy. Overall agreement was 0.936, with differences in filler and other nearby words. The original transcript was preserved. This confirms model agreement on the topic, which is weaker than human verification of the exact words.

The avatar discussion still has a weak opening. Retain it as an unresolved editorial example. This phase has no new eligible approved B-roll, soundtrack or sound design for these excerpts. Full playback with sound and independent editorial quality approval remain open.

The [full review archive](https://chatgpt.com/library?file_id=libfile_b0bd6737d8408191aea113183da50496&account_id=personal) contains the Phase 15 version, the new opening, the unchanged avatar output and two preference-test renders. All five files decoded in full. The revised translation clip measured −16.01 LUFS, and the avatar MP4 was byte-identical to Phase 15.

An isolated test revised the translation clip using “Captions are too large.” Simulated approval saved an interview preference in the scratch registry. A separate authorized recording rendered with the resulting 52 px caption setting. This verifies preference application across sources, with the aesthetic choice still subject to user approval. The user's installation and preference registry were left unchanged.

## Release procedure

Use the source ZIP with its SHA-256 checksum from the implementation CI run. Follow the [Windows guide](../../../WINDOWS_PREVIEW.md) for the direct update, physical acceptance and tested rollback procedure. Preserve project data and the existing Python and model caches. Finish the disconnected test on the real PC before final acceptance. Keep the experimental models frozen. See the [Hermes handover](../HERMES_HANDOVER.md).

[Windows and Linux CI](https://github.com/gilronald14/clipps/actions/runs/48505403492) passed implementation commit `4179d7c`. Windows ran 67 tests. The isolated direct Phase 12 upgrade and rollback both passed. The gate checked the saved project and source, preferences, settings, Desktop link, Whisper and detector bytes, Python and dependency inventory. The [post-update browser evidence](https://github.com/gilronald14/clipps/actions/runs/48505403492/artifacts/16384500220) and [single consolidated candidate with SHA-256](https://github.com/gilronald14/clipps/actions/runs/48505403492/artifacts/16382942314) are staged. Physical disconnected use and independent editorial approval remain open. The licensed held-out workflow produced three complete Shorts in a separate acceptance run.
