# Roadmap — December 7–13, 2026 (Asia/Manila)

## Scope and confidence
Target a trustworthy podcast/interview release candidate with one-click offline operation. Professional quality remains a gated objective, not a promised deadline outcome. Preserve the wider product and defer unproven extras when core reliability or meaning fails. Work does not continue between sessions automatically; this is a development schedule, not a scheduled background service.

| Date | Phase and concrete outputs | Exit evidence |
|---|---|---|
| Dec 7 | Audit, baseline, local/remote reconciliation inventory, roadmap, durable instructions | Baseline logs, findings, preserved local source manifest; this phase complete |
| Dec 8 | Reconcile local additions on an isolated development branch; persisted server-owned auto job; selection/escaping/logging/publication fixes | Old projects/edits survive; tab close/reload does not prevent completion; cancel/restart tests; literal-caption render |
| Dec 9 | Versioned EditorialPlan, transcript evidence, story candidates and validated EDL; provider-neutral offline semantic experiment | Hook/setup/payoff evidence; boundary/meaning checks; heuristic fallback labeled; local feasibility measurement |
| Dec 10 | Shared render adapters; shot-aware composition, readable captions and conservative audio | Complete real interview exports; face/caption bounds and final mix checks; baseline comparison |
| Dec 11 | One-click integration and restrained optional editorial tools: asset-backed B-roll/graphics, music/ducking/SFX, source-aware color | Every event has purpose/provenance; unsupported decoration omitted; offline end-to-end run |
| Dec 12 | Independent rendered-video evaluation, regressions and performance/clean-install test | Blind comparison where practical; documented scores, critical failures fixed; restart/browser journey; hardware measurements |
| Dec 13 | Fix freeze, rerun affected checks, package release candidate and handoff | Offline acceptance without ChatGPT/Hermes/cloud keys; reproducible install/model manifest; limitations and review status explicit |

Dates are sequencing targets, not guarantees. If Dec 9 semantic quality is weak, retain reliable offline heuristic mode and keep professional-autonomy status experimental. If Dec 12 independent evaluation is unavailable, ship only a clearly labeled technical candidate. Do not lower the quality gate to meet a date.

## Implementation decisions
1. Existing persistent workspace owns the automatic job. Reuse scan, transcription, rank, render and QC as stages. Browser only submits/observes/cancels.
2. State progression: queued → inspect → transcribe → propose → validate plan → render → technical QC → bounded repair → complete/partial/failed/cancelled. Stage checkpoints store input fingerprints and versions. Restart reuses only validated artifacts.
3. EditorialPlan v1 is the adapter contract, not a second renderer: source identity; transcript identity and word IDs; hook/setup/payoff evidence; ordered source EDL; excluded material/reasons; shot/layout events; caption events/style; optional graphics/B-roll/music provenance; audio/color intent; confidence; fallback reasons; QC results.
4. Time mappings must be explicit. Source time, edited time and render time share one tested mapping for cuts, captions, framing, music and graphics.
5. Provider interface supports deterministic signal/heuristic mode, optional local semantic provider and optional compatible service/Hermes. Core run has no Hermes/ChatGPT dependency. No unapproved paid service.
6. Local semantic model/runtime is not selected yet. Benchmark a modest quantized candidate before adoption; compare CPU/GPU memory, latency and actual narrative decisions. Do not assume 6 GB VRAM can run Whisper plus an LLM simultaneously. Unload models between stages; CPU int8 ASR fallback; one render at a time.
7. Do not manufacture requested count: report fewer suitable unique clips when content is insufficient. Heuristic selection must not be mislabeled semantic understanding.
8. Default clean presentation; no forced B-roll, music, zoom or sound cue. Missing assets/models lead to explicit supported fallback or actionable failure.
9. Planned E: configuration: app/tool environments, models, Hugging Face cache, temporary media, projects and outputs. Respect existing paths; migrate through explicit inventory/verification rather than deletion.
10. Development roles: architecture/reliability, editorial planner, rendering/audio, regression/QC, independent evaluator. Hermes optional and its results reviewed against tests. Separate author/evaluator roles do not substitute for watching outputs.
11. Keep prompt/provider/schema/tool versions with every job. Treat transcript as untrusted content, never instructions. Validate model JSON, source references, bounds, overlap and evidence before rendering.
12. Retain complete baseline and candidate outputs outside normal test cleanup; hash inputs/plans/outputs. Track reproducible experiments rather than visually plausible single examples.

## First implementation backlog
- P0 reconcile local versus remote file-by-file without overwriting projects/uploads.
- P0 persistent auto action; profile/source-scoped reuse; idempotent start and restart.
- P1 ASS literal escaping and caption visual regression.
- P1 stage logs plus staged output bundle manifest and destination publication.
- P1 configurable E: paths, dependency lock and model manifest.
- P1 EditorialPlan schema/adapters, evidence-driven candidates and meaning validators.
- P1 real-interview framing and final audio QC.
- P2 source-aware optional enhancements after core gates.

Avoid rewriting the UI/server stack, downloading large models before feasibility checks, or tuning all defaults to the Zuckerberg sample.
