# Phase 11 studio acceptance

The automatic studio opens at the preview root. It defaults to smart editing and 1080 × 1920 Shorts. The previous manual editor remains at `/editor`, available through Settings. Existing rendering, project, recovery and feedback APIs remain in use. Production reports backend stages and validated clip count. Progress is indeterminate until the render plan supplies a measurable total.

## Evidence

- [Six actual browser screenshots](https://github.com/gilronald14/clipps/actions/runs/48089098797/artifacts/16181820350) from the updated Windows preview. Files 01–06 show empty home, imported video, active production, results, feedback and revised video. The browser test reopens the page during production and checks playback, both download options, feedback revision, approval, preference storage and project history.
- [Phase 11 Windows job](https://github.com/gilronald14/clipps/actions/runs/48089098797) passed 61 tests. It verified the complete preflight under PowerShell 7 and Windows PowerShell 5.1, then ran the updater under PowerShell 5.1. It checked that the updater preserved the installed Python executable, a model, settings and a project marker. The launcher backup and the post-update browser run passed.
- On the physical Windows PC, an isolated HTTP test reused the installed Python environment and offline models on E:. A real interview produced one 1080p clip with all three analysis stages completed and no camera warning. Its ZIP passed validation. Feedback produced a revised clip, approval saved the project preference, and both files passed full FFmpeg decoding. The existing preview directory was left untouched. Its updater dry run resolved port 8766 and the existing destination.
- [Update source ZIP and checksum](https://github.com/gilronald14/clipps/actions/runs/48089098797/artifacts/16181690275). Follow the [existing preview update instructions](../../../WINDOWS_PREVIEW.md). No new dependency installation is required.

Physical browser review of the updated E: installation and user design approval remain open. The model director stays experimental and independent editorial review with sound remains pending.
