param([string]$Python = "python")
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
& $Python -I -X utf8 -u (Join-Path $root "src\stillsea\wizard\host.py") --setup-only --batch
if ($LASTEXITCODE) { throw "Local environment setup failed. See the startup log." }
