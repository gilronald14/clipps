# CLIPPS continuation for Hermes

For the current physical staging blocker and pinned no-Ollama Windows setup, start at the [Phase 28 checkpoint](evidence/phase28-checkpoint.md). Keep Phase 22 installed and freeze editorial expansion pending physical acceptance.

Start at the [Phase 27 checkpoint](evidence/phase27-checkpoint.md) for target-PC staging limits, the experimental intent-context comparison and the measured pacing reviewer.

For the current experimental branch, start at the [Phase 26 checkpoint](evidence/phase26-checkpoint.md), including the frozen semantic probe and the managed standalone Windows development launcher.

See the [Phase 25 checkpoint](evidence/phase25-checkpoint.md) on `research/phase23-semantic-feedback` for verified natural-language caption revisions, independent verification limits, standalone llama.cpp startup, CPU measurements and direct Phase 22 rollback evidence. Keep Phase 22 as the owner recovery baseline.

For the unresolved free-text caption request, use the [semantic continuation checkpoint](evidence/feedback-continuation.md) on `research/phase23-semantic-feedback`. It records the installed Phase 22 recovery point, executable model benchmarks, failure thresholds and the browser-to-render release gate.

For local personalization, start at the [Phase 22 checkpoint](evidence/phase22-checkpoint.md). It covers the evidence gates, ratings, explicit approval, supported scopes, restore, the Windows update and rollback, and the complete render experiment. Preserve the [owner-accepted Phase 21 fallback](https://github.com/gilronald14/clipps/tree/release/phase21-recovery). Keep preference inference advisory and the renderer constrained by source evidence. The next release gate is physical Phase 22 acceptance and independent sound-on review.

Work on draft PR [#3](https://github.com/gilronald14/clipps/pull/3), branch `dev/autonomous-studio`. Read the [operating playbook](OPERATING_PLAYBOOK.md) and [Phase 20 checkpoint](evidence/phase20-checkpoint.md) before changing code. The stable [Phase 19 recovery branch](https://github.com/gilronald14/clipps/tree/release/phase19-recovery) points to the [verified consolidated candidate](evidence/phase19-checkpoint.md). The [Phase 18](https://github.com/gilronald14/clipps/tree/release/phase18-recovery), [Phase 17](https://github.com/gilronald14/clipps/tree/release/phase17-recovery) and [Phase 16](https://github.com/gilronald14/clipps/tree/release/phase16-recovery) branches preserve prior candidates. Ronald approved the Phase 11 automatic studio. Preserve that interface, the existing E: installation, model caches, project history and preferences. Use the existing Python, FFmpeg and local models. CLIPPS must function without a paid service or a Hermes connection.

## Running and updating

The [Phase 21 corrective checkpoint](evidence/phase21-checkpoint.md) is the current feedback and progressive-caption evidence. Preserve the Phase 19 recovery package. An actual browser trial reproduced the review request on licensed speech and verified approved caption carry-forward. Keep the synthetic translation fixture and the actual interview evidence distinct when judging visual outcomes.

The [final release checkpoint](evidence/final-release-checkpoint.md) anchors the production freeze and the December 13 physical acceptance. Keep its exact Phase 19 ZIP and the local handover together. Resume production-engine changes before acceptance only for a reproduced critical release blocker.

Follow the [Windows preview guide](../../WINDOWS_PREVIEW.md). After the official update, the desktop shortcut starts the installed Python environment and opens the studio root at port 8766 for the target installation. The updater uses an explicit file allowlist. If a later change adds runtime files, update that list and test the updater before referring users to it. Never overwrite the previous installation through a fresh install.

Accumulate verified changes into one December 13 candidate. Package and test each increment in development without asking Ronald to install it. Request physical help only for the cold shortcut launch, disconnected browser acceptance, essential source or asset rights, or final approval.

## Architecture

- `webapp.py` binds the browser to loopback. The Desktop launcher opens the studio root and a duplicate launch reuses the same installation. `studio.html` handles the approved user flow and polls persisted jobs.
- `workspace.py` owns project data, durable job state, cancellation, recovery, exports and preference storage. Automatic jobs derive a validated plan and render to local MP4 output. Preserve artifact fingerprints and source identity when changing the pipeline.
- `story.py` proposes passages. `story_hooks.py` refines only source-grounded boundaries. `editorial.py` builds plans and revisions. `composition.py`, `captions_professional.py`, `motion_graphics.py` and `editorial_assets.py` implement the selected treatments. Keep the original dialogue and avoid substituting plausible words for verified ones.

## Editorial workflow

1. Reuse `Replay-Clipps.py` with a new project root, identical options and an identity-matched cached transcript. Keep source footage and private transcripts on authorized storage. Use diverse licensed human footage for independent evaluation.
2. Inspect `plan.json`, timed captions, camera decisions, completed clips and QC output. Compare identical source intervals for visual changes. Listen to the entire clip in sequence for a standalone opening, a complete payoff, natural pacing and clear dialogue. Mark weak results and retain them as regression examples.
   Use `tools/verify_passage.py SOURCE START END --output REPORT.json` for a disputed passage of at most 30 seconds. The tool uses already-cached base and medium models, logs source-relative time and differences, and leaves production transcripts alone. Listen on the exact source span before accepting a correction. Agreement between two models is not human verification.
3. Apply the existing rules in `editorial_lessons.json`. Story selection runs in `story.py`, with source-order hook refinements in `story_hooks.py`. Camera planning and rendering use `composition.py`. Review text and source evidence before changing `captions_professional.py`, `motion_graphics.py` or `editorial_assets.py`. Use music, graphics or B-roll only when the clip benefits from a grounded, licensed treatment.
4. Preserve the approved feedback and preference paths. They store user-approved revision preferences. Keep experimental Qwen and DeBERTa expansion frozen unless an independently reviewed benchmark justifies reconsideration.
5. Run focused Python regressions and the Windows and Linux CI workflow. Verify the updater as well as fresh setup when changing packaging. Keep full sound-on human review and the physical browser check separate from CI and decoder results. A technically good render still needs editorial approval.
   Windows CI installs the approved Phase 12 commit in an isolated directory and upgrades it directly. Keep that baseline until Ronald approves a different installed version. Review preserved project, media and preference hashes as well as the post-update browser workflow.
6. Consult the [asset catalog](ASSET_CATALOG.md) before adding a treatment. The speech-flow diagram records its built-in asset ID and source cues. Preserve the speech and the visual fallback for passages without the qualifying explanation. Add external footage or audio only with a rights record and a relevant source cue.

## Release priorities through December 13, 2026

- Confirm a first launch from the Desktop on the updated E: installation, then run the disconnected browser acceptance. The duplicate shortcut invocation against a running physical preview passed in Phase 13.
- Review the Phase 19 context trials and baseline with sound. Extend the corpus with unfamiliar licensed recordings and independent ratings. Keep the cohesion challenger outside the runtime. It still passed five problematic passages. Distinguish attributed or hypothetical examples from claims made by the speaker, and return fewer clips when the missing context cannot be restored.
- Compare candidate framing against the same source interval and inspect motion at phone size. Separate face coverage from hand, product and source graphic visibility. Add treatments only where the source justifies them and the catalog records the rights.
- Check caption disagreements against the source audio or a verified source transcript. Keep the raw transcript and evidence. Make corrections to display text with explicit review before generalizing them into editorial guidance.
- Keep reference-video analysis and any new paid or model dependency outside the release path until the existing workflow and outputs meet the acceptance checks. Preserve localized data and approved UI.
- Keep PR #3 draft until Ronald approves release. Record exact run IDs, artifact locations and known limits in the durable evidence directory.
