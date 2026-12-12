# Rendered-video evaluation protocol

## Technical gate
Probe and fully decode every final MP4. Verify expected CFR timeline, orientation/dimensions, duration, stream presence and bundle completeness. Detect unexpected black/frozen intervals as review flags; intentional source black/freeze must not trigger destructive repair. Check caption bounds, overlap, source/edited timing and active subject visibility. Measure final mixed audio loudness and true peak; configured targets/tolerances are product choices, not claims of a YouTube mandate.

Retain plans, checksums, command/version logs and QC measurements. Bounded repair means at most two targeted attempts, then partial/failed with a useful report; never infinite retry or silent quality downgrade.

## Meaning gate
Trace every spoken caption and selected interval to source evidence. Preserve negation, attribution and qualifiers. Keep a question when its answer depends on it; avoid unsupported pronouns and incomplete payoff. No fabricated transcript, misleading reordered quote, unrelated claimed B-roll or duplicate filler used merely to meet count. Low-confidence source words/edits become explicit uncertainty.

## Independent editorial gate
An evaluator who did not author the candidate plan watches the complete rendered clips with sound. Agent code audits, contact sheets, model self-scoring and FFmpeg success do not satisfy this gate. A separate editorial agent can assist only if it actually inspects complete motion/audio; human editorial review remains the preferred final confirmation. The user should not need to perform manual video editing.

Rate hook, context/coherence/payoff, pacing, framing, caption readability/sync, audio intelligibility/mix, graphic relevance/restraint and overall presentation from 1 to 5. Proposed release threshold: mean at least 4, no category below 3, zero critical technical or meaning defects. This is an internal acceptance rule, not a scientifically validated engagement predictor. An appropriate absence of music/B-roll can earn full marks.

For each fixture record all requested/delivered/rejected clips, reasons, scores, reviewer identity/role, versions and complete output paths/hashes. Compare old and candidate output without revealing variant labels where practical. Never select only the best clip as proof.

## Corpus
Minimum eight distinct recordings, at least two selected clips each where suitable: single speaker, two-person wide shot, edited multicamera interview, interruption/overlapping speech, quiet/noisy dialogue, low resolution, mixed language, and 60+ minute recording. One source may cover several conditions, but retain diversity. Add synthetic silence, no-audio, audio-only, VFR/rotation, corrupted media and literal caption braces/backslashes as technical regressions.

Check model-free, cached-model smart offline, provider unavailable, browser closed, app restart, cancellation at each expensive stage, repeat start, rescan preserving edits, empty candidates, insufficient count, missing asset, full destination and interrupted output copy. Actual loopback GUI acceptance remains open until run outside the current network restriction.

## Performance and independence
On Ryzen 5 3600 / 16 GB / GTX 1660 Super 6 GB, record source duration, wall time per stage, CPU/RAM/VRAM peaks, temporary disk peak, output size and model load/unload costs. Start with one short job; then a long recording. No real-time promise without measurements.

Run with external network unavailable and no API credentials. Cached local transcription plus any adopted semantic model must complete; heuristic mode stays available with clear limitations. No subscription, Hermes daemon or ChatGPT session may be required. Verify clean installation separately from a developer machine.

## Editorial lessons registry format
lesson ID, status (proposed/evaluated/approved/rejected), source URL, accessed date, applicability, rule, counterexample, implementation linkage, fixture IDs, reviewer evidence. Only approved lessons become defaults. Existing retention-statistic comments start unverified.
