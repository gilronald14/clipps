# Phase 19 editorial validation and release stabilization

The [Phase 18 recovery branch](https://github.com/gilronald14/clipps/tree/release/phase18-recovery) points to `d5721f3`. Phase 19 leaves the Phase 18 runtime and updater in place. The physical preview was untouched. PR #3 remains draft.

## Passage corpus

The [corpus](phase19-corpus.json) contains nine complete baseline excerpts across the private gaming podcast and the licensed Mark Boyle and Orri Vigfusson interviews. It records the source interval, ratings across nine dimensions and the evidence for each retain or hold decision. The owner independently identified the gaming examples' context, attribution and gesture issues. The other decisions are a separate desk review of complete caption tracks and sampled frames. The study has no second independent rater for the two licensed interviews and no full independent listening. All three recordings were previously available for development.

The [comparison](phase19-cohesion-results.json) tests an offline screen requiring topic links from the opening to the middle and the middle to the close. The baseline emitted all nine excerpts. The screen retained both tentative keeps and held two of the seven problematic passages. It still passed five problematic passages, including the reported-speech risk. Keep the screen outside production. These counts describe the small set of emitted clips and cannot estimate generalization or the rate of missing good passages.

## Rendered context trials

- Restoring source 3.62–44.26 s on the overtime example establishes Rockstar and the managers' scenario before the apparent instruction. The passage now has a slower lead-in that still refers backward. Hold it as an attribution experiment.
- A 6.24 s trim of the licensed Boyle render starts immediately before his stated commitment, preserves his struggle and decision to continue, and is a tentative improvement. This is a secondary encode of the earlier render. Treat its source-relative offset as approximate and restore exact boundaries from the original source for any production implementation.
- The paid-time-off passage remains held. Its opening depends on a prior list and an adjacent lead-in still depends on unnamed referents. Do not fill an editorial quota with that passage.
- The Vigfusson narration has the clearest observed arc among the licensed selections. The source credit provides name-spelling evidence. Keep the original ASR record and verify the exact caption occurrence against speech before applying a display correction. Boyle's sampled crop still has substantial blur. No suitable licensed additions were selected.

## Reproduction and next work

Arrange the retained `01_highlight.srt` through `03_highlight.srt` tracks from each cited artifact under `game/`, `boyle/` and `vigfusson/` in a scratch directory. Use the retained production recordings. Run:

```powershell
python tools/evaluate_editorial_corpus.py docs/autonomy/evidence/phase19-corpus.json <caption-root>
```

Commission blind sound-on ratings across genuinely new, licensed recordings with complete alternatives and explicit disagreement notes. Test attribution, context, and qualifiers separately from topical overlap. Check a wide gesture against the exact source time and verify the right to use and distribute any new footage or audio. Keep caption changes auditable and keep the approved preferences isolated.
