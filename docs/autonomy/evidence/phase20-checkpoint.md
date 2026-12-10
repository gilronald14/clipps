# Phase 20 editorial experiments and release handover

The [Phase 19 recovery branch](https://github.com/gilronald14/clipps/tree/release/phase19-recovery) preserves `f98636b`. Retain the [verified Phase 19 consolidated Windows package](https://github.com/gilronald14/clipps/actions/runs/48562977503/artifacts/16413767015) for December 13 acceptance. Its application and updater already passed the direct Phase 12 upgrade, preservation and rollback checks. Phase 20 does not replace the release package, change the physical preview or merge PR #3.

## Matched framing and feedback experiment

The gaming example uses the same 16.78–44.26 s source interval, timed transcript and renderer as Phase 18. A simulated clip-scoped “Less blur” revision changed the padding to a neutral matte. It did not recover the hand touching the edge at clip time 13 s. A separate manual trial used the same matte and reduced the sharp panel from 69.2% to 60% of portrait height. It recovered both hands in the matched frame with a smaller face and more unused screen space. All three encoded audio streams and SRT files are byte-identical. Review the gesture over the whole shot before applying that decision elsewhere. The trial does not fix the opening's reported-speech problem.

These are controlled development renders. Use the neutral matte as an existing requested correction and retain the width tradeoff as case evidence. The experiment establishes neither a general crop rule nor an approved preference. No new music or B-roll was introduced. Such an addition would need to solve an observed problem and have a documented source with appropriate rights.

## Unfamiliar licensed interview

The [Suzuki baseline workflow](https://github.com/gilronald14/clipps/actions/runs/48577851206/artifacts/16420372852) ran local transcription and production on a source pinned to the [verified license and hash](phase20-suzuki-license.md). It emitted three clips. The assistant reviewed the complete caption tracks and source context before proposing edits.

| Source interval | Desk review |
| --- | --- |
| 49.52–70.76 s | Tentative keep. The distinction between people and corporations supplies an immediate premise and the passage closes on the speaker's stated rationale. Independent listening remains necessary. |
| 87.74–120.08 s | Hold. The baseline opens in the middle of a quotation from forestry-company executives. Source cues 15–17 identify the executives and introduce what they tell Suzuki. There is also uncertain ASR near 96.96–99.38 s that may affect meaning. |
| 13.46–46.78 s | Hold as a standalone story. It spends most of the excerpt on narrator biography before introducing a different issue in Suzuki's voice at the ending. |

The attribution trial starts at the original source cue 15, 75.76 s, and preserves the ending at 120.08 s. The continuous lead-in names the forestry-company executives before the first-person quotation. The extra 11.98 seconds improves attribution and reduces immediacy. The source edit does not supply a missing conclusion or establish exact words in the disputed caption. Retain it for independent review.

The offline base and medium Whisper checks covered source 95–104 s. Agreement over the window was 0.925. Medium recovered a negation around 98 s that fits the surrounding argument, while base fused the disputed words. This is a material proposed correction because it changes who the executives say is responsible. Preserve the shipped caption and mark the passage for listening or authoritative transcript verification. The trial left spoken audio and transcript content intact.

The same proposed “Less blur” correction was applied to the second interview clip in a separate scratch revision. At a matched frame it removes the enlarged blurred face above the subject, and the subtitle text and timing agree after newline normalization. The licensed baseline was encoded in Linux and the trial in Windows, so MP4 and encoded audio hashes differ. This is evidence that a supported revision applies across recordings. It does not test automatic preference learning or approve a global preference.

## Verification and reproducibility

The [private Phase 20 review archive](https://chatgpt.com/library?file_id=libfile_e17943da78708191820c891124679b76&account_id=personal) contains the complete baseline and trial renders, matched frames, hashes, source attribution, disputed-caption evidence and the scratch replay scripts.

All eight development comparison videos completed strict decoding at integrated loudness from −16.1 to −16.0 LUFS. The editorial judgments use captions, surrounding timed source cues and sampled frames. A complete independent sound-on review is still open. Windows and Linux passed the [Phase 20 development CI](https://github.com/gilronald14/clipps/actions/runs/48577850650), including the hosted [Phase 12 upgrade and rollback browser checks](https://github.com/gilronald14/clipps/actions/runs/48577850650/artifacts/16419094165). The [Phase 19 release package](phase19-checkpoint.md) remains the only candidate for installation.

To reproduce the source-context trial, extract the baseline workflow artifact in scratch. Use the original archive's source file and plan. The review archive includes the trial scripts. Run them from a checkout with the CLIPPS modules on `PYTHONPATH`. For the Suzuki context trial, provide the pinned source SHA-1, zero-based clip index 1 and source cue index 15. The feedback trial accepts the same source hash and clip index. Use separate scratch destinations, and keep that feedback clip-scoped.

## Continuing independently

### Standalone arc follow-up

The [city-life storytelling trial](https://chatgpt.com/library?file_id=libfile_98613a1469b88191b4833eddffdd00ef&account_id=personal) is a contiguous 38.83 s render of source 323.86–362.66 s. It starts at the timed conjunction introducing the city setting, preserves the hypothetical voice, develops the jobs-and-economy argument, and ends with Suzuki's qualified conclusion. Compared with the biography-led baseline candidate at 13.46–46.78 s, it presents one argument from setup through payoff. They are different source intervals, so this is a selection comparison.

The isolated script uses the final five original words of cue 68 and intact cues 69–75. The cached-model check on source 323–339 s gave 0.96 token agreement. Base and medium disagree on the phrase about activities in parks, so the trial retains the original wording and records the disagreement. Strict video and audio decoding passed at −16.0 LUFS and −1.4 dBTP. Sampled frames still show extensive blur padding and limited gesture visibility. Hold for independent sound-on and composition review. The evidence supports this source-specific cut, with no release selector or package change.

Start with the [Hermes handover](../HERMES_HANDOVER.md) and [operating playbook](../OPERATING_PLAYBOOK.md). They link the original product requirements, exact release SHA and checksum, system boundaries and data contracts, speech and composition procedures, evidence-first prompt, scratch preference handling, regression procedures, model freeze and ranked work. The [Phase 19 checkpoint](phase19-checkpoint.md) distinguishes existing owner annotations from the implementation desk review and records the failed cohesion screen.
