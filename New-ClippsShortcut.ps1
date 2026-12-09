param([Parameter(Mandatory=$true)][string] $Destination)

$ErrorActionPreference = 'Stop'
$desktop = [Environment]::GetFolderPath('DesktopDirectory')
if (!$desktop -or !(Test-Path -LiteralPath $desktop -PathType Container)) {
    throw 'Windows did not report an available Desktop folder.'
}
$target = Join-Path $Destination '.venv\Scripts\python.exe'
$launcher = Join-Path $Destination 'Launch-ClippsPreview.py'
if (!(Test-Path -LiteralPath $target -PathType Leaf) -or !(Test-Path -LiteralPath $launcher -PathType Leaf)) {
    throw 'The CLIPPS preview launcher is missing.'
}
$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut((Join-Path $desktop 'CLIPPS.lnk'))
$shortcut.TargetPath = $target
$shortcut.Arguments = '-X utf8 "' + $launcher + '"'
$shortcut.WorkingDirectory = $Destination
$shortcut.Description = 'Open the offline CLIPPS studio'
$shortcut.Save()
