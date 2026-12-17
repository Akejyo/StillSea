$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
$py = Join-Path $root ".venv\Scripts\python.exe"
$env:PYTHONUTF8 = "1"
& $py -m stillsea doctor
if ($LASTEXITCODE) { throw "Preflight failed" }
& $py -m unittest discover -s (Join-Path $root "tests\unit") -v
if ($LASTEXITCODE) { throw "Protocol or analysis test failed" }
& $py (Join-Path $root "tests\integration\smoke.py")
if ($LASTEXITCODE) { throw "Integration failed" }
& $py (Join-Path $root "tests\integration\playlist.py")
if ($LASTEXITCODE) { throw "Playlist tests failed" }
