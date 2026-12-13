# Phase 28A diagnostic accuracy

Started at `cfebe5efea8ba0b14f59cc326c11b4562fb485ea` on the bootstrap validation line. This isolated branch is `research/phase28a-diagnostics`. Preserve the [bootstrap evidence](phase28-bootstrap-validation.md), [Phase 26 outcome and renderer checkpoint](phase26-checkpoint.md), [Phase 27 evidence](phase27-checkpoint.md), and [Phase 28 handoff](phase28-checkpoint.md). Physical write access previously passed in the local task, but the inert script failed under Restricted execution policy. This continuation performed no physical staging and no policy change. Phase 22 and PR #3 remain protected.

## Original fault and red test

The [original evidence](https://github.com/gilronald14/clipps/actions/runs/49129450329/artifacts/16683075124) records a supported solid-padding proposal, an additional generic unavailable-edit notice, explicit confirmation, and an actual revision. It contains feedback.json and browser screenshots. The original logs do not capture model JSON or the clip's offered action IDs. Do not attribute any particular unavailable domain to that historical response.

In the outcome route, the notice was produced from either any nonempty model `unavailable` list or a recognizable requested edit missing from the clip's offer list. For the recorded solid-padding action, the presence of that validated edit establishes that the renderer offered neutral padding. The archived output alone cannot exclude an additional clip-ineligible outcome that was dropped before storage. The failing focused test recreated one distinct trigger, adding an unverified `color` claim to a valid solid-padding action. Before the fix it emitted the same generic notice. The case is a boundary reconstruction, not a recovered raw response.

## Scoped changes

- The opt-in outcome interpreter now rechecks asserted unavailable domains in a separate, bounded inference call. It rejects unsupported claims without an exact verbatim request span, constrains the check to the initially claimed domains, and tells the verifier which enabled edits already account for the request. Model trace and verifier response are internal opt-in diagnostics. This is a second question to the same model and remains vulnerable to semantic errors.
- An offered action is separate from a confirmed unavailable domain and from a known action that is unavailable on this clip. Unsupported-only without corroboration is saved as unresolved, with an ambiguity notice. Conflict, unknown output and ambiguous responses cannot authorize edits.
- Studio describes pending confirmation, render failure, and partial completion distinctly. Confirmation starts the revision only. Preference approval remains a separate decision on completed output. No action is automatically approved on the outcome path. No model, runtime, wrapper, or editing treatments changed.

## Verification entry points

- Local red test failed before implementation. Eight focused Python tests and the [Studio state test](../../../tools/phase28a-studio-state.mjs) passed locally in the scratch workspace. The Studio state fixture covers declined confirmation, confirmed rendering request, render-failure display, truthful partial-completion display and later approval. Its mocked API does not render video or prove persisted preferences. Windows and Linux each passed [105 regressions](https://github.com/gilronald14/clipps/actions/runs/49178301060), including the existing editorial-memory assertions.
- [Ordinary hosted browser run](https://github.com/gilronald14/clipps/actions/runs/49178301156) on engine/test commit `6a9bb817badb8b5e1c451671c947ed32a7bfa727). The test has frozen developer-authored cases and records failures separately. It submits text with no editing-action injection, retains actual raw response and offers through opt-in tracing, and checks decode and audio/source preservation when a revision exists. Developer-authored cases do not establish independent human qualification.
