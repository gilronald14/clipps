# Phase 13 creative editing checkpoint

This increment preserves the Phase 11 studio and the Phase 12 Windows shortcut. It tightens contextual-opening screening, prefers a payoff connected to the opening subject, and reduces decorative caption emphasis. Untimed partial cues are omitted from the professional burn-in and subtitle export when the surviving words cannot be determined. The transcript stays intact. The render reports these omissions. Feedback also accepts plain-language requests for less caption emphasis or no cutaways. The existing approval rules still govern preference persistence.

## What reaches production

| Editing decision | Production path | Evidence and limits |
| --- | --- | --- |
| Hook, continuity and payoff | `story.py` ranks continuous source passages before the plan, with source timestamps and lexical evidence. | A dependent opening was excluded in the podcast replay. The surviving candidate has a garbled opening. Lexical matching alone cannot validate the story or its wording. |
| Portrait composition | `composition.py` selects a face-safe crop per source shot. It retains a conservative fallback where evidence is insufficient. | Phase 13 kept matched portrait layouts. The matched frames still show blurred padding. A wider view is justified when a tighter frame would risk the speaker or hand movement. |
| Caption timing and typography | `captions_professional.py` builds measured two-line subtitles using source word timings where available. `workspace.py` handles subtitle export. | Numbers and acronyms can receive timed color emphasis. Ordinary long words no longer trigger emphasis. The existing safe placement and 360-pixel review remain in use. |
| Graphics and B-roll | `motion_graphics.py` selects supported comparisons and illustrations. `editorial_assets.py` requires a matched, approved cutaway. | Neither source produced a grounded card or a matching authorized cutaway in this replay. Leave these shots with their original visuals. |
| Music and dialogue | `editorial_assets.py` chooses a matched dialogue bed, ducks it and limits the mix. `workspace.py` applies and measures dialogue normalization. | The sources had no configured approved bed. Dialogue rendered near −16 LUFS. No sound effects were selected or added. |
| Color | The default editorial plan preserves the source. | Both sources and the matched podcast output reported limited-range BT.709. Metadata and sampled luma cannot establish an inaccurate grade, so no automatic correction was applied. |
| Revision and learning | `editorial.py` parses requests and applies the resulting preferences to a revision. The workspace records explicit approval and scope. | The new feedback phrases are covered by regression tests. No model was trained or expanded. |

## Physical Windows

The installed CLIPPS Desktop shortcut targets the preview's installed Python and official launcher on E:. The running installation responded at port 8766. Invoking the shortcut command again exited with code zero, identified the same running instance and left the studio root available. Real-video replays ran locally with offline flags and cached transcripts, using separate project storage. The physical network remained connected, so an adapter-level disconnected production test remains open.

## Review contract

Compare the same source intervals first. Check whether the first sentence names its subject without relying on earlier dialogue. Check whether the answer resolves the premise and whether the audio and subtitle wording agree. Keep useful breathing room for hand movement and natural framing. Record any new treatment's source cue and purpose in the plan. Withhold a graphic, cutaway, bed, sound effect or correction if the evidence is insufficient. Retain unsuccessful variants for comparison. Full playback with sound and independent editorial judgment remain required.

The [render review archive](https://chatgpt.com/library?file_id=libfile_13e45528748481919cfd59d3beff9702&account_id=personal) contains seven full videos, including the excluded Phase 12 opening and the surviving problematic Phase 13 opening. The podcast yielded one of three requested Shorts, and the interview yielded two of two. All three Phase 13 MP4s passed full decode. The matching podcast had eight word accents before and one after. The two matching interview clips went from five to zero and from twelve to one. The three audio-stream hashes matched their earlier counterparts. The timing improvements for untimed trims are regression-tested. These real samples used word-timed captions, and rapid speech remains a readability issue.

The uncached physical Windows replay used the installed E: Whisper weights, offline flags and unreachable proxy settings. It completed transcription, camera analysis and one requested Short in 35.69 seconds. The adapter stayed connected. [Windows and Linux CI](https://github.com/gilronald14/clipps/actions/runs/48202441046) passed on implementation commit `2b794c1`. Windows ran 65 tests and verified the in-place update and browser workflow. The [Windows update ZIP and checksum](https://github.com/gilronald14/clipps/actions/runs/48202441046/artifacts/16237202602) reuse the existing preview environment.
