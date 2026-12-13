# Experimental isolated bootstrap. Not a production release or an acceptance certification.
[CmdletBinding()]
param(
    [string]$DevelopmentRoot = 'E:\CLIPPS-Development',
    [switch]$Launch
)
$ErrorActionPreference = 'Stop'
$stable = 'E:\CLIPPS-Preview'
$revision = '0dfd5543848bbddc0171311499b1021752a2314d'
$root = [IO.Path]::GetFullPath($DevelopmentRoot).TrimEnd('\')
if ($root -notmatch '^E:\\[^\\]+$' -or $root -eq $stable) {
    throw 'Choose a new, top-level directory on E: other than E:\CLIPPS-Preview.'
}
if (Test-Path -LiteralPath $root) {
    throw "Destination already exists: $root. No files overwritten. Inspect previous staging before retrying."
}
$python = Join-Path $stable '.venv\Scripts\python.exe'
foreach ($p in @($python, (Join-Path $stable 'models'), (Join-Path $stable 'hf-home'))) {
    if (!(Test-Path -LiteralPath $p)) { throw "Missing installed Phase 22 dependency: $p" }
}
if ((Get-PSDrive -Name E).Free -lt 8GB) { throw 'At least 8 GiB free on E: is required for isolated setup.' }
if (Test-Path -LiteralPath (Join-Path $stable 'bin\ffmpeg.exe')) {
    $env:PATH = "$(Join-Path $stable 'bin');$env:PATH"
}
$null = Get-Command ffmpeg.exe,ffprobe.exe,curl.exe -ErrorAction Stop
foreach ($port in @(8776,18080)) {
    if (Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue) {
        throw "Port $port is occupied. Close only the known experimental app using it; no process was stopped."
    }
}
$stage = Join-Path 'E:\' ('CLIPPS-bootstrap-' + [Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $stage | Out-Null
Write-Host "Fetching pinned development source $revision..."
$zip = Join-Path $stage 'source.zip'
& curl.exe --fail --location --retry 2 --output $zip "https://github.com/gilronald14/clipps/archive/$revision.zip"
if ($LASTEXITCODE) { throw "Source download failed. Staging retained at $stage." }
Expand-Archive -LiteralPath $zip -DestinationPath (Join-Path $stage 'source')
$source = Join-Path (Join-Path $stage 'source') "clipps-$revision"
foreach ($relative in @('webapp.py','tools\Stage-Phase28-Dev.ps1','tools\Start-Phase26-Dev.ps1','tools\phase27_pc_benchmark.py')) {
    if (!(Test-Path -LiteralPath (Join-Path $source $relative) -PathType Leaf)) {
        throw "Pinned source archive missing $relative. Staging retained at $stage."
    }
}
Move-Item -LiteralPath $source -Destination $root
New-Item -ItemType Directory -Path (Join-Path $root 'tmp') | Out-Null
$env:TEMP = Join-Path $root 'tmp'
$env:TMP = $env:TEMP
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
$env:HF_HUB_DISABLE_TELEMETRY = '1'
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
$env:SHORTSMITH_DEVICE = 'cpu'

# Copy model data to the new checkout; never change the existing installation.
foreach ($folder in @('models','hf-home')) {
    Copy-Item -LiteralPath (Join-Path $stable $folder) -Destination $root -Recurse
}
$env:HF_HOME = Join-Path $root 'hf-home'
$env:HF_HUB_CACHE = Join-Path $env:HF_HOME 'hub'
$env:SHORTSMITH_MODELS = Join-Path $root 'models'
$env:CLIPPS_PROJECTS = Join-Path $root 'phase26-isolated-projects'
Push-Location -LiteralPath $root
try {
    & $python -B -m pip check
    if ($LASTEXITCODE) { throw 'Existing Python dependencies failed the read-only check.' }
    & $python -B download_models.py --check --whisper base
    if ($LASTEXITCODE) { throw 'Copied offline models failed the cache check.' }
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
print("Offline application models and loopback preflight passed.")
'@ | & $python -B -
    if ($LASTEXITCODE) { throw 'Offline model preflight failed.' }
    & ffmpeg.exe -v error -f lavfi -i 'color=size=64x64:duration=1' -c:v libx264 -f null -
    if ($LASTEXITCODE) { throw 'FFmpeg encoding preflight failed.' }
    & (Join-Path $root 'tools\Stage-Phase28-Dev.ps1') -DevelopmentRoot $root -DependencyRoot $stable -RunCpuBenchmark
    $report = Get-Content -LiteralPath (Join-Path $root 'phase28-cpu.json') -Raw | ConvertFrom-Json
    if (@($report.probes).Count -ne 6 -or @($report.probes | Where-Object { -not $_.valid }).Count -ne 0 -or -not $report.cleanup) {
        throw 'Local CPU health benchmark did not pass all six probes and cleanup.'
    }
    if (Get-NetTCPConnection -LocalPort 18080 -State Listen -ErrorAction SilentlyContinue) {
        throw 'Inference port is still listening after benchmark; inspect before launch.'
    }
} finally {
    Pop-Location
}

# Only an experimental development launcher, not an accepted production shortcut.
$launcher = Join-Path $root 'Launch-AI-Development.ps1'
@'
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$stable = 'E:\CLIPPS-Preview'
$python = Join-Path $stable '.venv\Scripts\python.exe'
$env:PATH = "$(Join-Path $stable 'bin');$env:PATH"
$env:TEMP = Join-Path $root 'tmp'
$env:TMP = $env:TEMP
$env:PYTHONUTF8 = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:HF_HOME = Join-Path $root 'hf-home'
$env:HF_HUB_CACHE = Join-Path $env:HF_HOME 'hub'
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
$env:HF_HUB_DISABLE_TELEMETRY = '1'
$env:SHORTSMITH_MODELS = Join-Path $root 'models'
$env:SHORTSMITH_DEVICE = 'cpu'
$env:CLIPPS_EXPERIMENTAL_FEEDBACK_AUTO = '0'
Set-Location -LiteralPath $root
& (Join-Path $root 'tools\Start-Phase26-Dev.ps1') -Python $python -OutcomeReasoning -GpuLayers 0
'@ | Set-Content -LiteralPath $launcher -Encoding UTF8
$cmdLauncher = Join-Path $root 'Open-CLIPPS-AI-Development.cmd'
@'
@echo off
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy RemoteSigned -File "%~dp0Launch-AI-Development.ps1"
if errorlevel 1 pause
'@ | Set-Content -LiteralPath $cmdLauncher -Encoding ASCII

@{
    source_commit = $revision
    cpu_health_passed = $true
    production_approved = $false
    physical_studio_revision_verified = $false
    gpu_verified = $false
    independent_semantic_and_audiovisual_acceptance = $false
    studio = 'http://127.0.0.1:8776/'
    stable_install = $stable
    launcher = $cmdLauncher
} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $root 'experimental-setup.json') -Encoding UTF8

Write-Host ""
Write-Host 'Experimental CPU health checks passed. This is not a production release.'
Write-Host "Benchmark: $root\phase28-cpu.json"
Write-Host "Double-click: $cmdLauncher"
Write-Host 'Studio: http://127.0.0.1:8776/ (separate projects; confirmation required)'
Write-Host 'Stop the development server with Ctrl+C in its console. The Phase 22 installation is retained.'
if ($Launch) {
    Start-Process -FilePath (Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe') -ArgumentList @('-NoProfile','-ExecutionPolicy','RemoteSigned','-File',('"' + $launcher + '"')) -WorkingDirectory $root
}
