param([switch]$Offline)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$env:PYTHONUTF8 = '1'
$env:PYTHONPATH = Join-Path $root 'src'
$env:UV_CACHE_DIR = Join-Path $root '.cache/uv'
$before = (Get-FileHash 'uv.lock' -Algorithm SHA256).Hash
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) { throw 'Install uv first; see docs/SETUP_WINDOWS.md' }
if ($Offline) { $env:UV_OFFLINE = 'true' }
& uv venv --python 3.12 --allow-existing .venv-annotation
if ($LASTEXITCODE -ne 0) { throw 'Creating the Windows environment failed' }
& uv pip sync --python .venv-annotation/Scripts/python.exe requirements/annotation-windows.lock.txt
if ($LASTEXITCODE -ne 0) { throw 'Installing the annotation lock failed' }
if ((Get-FileHash 'uv.lock' -Algorithm SHA256).Hash -ne $before) { throw 'Registered uv.lock changed' }
& .venv-annotation/Scripts/python.exe scripts/verify_annotation_environment.py
if ($LASTEXITCODE -ne 0) { throw 'Runtime verification failed' }
Write-Output 'Ready. Import artifacts, then run scripts/verify_environment.ps1. No models installed.'
