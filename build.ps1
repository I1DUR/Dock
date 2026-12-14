# Build Dock.exe with PyInstaller (onefile, windowed). Output: dist\Dock.exe
$ErrorActionPreference = 'Continue'  # PyInstaller logs to stderr; rely on exit codes
$root = $PSScriptRoot

# Interpreter search order: $env:DOCK_PYTHON, .venv in the repo,
# ..\.venv-build next to the repo, then python on PATH.
$py = $null
if ($env:DOCK_PYTHON) {
    $py = $env:DOCK_PYTHON
} else {
    foreach ($cand in @((Join-Path $root '.venv\Scripts\python.exe'),
                        (Join-Path $root '..\.venv-build\Scripts\python.exe'))) {
        if (Test-Path -LiteralPath $cand) { $py = (Resolve-Path -LiteralPath $cand).Path; break }
    }
    if (-not $py) {
        $cmd = Get-Command python -ErrorAction SilentlyContinue
        if ($cmd) { $py = $cmd.Source }
    }
}
if (-not $py) { throw 'No Python interpreter found (set $env:DOCK_PYTHON)' }
Write-Host "Using Python: $py"

& $py (Join-Path $root 'tools\make_icon.py')
if ($LASTEXITCODE -ne 0) { throw 'make_icon failed' }
& $py (Join-Path $root 'tools\restore_icons.py')
if ($LASTEXITCODE -ne 0) { throw 'restore_icons failed' }
& $py -m PyInstaller --noconfirm --clean --distpath (Join-Path $root 'dist') --workpath (Join-Path $root 'build') (Join-Path $root 'Dock.spec')
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller failed' }
Write-Host "Built $(Join-Path $root 'dist\Dock.exe')"
