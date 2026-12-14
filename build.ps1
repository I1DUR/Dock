# Build Dock.exe with PyInstaller (onefile, windowed). Output: dist\Dock.exe
# Python: set $env:DOCK_PYTHON to pick an interpreter. Otherwise build.ps1 looks for a
# .venv in the repo folder, then a .venv-build in the folder above the repo, then "python" on PATH.
$ErrorActionPreference = 'Continue'  # PyInstaller logs to stderr; rely on exit codes
$root = $PSScriptRoot
$py = $env:DOCK_PYTHON
if (-not $py) {
    foreach ($cand in @((Join-Path $root '.venv\Scripts\python.exe'),
                        (Join-Path (Split-Path -Parent $root) '.venv-build\Scripts\python.exe'))) {
        if (Test-Path $cand) { $py = $cand; break }
    }
}
if (-not $py) { $py = 'python' }

& $py (Join-Path $root 'tools\make_icon.py')
if ($LASTEXITCODE -ne 0) { throw 'make_icon failed' }
& $py (Join-Path $root 'tools\restore_icons.py')
if ($LASTEXITCODE -ne 0) { throw 'restore_icons failed' }
& $py -m PyInstaller --noconfirm --clean --distpath (Join-Path $root 'dist') --workpath (Join-Path $root 'build') (Join-Path $root 'Dock.spec')
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller failed' }
Write-Host "Built $(Join-Path $root 'dist\Dock.exe')"
