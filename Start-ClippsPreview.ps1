[CmdletBinding()]
param([switch] $VerifyOnly)

$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$python = Join-Path $root '.venv\Scripts\python.exe'
$settingsPath = Join-Path $root 'preview-settings.json'
if (-not (Test-Path -LiteralPath $python -PathType Leaf) -or
    -not (Test-Path -LiteralPath $settingsPath -PathType Leaf)) {
    throw 'Run Install-ClippsPreview.ps1 for this directory first.'
}
$settings = Get-Content -LiteralPath $settingsPath -Raw | ConvertFrom-Json
if (-not $VerifyOnly -and $settings.status -eq 'staged') {
    throw 'This preview did not finish setup. Run the installer again using a new destination and inspect any dependency or model error.'
}
$port = [int]$settings.port
if ($port -lt 1024 -or $port -gt 65535) { throw 'Invalid preview port.' }

$env:PATH = "$(Join-Path $root 'bin');$env:PATH"
$env:CLIPPS_PROJECTS = Join-Path $root 'data'
$env:SHORTSMITH_PORT = "$port"
$env:SHORTSMITH_DEVICE = 'cpu'
$env:PYTHONUTF8 = '1'
$env:TEMP = Join-Path $root 'tmp'
$env:TMP = $env:TEMP
$env:HF_HOME = Join-Path $root 'hf-home'
$env:HF_HUB_CACHE = Join-Path $env:HF_HOME 'hub'
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
$env:HF_HUB_DISABLE_TELEMETRY = '1'

Push-Location -LiteralPath $root
try {
    if ($VerifyOnly) {
        & $python -m pip check
        if ($LASTEXITCODE) { throw 'Runtime dependency check failed.' }
        & $python download_models.py --check --whisper base
        if ($LASTEXITCODE) { throw 'Offline cache check failed.' }
        @'
import numpy, cv2, PIL, faster_whisper, mediapipe, sherpa_onnx, shortsmith, webapp
from faster_whisper import WhisperModel

WhisperModel("base", device="cpu", compute_type="int8", local_files_only=True)
shortsmith._load_detector()
embed = sherpa_onnx.SpeakerEmbeddingExtractor(
    sherpa_onnx.SpeakerEmbeddingExtractorConfig(
        model="models/diarization/embed_en_campplus.onnx", num_threads=1))
assert embed.dim == 512
assert webapp.HOST == "127.0.0.1"
print("Offline Whisper, face detector, speaker model and loopback preflight passed.")
'@ | & $python -
        if ($LASTEXITCODE) { throw 'Offline model load or server preflight failed.' }
        & ffmpeg.exe -v error -f lavfi -i 'color=size=64x64:duration=1' -c:v libx264 -f null -
        if ($LASTEXITCODE) { throw 'FFmpeg encoding preflight failed.' }
        return
    }
    Write-Output "CLIPPS preview: http://127.0.0.1:$port/"
    & $python webapp.py
    if ($LASTEXITCODE) { throw "CLIPPS exited with code $LASTEXITCODE." }
} finally {
    Pop-Location
}

