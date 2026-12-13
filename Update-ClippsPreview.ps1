[CmdletBinding(SupportsShouldProcess)]
param([string] $Destination = 'E:\CLIPPS-Preview')

$ErrorActionPreference = 'Stop'
$target = (Resolve-Path -LiteralPath $Destination).ProviderPath
$source = (Resolve-Path -LiteralPath $PSScriptRoot).ProviderPath
$settings = Join-Path $target 'preview-settings.json'
$runtime = Join-Path $target '.venv\Scripts\python.exe'
if ($target -eq $source -or !(Test-Path -LiteralPath $settings -PathType Leaf) -or
    !(Test-Path -LiteralPath $runtime -PathType Leaf)) {
    throw 'Run this updater from the extracted release and point it at an installed CLIPPS preview.'
}
$config = Get-Content -LiteralPath $settings -Raw | ConvertFrom-Json
$port = [int]$config.port
if ($port -lt 1024 -or $port -gt 65535) { throw 'Invalid installed preview port.' }
$files = 'studio.html','workspace.py','webapp.py','Start-ClippsPreview.ps1','Launch-ClippsPreview.py','composition.py','story.py','story_hooks.py','captions_professional.py','editorial.py','motion_graphics.py','editorial_memory.py','feedback_interpreter.py','feedback_runtime.py'
foreach ($file in $files) {
    if (!(Test-Path -LiteralPath (Join-Path $source $file) -PathType Leaf)) {
        throw "The update archive is missing $file."
    }
}
if (!$PSCmdlet.ShouldProcess($target, 'Back up and update the CLIPPS studio files')) { return }
$client = New-Object System.Net.Sockets.TcpClient
try {
    try { $client.Connect('127.0.0.1', $port) } catch [System.Net.Sockets.SocketException] {}
    if ($client.Connected) {
        throw "Stop the preview on port $port before updating. Let any active job finish first."
    }
} finally { $client.Dispose() }

$backup = Join-Path $target ('update-backup-' + [Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $backup | Out-Null
foreach ($file in $files) {
    $installed = Join-Path $target $file
    if (Test-Path -LiteralPath $installed -PathType Leaf) {
        Copy-Item -LiteralPath $installed -Destination (Join-Path $backup $file)
    }
}
try {
    foreach ($file in $files) {
        Copy-Item -LiteralPath (Join-Path $source $file) -Destination (Join-Path $target $file) -Force
    }
    & (Join-Path $target 'Start-ClippsPreview.ps1') -VerifyOnly
    & (Join-Path $source 'New-ClippsShortcut.ps1') -Destination $target
} catch {
    foreach ($file in $files) {
        $original = Join-Path $backup $file
        $installed = Join-Path $target $file
        if (Test-Path -LiteralPath $original -PathType Leaf) {
            Copy-Item -LiteralPath $original -Destination $installed -Force
        } elseif (Test-Path -LiteralPath $installed -PathType Leaf) {
            Remove-Item -LiteralPath $installed
        }
    }
    throw "Update verification failed. Previous app files were restored from $backup. $($_.Exception.Message)"
}
Write-Output "CLIPPS updated. Backup: $backup"
Write-Output 'Open CLIPPS from the Windows Desktop.'
