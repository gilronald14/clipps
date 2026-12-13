param(
    [Parameter(Mandatory = $true)][string]$Python,
    [switch]$OutcomeReasoning,
    [ValidateRange(0, 99)][int]$GpuLayers = 0
)

$ErrorActionPreference = 'Stop'
$checkout = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$ownerInstall = [IO.Path]::GetFullPath('E:\CLIPPS-Preview')
if ($checkout.Equals($ownerInstall, [StringComparison]::OrdinalIgnoreCase) -or
    $checkout.StartsWith($ownerInstall + '\', [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Run this launcher from an isolated Phase 26 checkout.'
}

$runtime = Join-Path $checkout 'runtime'
$env:CLIPPS_LLAMA_SERVER = (Resolve-Path -LiteralPath (Join-Path $runtime 'llama-server.exe')).Path
$env:CLIPPS_LLAMA_MODEL = (Resolve-Path -LiteralPath (Join-Path $runtime 'phi.gguf')).Path
$env:CLIPPS_LLAMA_GPU_LAYERS = [string]$GpuLayers
$env:CLIPPS_EXPERIMENTAL_FEEDBACK = '1'
$env:CLIPPS_EXPERIMENTAL_FEEDBACK_AUTO = '0'
$env:CLIPPS_FEEDBACK_BACKEND = 'managed'
$env:CLIPPS_FEEDBACK_REASONING = if ($OutcomeReasoning) { 'outcome' } else { '' }
$env:CLIPPS_PROJECTS = Join-Path $checkout 'phase26-isolated-projects'
$env:SHORTSMITH_PORT = '8776'
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'

# Invoke this launcher in a dedicated PowerShell process.
& $Python -B (Join-Path $checkout 'webapp.py')
exit $LASTEXITCODE
