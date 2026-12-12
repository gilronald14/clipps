# Phase 19 editorial validation and release stabilization

The [Phase 18 recovery branch](https://github.com/gilronald14/clipps/tree/release/phase18-recovery) points to `d5721f3`. Phase 19 leaves the Phase 18 runtime and updater in place. The physical preview was untouched. PR #3 remains draft.

## Release evidence

The [versioned Windows package](https://github.com/gilronald14/clipps/actions/runs/48562977503/artifacts/16413767015) contains inner archive `CLIPPS-Windows-Preview-f81169d458fc.zip`. Its verified SHA-256 is `c89cbcc04032b65944f55f4a81667514e8196e1149a571d800470012c57d1564`. A local comparison of the downloaded Phase 18 and Phase 19 inner ZIPs verified that application and updater file hashes match. The changes are the documentation and offline evaluator.

Both licensed interview workflows ran successfully again and preserved [the Boyle renders](https://github.com/gilronald14/clipps/actions/runs/48562977442/artifacts/16414615678) and [the Vigfusson renders](https://github.com/gilronald14/clipps/actions/runs/48562977452/artifacts/16412528912). The [Windows guide](../../../WINDOWS_PREVIEW.md) covers the checksum, cold Desktop launch, disconnected production, feedback and revision, and rollback.

Windows passed 71 regressions, a fresh browser workflow and a direct Phase 12 upgrade through Windows PowerShell 5.1. The cumulative test checked the existing project, source media, settings, preferences, speech and face models, Python, dependency inventory and Desktop shortcut, ran the browser workflow and verified rollback. Linux regressions also passed. See the [installed browser evidence](https://github.com/gilronald14/clipps/actions/runs/48562977503/artifacts/16413741588). Final physical-PC acceptance remains outstanding.

## Passage corpus

The [corpus](phase19-corpus.json) contains nine complete baseline excerpts across the private gaming podcast and the licensed Mark Boyle and Orri Vigfusson interviews. It records the source interval, ratings across nine dimensions and the evidence for each retain or hold decision. The owner independently identified the gaming examples' context, attribution and gesture issues. The other decisions are a separate desk review of complete caption tracks and sampled frames. The study has no second independent rater for the two licensed interviews and no full independent listening. All three recordings were previously available for development.

The [comparison](phase19-cohesion-results.json) tests an offline screen requiring topic links from the opening to the middle and the middle to the close. The baseline emitted all nine excerpts. The screen retained both tentative keeps and held two of the seven problematic passages. It still passed five problematic passages, including the reported-speech risk. Keep the screen outside production. These counts describe the small set of emitted clips and cannot estimate generalization or the rate of missing good passages.

## Rendered context trials

The [private review archive](https://chatgpt.com/library?file_id=libfile_8eb6d9baa3308191b9635ec2e77b6337&account_id=personal) retains all nine baseline MP4s and both trial MP4s, with sample frames, license attribution, hashes and FFmpeg measurements. All eleven files completed strict video and audio decoding. Integrated loudness ranged from −16.1 to −15.8 LUFS. Full independent listening remains open.

- Restoring source 3.62–44.26 s on the overtime example establishes Rockstar and the managers' scenario before the apparent instruction. The passage now has a slower lead-in that still refers backward. Hold it as an attribution experiment.
- A 6.24 s trim of the licensed Boyle render starts immediately before his stated commitment, preserves his struggle and decision to continue, and is a tentative improvement. This is a secondary encode of the earlier render. Treat its source-relative offset as approximate and restore exact boundaries from the original source for any production implementation.
- The paid-time-off passage remains held. Its opening depends on a prior list and an adjacent lead-in still depends on unnamed referents. Do not fill an editorial quota with that passage.
- The Vigfusson narration has the clearest observed arc among the licensed selections. The source credit provides name-spelling evidence. Keep the original ASR record and verify the exact caption occurrence against speech before applying a display correction. Five-second frame sampling across the trial edits shows that Boyle's clip still has substantial blur, while wider gestures in the overtime trial reach the edges. No suitable licensed additions were selected.

## Reproduction and next work

Arrange the retained `01_highlight.srt` through `03_highlight.srt` tracks from each cited artifact under `game/`, `boyle/` and `vigfusson/` in a scratch directory. Use the retained production recordings. Run:

```powershell
python tools/evaluate_editorial_corpus.py docs/autonomy/evidence/phase19-corpus.json <caption-root>
```

For the next independent benchmark, give each reviewer randomly ordered complete renders labeled only with neutral IDs. Collect rubric ratings and an initial keep or hold decision before showing source context. Then show the surrounding unedited source and ask them to verify attribution, qualifiers and caption disputes. Record disagreement and abstentions as well as the final disposition. Use new licensed recordings with both plausible and weak candidates and keep them out of rule development. Check wide gestures against the exact source time and verify the right to use and distribute new footage or audio. Keep caption changes auditable and keep approved preferences isolated.
