# Phase 28 bootstrap validation

Exact wrapper at `304bb03b357f1c71c6267db4a41ec1f34655cecd`, with pinned runtime source `0dfd5543848bbddc0171311499b1021752a2314d`. No wrapper or production engine change was required. The test changes are on `research/phase28-bootstrap-validation` at `b34692bacd781b8dbc324c76d333600d2fcc8d4f`. PR #3 remains draft.

## Physical boundary

The Windows shell worked. Read-only checks found the existing Phase 22 folder, no `E:\CLIPPS-Development`, about 187 GiB free and a GTX 1660 SUPER with 6144 MiB and driver 621.47. E: was outside the managed writable roots. No physical files, models, projects, preferences, or shortcuts were created or modified. The first blocker is write authorization, rather than the historical launcher error. Resume from a CoWork workspace with ordinary write permission to the isolated development destination. No Hermes, Ollama, elevation, execution-policy change or access workaround was used.

## What passed on hosted Windows

[Passing run and complete evidence](https://github.com/gilronald14/clipps/actions/runs/49129450329/artifacts/16683075124). A disposable E: mapping and real installed dependencies from the exact archived Phase 22 source were used. The wrapper fetched the pinned development source, verified and copied cached models, checked their offline loading, staged the checksummed native CPU runtime and GGUF, and ran six valid managed inference probes. Hosted CPU cold startup was 2.58 s, first prompt 1.17 s, warm median 0.94 s, peak working set 3844 MiB. The health server stopped cleanly after its benchmark. These are health prompts, not revision latency.

A repeat run refused before writing. Deliberately removing the disposable speech snapshot model triggered a partial bootstrap failure. The incomplete target remained for diagnosis with no success marker. The repeat refused and protected dependency hashes matched after the fixture was restored. The generated PowerShell development launcher, invoked without policy overrides, started Studio on port 8776. Cached-model offline flags and loopback-only browser routing were in effect. No system-wide network disconnection was tested.

An ordinary browser request about distracting blurred padding on the licensed Suzuki interview yielded a solid background proposal with an additional generic unsupported-edit notice. The test confirmed exactly one intended edit and let the normal application render a separate revision. Both complete MP4s decoded, the original remained byte-identical, and the audio stream hash matched. The artifact contains videos, feedback, screenshots, health measurements, model attribution and safeguards. Studio in CI was torn down with its disposable process tree; clean normal teardown was proved for the CPU benchmark only. The optional top-level bootstrap `-Launch` and double-click CMD were not exercised. No physical GPU timing, repeated physical revisions, disconnected OS acceptance or independent sound-on approval is implied.

## Retained failures and fixes

- [First run](https://github.com/gilronald14/clipps/actions/runs/49128229426) passed the real bootstrap and then inherited the expected partial fixture's nonzero exit code in the harness. Harness status now resets only after safeguard assertions pass.
- [Second run](https://github.com/gilronald14/clipps/actions/runs/49128561577/artifacts/16682701171) started Studio and proposed exactly the intended edit, but the test dismissed the dialog because it compared the entire text including the extra limitation. The final test accepted only the exact single intended action section and retained the limitation and response. No model tuning or injected edits were used.

Keep creative features frozen. Require ordinary authorized E: access and physical CPU-first execution before GPU tests, independent sound-on review, or issuing an official shortcut or owner update.
