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
$path = Join-Path $desktop 'CLIPPS.lnk'
$shortcut = $shell.CreateShortcut($path)
$arguments = '-X utf8 "' + $launcher + '"'
if ((Test-Path -LiteralPath $path -PathType Leaf) -and
    $shortcut.TargetPath -eq $target -and $shortcut.Arguments -ceq $arguments -and
    $shortcut.WorkingDirectory -eq $Destination) { return }
$shortcut.TargetPath = $target
$shortcut.Arguments = $arguments
$shortcut.WorkingDirectory = $Destination
$shortcut.Description = 'Open the offline CLIPPS studio'
$shortcut.Save()
