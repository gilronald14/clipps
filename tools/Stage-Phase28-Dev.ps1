# Run from a separate source checkout. This is a developer tool.
param(
    [string]$DevelopmentRoot = 'E:\CLIPPS-Development',
    [string]$DependencyRoot = 'E:\CLIPPS-Preview',
    [switch]$RunCpuBenchmark
)
$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath($DevelopmentRoot).TrimEnd('\')
$stable = [IO.Path]::GetFullPath($DependencyRoot).TrimEnd('\')
$checkout = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path.TrimEnd('\')
if ($root.Equals($stable, [StringComparison]::OrdinalIgnoreCase) -or
    $root.StartsWith($stable + '\', [StringComparison]::OrdinalIgnoreCase) -or
    $stable.StartsWith($root + '\', [StringComparison]::OrdinalIgnoreCase) -or
    !$checkout.Equals($root, [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Extract the development source into the separate development root first.'
}
$cursor = Get-Item -LiteralPath $root
while ($null -ne $cursor) {
    if ($cursor.Attributes -band [IO.FileAttributes]::ReparsePoint) {
        throw 'The isolated checkout or an ancestor is a link or junction.'
    }
    $cursor = $cursor.Parent
}
$python = Join-Path $stable '.venv\Scripts\python.exe'
if (!(Test-Path -LiteralPath $python -PathType Leaf)) { throw 'The compatible preview Python environment was not found.' }
if (!(Test-Path -LiteralPath (Join-Path $stable 'hf-home') -PathType Container)) {
    throw 'The compatible cached speech models were not found.'
}
$ffmpeg = Get-Command ffmpeg.exe -ErrorAction Stop
$null = Get-Command ffprobe.exe,curl.exe -ErrorAction Stop

$runtimeSha = '2f51ef763a926fff4c5b1ab71437e48ca57e3b806724b1a8896c6dcde918171c'
$modelSha = '3c168af1dea0a414299c7d9077e100ac763370e5a98b3c53801a958a47f0a5db'
$runtime = Join-Path $root 'runtime'
$downloads = Join-Path $root 'phase28-downloads'
foreach ($path in @($runtime, $downloads)) {
    if (Test-Path -LiteralPath $path) {
        throw "Existing staging data at $path. Inspect it before starting another stage."
    }
}
$drive = Get-PSDrive -Name ([IO.Path]::GetPathRoot($root).Substring(0,1))
if ($drive.Free -lt 4GB) { throw 'Free at least 4 GiB on the development drive before staging.' }
New-Item -ItemType Directory -Path $downloads | Out-Null

function Get-VerifiedFile($Url, $Path, $Digest) {
    & curl.exe --fail --location --retry 2 --output $Path $Url
    if ($LASTEXITCODE) { throw "Download failed. The staged files are in $downloads." }
    if ((Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash -ne $Digest) {
        throw "Checksum mismatch for $Path."
    }
}
$archive = Join-Path $downloads 'llama-b13093-bin-win-cpu-x64.zip'
Get-VerifiedFile 'https://github.com/ggml-org/llama.cpp/releases/download/b13093/llama-b13093-bin-win-cpu-x64.zip' $archive $runtimeSha
$temporary = Join-Path $downloads 'runtime-tree'
Expand-Archive -LiteralPath $archive -DestinationPath $temporary
$server = @(Get-ChildItem -LiteralPath $temporary -Filter llama-server.exe -File -Recurse)
if ($server.Count -ne 1) { throw 'Expected exactly one standalone CPU server binary.' }
$binaryFolder = $server[0].DirectoryName
& $server[0].FullName --version
if ($LASTEXITCODE) { throw 'The standalone CPU runtime could not start on Windows.' }
Get-VerifiedFile "https://registry.ollama.ai/v2/library/phi4-mini/blobs/sha256:$modelSha" (Join-Path $binaryFolder 'phi.gguf') $modelSha
Move-Item -LiteralPath $binaryFolder -Destination $runtime

$env:CLIPPS_LLAMA_SERVER = Join-Path $runtime 'llama-server.exe'
$env:CLIPPS_LLAMA_MODEL = Join-Path $runtime 'phi.gguf'
$env:CLIPPS_LLAMA_GPU_LAYERS = '0'
$env:HF_HOME = Join-Path $stable 'hf-home'
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
if ($RunCpuBenchmark) {
    & $python -B (Join-Path $root 'tools\phase27_pc_benchmark.py') (Join-Path $root 'phase28-cpu.json')
    if ($LASTEXITCODE) { throw 'The CPU inference benchmark failed.' }
}
Write-Host "Verified CPU runtime and model staged to $runtime. FFmpeg: $($ffmpeg.Source)"
