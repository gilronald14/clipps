[CmdletBinding(SupportsShouldProcess)]
param(
    [string] $Destination = 'E:\CLIPPS-Preview',
    [string] $Python,
    [string] $FFmpegBin,
    [string] $Wheelhouse,
    [string] $ModelBundle,
    [switch] $UseObservedLock,
    [ValidateRange(1024,65535)] [int] $Port = 8766,
    [switch] $StageOnly
)

$ErrorActionPreference = 'Stop'
$source = [IO.Path]::GetFullPath($PSScriptRoot).TrimEnd('\')
$target = [IO.Path]::GetFullPath($Destination).TrimEnd('\')
if ($target -eq [IO.Path]::GetPathRoot("$target\").TrimEnd('\') -or
    $target.Equals($source, [StringComparison]::OrdinalIgnoreCase) -or
    $target.StartsWith("$source\", [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Choose a separate, new installation directory outside the source.'
}
if (Test-Path -LiteralPath $target) {
    throw "Destination already exists. Choose a new directory: $target"
}

if (-not $Python) {
    $preferred = 'E:\Clippers\Python312\python.exe'
    if (Test-Path -LiteralPath $preferred -PathType Leaf) { $Python = $preferred }
    else {
        $command = Get-Command python.exe -ErrorAction SilentlyContinue
        if (-not $command) { throw 'Python was not found. Supply -Python with a Python 3.11 or 3.12 executable.' }
        $Python = $command.Source
    }
}
if (-not $FFmpegBin) {
    $preferred = 'E:\Clippers\ffmpeg-2026-11-19-git-01ca75d350-full_build\bin'
    if ([IO.File]::Exists("$preferred\ffmpeg.exe") -and
        [IO.File]::Exists("$preferred\ffprobe.exe")) { $FFmpegBin = $preferred }
    else {
        $command = Get-Command ffmpeg.exe -ErrorAction SilentlyContinue
        if (-not $command) { throw 'FFmpeg was not found. Supply -FFmpegBin with both ffmpeg.exe and ffprobe.exe.' }
        $FFmpegBin = Split-Path $command.Source
        $packageBin = Join-Path (Split-Path $FFmpegBin -Parent) 'lib\ffmpeg\tools\ffmpeg\bin'
        if ((Test-Path -LiteralPath (Join-Path $packageBin 'ffmpeg.exe') -PathType Leaf) -and
            (Test-Path -LiteralPath (Join-Path $packageBin 'ffprobe.exe') -PathType Leaf)) {
            $FFmpegBin = $packageBin
        }
    }
}
$pythonPath = (Resolve-Path -LiteralPath $Python).ProviderPath
$ffmpegPath = (Resolve-Path -LiteralPath $FFmpegBin).ProviderPath
foreach ($exe in 'ffmpeg.exe', 'ffprobe.exe') {
    if (-not (Test-Path -LiteralPath (Join-Path $ffmpegPath $exe) -PathType Leaf)) {
        throw "Missing $exe in $ffmpegPath"
    }
}
& $pythonPath -c 'import sys; assert (3, 11) <= sys.version_info[:2] <= (3, 12), "Use 64-bit Python 3.11 or 3.12"; assert sys.maxsize > 2**32'
if ($LASTEXITCODE) { throw 'The selected Python did not pass the version and architecture check.' }
$requirements = 'requirements.txt'
if ($UseObservedLock) {
    & $pythonPath -c 'import sys; assert sys.version_info[:2] == (3, 12)'
    if ($LASTEXITCODE) { throw 'The observed dependency lock requires Python 3.12.' }
    $requirements = 'requirements-win-py312.lock'
    if (-not (Test-Path -LiteralPath (Join-Path $source $requirements) -PathType Leaf)) {
        throw "Missing $requirements."
    }
}
if ($Wheelhouse) { $Wheelhouse = (Resolve-Path -LiteralPath $Wheelhouse).ProviderPath }
if ($Wheelhouse -and -not $ModelBundle -and -not $StageOnly) {
    throw 'For entirely offline setup, provide both -Wheelhouse and -ModelBundle.'
}
if ($ModelBundle) {
    $ModelBundle = (Resolve-Path -LiteralPath $ModelBundle).ProviderPath
    foreach ($folder in 'models','hf-home') {
        if (-not (Test-Path -LiteralPath (Join-Path $ModelBundle $folder) -PathType Container)) {
            throw "Offline model bundle is missing $folder."
        }
    }
}
if (-not $PSCmdlet.ShouldProcess($target, 'Create isolated CLIPPS preview')) { return }

New-Item -ItemType Directory -Path $target | Out-Null
foreach ($folder in 'bin','data','tmp','hf-home','pip-cache') {
    New-Item -ItemType Directory -Path (Join-Path $target $folder) | Out-Null
}
Get-ChildItem -LiteralPath $source -File |
    Where-Object {
        ($_.Extension -in '.py','.html','.md' -and $_.Name -notmatch '^(test_|phase\d+-benchmark)') -or
        $_.Name -in 'requirements.txt','requirements-win-py312.lock','WINDOWS_MODEL_MANIFEST.json',
            'editorial_lessons.json','Start-ClippsPreview.ps1'
    } |
    Copy-Item -Destination $target
Copy-Item -LiteralPath (Join-Path $source 'assets') -Destination $target -Recurse
foreach ($exe in 'ffmpeg.exe', 'ffprobe.exe') {
    Copy-Item -LiteralPath (Join-Path $ffmpegPath $exe) -Destination (Join-Path $target 'bin')
}
if ($ModelBundle) {
    Copy-Item -LiteralPath (Join-Path $ModelBundle 'models') -Destination $target -Recurse
    Get-ChildItem -LiteralPath (Join-Path $ModelBundle 'hf-home') -Force |
        Copy-Item -Destination (Join-Path $target 'hf-home') -Recurse -Force
}
@{ port = $Port; status = 'staged' } | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $target 'preview-settings.json') -Encoding utf8
if ($StageOnly) {
    Write-Output "Staged files only at $target. Runtime dependencies and models were not verified."
    return
}

# Scope all mutable caches to the new installation.
$env:TEMP = Join-Path $target 'tmp'
$env:TMP = $env:TEMP
$env:PIP_CACHE_DIR = Join-Path $target 'pip-cache'
$env:HF_HOME = Join-Path $target 'hf-home'
$env:HF_HUB_CACHE = Join-Path $env:HF_HOME 'hub'
$env:PYTHONUTF8 = '1'
& $pythonPath -m venv (Join-Path $target '.venv')
if ($LASTEXITCODE) { throw 'Unable to create the isolated Python environment.' }
$runtime = Join-Path $target '.venv\Scripts\python.exe'
$pipArgs = @('-m','pip','--disable-pip-version-check','install','--only-binary=:all:',
    '-r',(Join-Path $target $requirements))
if ($Wheelhouse) { $pipArgs += @('--no-index','--find-links',$Wheelhouse) }
& $runtime @pipArgs
if ($LASTEXITCODE) { throw 'Runtime package installation failed. The original installation was not changed.' }

if (-not $ModelBundle) {
    & $runtime (Join-Path $target 'download_models.py') --whisper base
    if ($LASTEXITCODE) { throw 'Model preparation failed. The original installation was not changed.' }
}
& (Join-Path $target 'Start-ClippsPreview.ps1') -VerifyOnly
$settings = Join-Path $target 'preview-settings.json'
@{ port = $Port; status = 'ready' } | ConvertTo-Json | Set-Content -LiteralPath "$settings.tmp" -Encoding utf8
Move-Item -LiteralPath "$settings.tmp" -Destination $settings -Force
& (Join-Path $source 'New-ClippsShortcut.ps1') -Destination $target
Write-Output 'Open CLIPPS from the Windows Desktop.'

