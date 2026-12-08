# Phase 5 acceptance checkpoint

December 8, 2026, Asia/Manila. Development remains isolated in draft PR #3. December 13 is the release target.

| Check | Evidence |
|---|---|
| PC paths | Python 3.12.10 under E:/Clippers/Python312 and FFmpeg/ffprobe under E:/Clippers/ffmpeg-2026-11-19-git-01ca75d350-full_build/bin. E:/CLIPPS-Preview did not exist. Stage-only setup succeeded in a fresh workspace directory. |
| Dependencies and models | Observed dependency closure passed pip check. Measured base Whisper revision and hashes are in WINDOWS_MODEL_MANIFEST.json. Fresh wheelhouse provisioning and the E: install remain open. |
| Hosted browser | Windows Edge reached a real loopback server in a fresh profile and verified drag-and-drop, count, Start, playback, download, revision, and persisted preferences. The browser allowed requests only to loopback. Screenshots: https://github.com/gilronald14/clipps/actions/runs/47980350115/artifacts/16130659894 |
| Independent unseen inputs | Two original scripted speech fixtures, generated as local narration, transcribed and rendered with model packages in offline mode. A rain-garden question/answer and library anecdote each returned 1 of 2 requested clips. These are controlled fixtures, not independent human recordings. |
| Learning | Simulated approval in a separate test registry changed rain-garden caption emphasis from five events to zero. A separately imported library source also went from five to zero. No permanent user preference was approved. |
| Second source negative evidence | An initial Phase 5 rerun still selected three weak openings (“You’re kind of doing…”, “For them…”, “Like, yeah, if they…”). The failed outputs are retained and regression examples now check these patterns. The local launcher stopped responding before a final rerender could be started. |
| Graphics | A 360 px Quest frame shows the sharp panel image without nested blur and highlights the two quoted prices. The option applies to measured safe follow/wide shots. Ping-Pong has a larger diagram. |

The heuristic remains the default. No new pretrained model ran. This session had no additional authorized human recordings beyond the two already used. A larger independent held-out dataset, genuinely unseen human recordings, a fresh E: installation and fully disconnected browser run on the physical PC, and complete independent playback with sound remain open.
