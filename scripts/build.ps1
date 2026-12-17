$ErrorActionPreference = "Stop"
$py = Join-Path (Split-Path $PSScriptRoot -Parent) ".venv\Scripts\python.exe"
& $py -m stillsea build @args
if ($LASTEXITCODE) { throw "Release build failed" }
