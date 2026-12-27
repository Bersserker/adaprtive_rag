param([switch]$CheckTorch)
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
$env:PYTHONUTF8 = '1'
$env:PYTHONPATH = (Join-Path (Get-Location) 'src')
& .venv-annotation/Scripts/python.exe scripts/verify_annotation_environment.py --artifacts
if ($LASTEXITCODE -ne 0) { throw 'Annotation environment check failed' }
if (Get-Command nvidia-smi -ErrorAction SilentlyContinue) {
    & nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv
    if ($LASTEXITCODE -ne 0) { throw 'NVIDIA driver check failed' }
} else { Write-Warning 'nvidia-smi not found. Manual UI needs no GPU; check GPU/driver before local LLM.' }

if ($CheckTorch) {
    if (-not (Test-Path '.venv/Scripts/python.exe')) { throw 'Optional retrieval environment absent; stage 3.2 does not need PyTorch' }
    & .venv/Scripts/python.exe -c 'import torch; print(torch.__version__, torch.version.cuda); assert torch.cuda.is_available(); print(torch.cuda.get_device_name()); print(torch.cuda.get_arch_list()); x=torch.ones(8).cuda(); print((x+x).cpu()); torch.cuda.synchronize()'
    if ($LASTEXITCODE -ne 0) { throw 'Optional PyTorch CUDA operation failed; do not claim compatibility' }
}
Write-Output 'Checks complete. LM Studio/model performance still requires its API preflight.'
