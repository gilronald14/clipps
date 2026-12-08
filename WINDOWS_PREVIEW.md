# Isolated Windows preview

The preview uses a separate application directory, Python environment, model cache, upload folder, and project directory. The installer refuses any destination that already exists. It does not import projects or change the original CLIPPS installation. The suggested destination is `E:\CLIPPS-Preview` and the default port is 8766.

Extract the reviewed development source into a temporary directory. From a PowerShell window in that directory, supply Python and the location of a standalone FFmpeg Windows build containing `ffmpeg.exe` and `ffprobe.exe`:

```powershell
.\Install-ClippsPreview.ps1 -Destination 'E:\CLIPPS-Preview' `
    -Python 'E:\Clippers\Python312\python.exe' `
    -FFmpegBin 'E:\Clippers\ffmpeg-2026-11-19-git-01ca75d350-full_build\bin'
```

Setup expects 64-bit Python 3.11 or 3.12. Online preparation downloads Python wheels and the declared transcription and detection models. It puts them under the preview directory. Starting CLIPPS afterward uses the prepared base Whisper model in offline mode, with CPU int8 as the predictable baseline. For true offline installation on a disconnected PC, provide a matching wheelhouse and a local model bundle:

```powershell
.\Install-ClippsPreview.ps1 -Destination 'E:\CLIPPS-Preview' `
    -Python 'E:\Clippers\Python312\python.exe' `
    -FFmpegBin 'E:\Clippers\ffmpeg-2026-11-19-git-01ca75d350-full_build\bin' `
    -Wheelhouse 'E:\ClippsInstallMedia\wheels' `
    -ModelBundle 'E:\ClippsInstallMedia\model-bundle'
```

Use `python -m pip download --only-binary=:all: -r requirements.txt -d E:\ClippsInstallMedia\wheels` on a connected Windows PC with the same Python version and architecture. The model bundle contains the `models` and `hf-home` folders from a prepared preview. If the Hugging Face model cache contains symlinks, prepare transport media with the actual resolved files so the target cache is self-contained. Preserve the directory tree under `hf-home\hub`. The installer verifies the bundled base checkpoint can load without network access.

Add `-UseObservedLock` to use the exact dependency versions measured on the
target Python 3.12 installation. Prepare wheels for that mode with
`-r requirements-win-py312.lock`. The lock passed pip's checks on the existing
environment. Availability from the package index and a clean install of all
pinned wheels still need to be tested. `WINDOWS_MODEL_MANIFEST.json` records
the cached speech snapshot and the SHA-256 hashes observed on this PC.

Before installation, `-WhatIf` reports the proposed destination. `-StageOnly` copies code and FFmpeg to a new directory without preparing the runtime. A staged directory is for auditing packaging only. For a subsequent full install, choose a different new destination.

If setup stops mid-run, leave the partial directory in place for diagnosis.
Use another new destination, such as `E:\CLIPPS-Preview-Retry`, for the next
attempt. This never requires deleting or modifying the original installation.

Run from the new preview root:

```powershell
.\Start-ClippsPreview.ps1 -VerifyOnly
.\Start-ClippsPreview.ps1
```

Leave the server window open and visit `http://127.0.0.1:8766/`. Import a small authorized interview, select one clip, and start the job. Play the resulting video with sound and verify that its full MP4 downloads. Disconnect Internet access and repeat with a distinct source to verify transcription and rendering from prepared assets. The normal workflow needs no hosted credentials, ChatGPT subscription, or Hermes connection.

The preview binds to loopback. Press Ctrl+C in its own server window to stop it. Run setup and launch in a separate PowerShell window if keeping an existing CLIPPS session open. Files uploaded in the preview and its project data remain inside the new directory. Leave the original installation untouched when rolling back.

## Development preview commands

On the measured PC, setup can locate the known E: Python and FFmpeg paths.
On other PCs it looks on PATH, or you may pass explicit paths as above.
A partially prepared folder cannot be launched as if setup were complete.

```powershell
.\Install-ClippsPreview.ps1 -Destination 'E:\CLIPPS-Preview'
& 'E:\CLIPPS-Preview\Start-ClippsPreview.ps1' -VerifyOnly
& 'E:\CLIPPS-Preview\Start-ClippsPreview.ps1'
```

For a second-podcast acceptance replay with a fresh data directory, run this
from the prepared preview folder. Use the original source or the exact same
excerpt file used for the prior test. This command transcribes locally with
cached Whisper, runs the heuristic editor and saves `replay-result.json` with
elapsed time, candidate status and all delivered file paths.

```powershell
cd 'E:\CLIPPS-Preview'
.\.venv\Scripts\python.exe .\Replay-Clipps.py `
  'E:\Download\clipps-offline-clipping-studio\videoplayback.m4v' `
  --project-root 'E:\CLIPPS-Phase6-Replay' --profile podcast --count 3
```

Add `--transcript 'E:\path\to\transcript.json'` only if that cached transcript
belongs to the exact same unchanged source file. Reruns require a fresh replay
directory. This command never updates the existing installation or browser projects.
