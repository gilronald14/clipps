# CLIPPS final Windows acceptance

Prepared December 11, 2026, Philippine time, for acceptance on December 13. Phase 20 closes release research. Keep the Phase 19 Windows candidate frozen unless a critical release defect is reproduced. PR #3 remains draft until Ronald approves it. The existing installation was not changed during preparation.

## Exact candidate

- Inner ZIP `CLIPPS-Windows-Preview-f81169d458fc.zip`
- SHA-256 `c89cbcc04032b65944f55f4a81667514e8196e1149a571d800470012c57d1564`
- Packaged source commit `f81169d458fc14bc6fe94797ba56af55001728b7`
- Release fallback `release/phase19-recovery` at `f98636bff04e93e57f2cf6904a9ff9b44bcf168a`

The [downloadable acceptance bundle](https://chatgpt.com/library?file_id=libfile_1e3bceb63e5481919318608dcfe5c5bd&account_id=personal) retains the exact inner ZIP and checksum, the installed browser evidence and a local copy of the handover. Save the bundle and its extracted contents on E: outside the installed preview. Keep the backup path printed during acceptance. The package reuses the installed Python, FFmpeg and model cache. A clean offline installation would also need the separate wheels and model assets described in the [Windows preview guide](../../../WINDOWS_PREVIEW.md).

## December 13 procedure

1. Extract the outer acceptance bundle to a new folder on E:. In that folder, run `Get-FileHash .\CLIPPS-Windows-Preview-f81169d458fc.zip -Algorithm SHA256` and compare its hash with `SHA256SUMS.txt`. Stop if they differ. Extract the inner ZIP into the separate release folder.
2. Let any jobs finish. Stop the preview server with Ctrl+C in its own window, and close its browser tab. Open PowerShell in the extracted `CLIPPS-Preview` source folder and run `.\Update-ClippsPreview.ps1 -Destination 'E:\CLIPPS-Preview'`. If your installation is elsewhere, use its actual folder. Record the printed backup path. If verification fails, the updater restores prior app files. Keep the error and stop.
3. Double-click the **CLIPPS** Desktop shortcut from a stopped server. Confirm the automatic studio opens at `http://127.0.0.1:8766/`. Click again and confirm the studio continues to use the existing server. Reopen an old project and confirm its source and applicable settings are accessible.
4. Disconnect internet access. In a fresh project import a short authorized recording, choose one Short and start production. Play the whole result with sound, download it and request a clip-only revision. Play both versions and confirm they remain accessible after reopening the studio. Leave global preferences as they are unless you explicitly want to approve one.
5. If the technical workflow fails, record the step and error. Stop the server and follow the rollback section of the Windows guide using the exact printed backup directory. Reverify and reopen from the Desktop shortcut. Retain projects, source media, settings and models.

## Final audit

| Area | Verified evidence and remaining checks |
| --- | --- |
| Package identity | The exact inner archive was checked locally against the packaged checksum and the Phase 19 checkpoint. The browser evidence and handover can be retained with the bundle after Actions artifacts expire. |
| Upgrade and recovery | Phase 19 Windows CI passed the direct Phase 12 update, browser workflow and rollback. Its fixtures checked the existing project, source media, settings, preferences, model files, dependency inventory and shortcut. Linux regression CI also passed. Physical-PC acceptance remains pending. |
| Product requirements | The approved drag-and-drop studio, clip count, Start workflow, offline operation, short delivery, one-click Desktop launcher, manual editor and feedback revisions are part of the frozen candidate. The original mission and system boundaries are recorded in the [operating playbook](../OPERATING_PLAYBOOK.md). |
| Professional editing and learning | The playbook records procedures for story, attribution, pacing, captions, framing, graphics, assets, sound and quality control. The existing feedback architecture persists explicitly approved profile preferences and preserves clip-only revisions. |
| Prompt, context and Hermes | The [Hermes handover](../HERMES_HANDOVER.md) links source-grounded editorial instructions, reproducible evaluation, the frozen model experiments and recovery checkpoints. The local copy includes the key Phase 19 and 20 evidence and the rights catalog. |
| Editorial limits | Independent full sound-on publication review is still open. Known risks include missing context, misleading attribution, incomplete endings, uncertain caption words, blur and clipped gestures. Retain prior unsuccessful examples. No trial treatment or model expansion enters this package. |

## After acceptance

1. Collect blind sound-on ratings on unfamiliar licensed human recordings, with the full baseline and alternatives.
2. Prioritize source-grounded opening, attribution and payoff repairs. Add caption corrections only with verified wording and preserve the raw transcript.
3. Compare matched renders for hand, face, object and source-graphic coverage. Validate appropriate music and B-roll only after documenting rights and relevance.
4. Test whether explicitly approved preferences help across recordings. Keep optional model expansion outside maintenance until independent evidence justifies revisiting it.

Passing the physical workflow supports technical release acceptance. Publication-quality judgment requires independent editorial review of the rendered video and sound. Keep PR #3 draft until Ronald gives separate final approval.
