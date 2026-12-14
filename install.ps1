# Install dist\Dock.exe to %USERPROFILE%\Apps\Dock and create Start menu + desktop shortcuts.
# No admin rights needed. Pass -Launch to start Dock afterwards.
param([switch]$Launch)
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$src = Join-Path $root 'dist\Dock.exe'
$dir = Join-Path $env:USERPROFILE 'Apps\Dock'
$exe = Join-Path $dir 'Dock.exe'
if (-not (Test-Path $src)) { throw "Build first: $src not found" }

# Stop a running copy of the installed Dock (only that exe) so it can be replaced.
Get-Process Dock -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $exe } | Stop-Process -Force
Start-Sleep -Milliseconds 500

New-Item -ItemType Directory -Force -Path $dir | Out-Null
Copy-Item $src $exe -Force

$shell = New-Object -ComObject WScript.Shell
$links = @(
    (Join-Path ([Environment]::GetFolderPath('Programs')) 'Dock.lnk'),
    (Join-Path ([Environment]::GetFolderPath('Desktop')) 'Dock.lnk')
)
foreach ($l in $links) {
    $s = $shell.CreateShortcut($l)
    $s.TargetPath = $exe
    $s.WorkingDirectory = $dir
    $s.IconLocation = "$exe,0"
    $s.Description = 'Dock - floating macOS-style dock'
    $s.Save()
    Write-Host "Shortcut: $l"
}
# Keep an existing "Start with Windows" shortcut pointing at the installed exe.
$startup = Join-Path ([Environment]::GetFolderPath('Startup')) 'Dock.lnk'
if (Test-Path $startup) {
    $s = $shell.CreateShortcut($startup); $s.TargetPath = $exe; $s.WorkingDirectory = $dir; $s.IconLocation = "$exe,0"; $s.Save()
}
Write-Host "Installed $exe"
if ($Launch) { Start-Process -FilePath $exe -WorkingDirectory $dir }
