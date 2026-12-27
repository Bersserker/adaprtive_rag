# Первый запуск на Windows 11

Цель — продолжить инфраструктуру этапа3.2 без повторного retrieval или этапа3.
Нужны Git, Python3.12 x64, uv, VS Code по желанию и установленный NVIDIA driver
для локального LM Studio. GPU/PyTorch не нужны для ручного UI/QA/импорта.
Исходные окружения Ubuntu **не копировать**.

## Код и окружение

Текущие изменения находятся в рабочем дереве; remote автоматически не обновлялся.
Перед клонированием перенесите изменения через собственный commit/push либо
используйте подготовленный source overlay, как описано в MIGRATION.md.

```powershell
git -c core.autocrlf=false clone https://github.com/Bersserker/adaprtive_rag.git adaptive-rag
Set-Location adaptive-rag
# Если remote ещё не содержит принятую текущую версию — примените проверенный
# stage32-source.zip поверх ЭТОГО СВЕЖЕГО clone по docs/MIGRATION.md.
.\scripts\setup_windows.ps1
```

Скрипт создаёт `.venv-annotation` через uv и устанавливает
`requirements/annotation-windows.lock.txt`. Старые lock файлы не меняются.
Windows lock содержит прежние41 версии плюс необходимую pytest colorama0.4.6,
которая обнаружена при cross-platform resolve. Зависимости устанавливаются
заново; weights/torch/CUDA runtime не устанавливаются. Если PowerShell запрещает
скрипты политикой организации, выполните команды ниже вручную; не ослабляйте
системную политику без оснований:

```powershell
$env:PYTHONUTF8='1'
$env:PYTHONPATH=(Join-Path (Get-Location) 'src')
$env:UV_CACHE_DIR=(Join-Path (Get-Location) '.cache/uv')
uv venv --python 3.12 --allow-existing .venv-annotation
uv pip sync --python .venv-annotation/Scripts/python.exe requirements/annotation-windows.lock.txt
```

Зависимости разрешены для win_amd64/Python3.12, но настоящий Windows runtime
и RTX5070 требуют проверки на целевой машине — текущие Linux тесты этого не
доказывают. [uv lock переносим](https://docs.astral.sh/uv/guides/projects/), но
основной зарегистрированный lock сохраняется как вход этапа3. Фактический новый
annotation runtime описан отдельным Windows lock. Makefile требует POSIX shell,
для native PowerShell не использовать make; команды Python приведены напрямую.

## Артефакты и проверка

Скопируйте `stage32-artifacts.zip` и его `.manifest.json`, сравните SHA-256 с
отправителем и импортируйте (фактический хеш читается из sidecar):

```powershell
$expected=(Get-Content 'D:\transfer\stage32-artifacts.manifest.json' -Raw | ConvertFrom-Json).archive_sha256
(Get-FileHash 'D:\transfer\stage32-artifacts.zip' -Algorithm SHA256).Hash.ToLower()
.\.venv-annotation\Scripts\python.exe scripts/import_artifacts.py --archive 'D:\transfer\stage32-artifacts.zip' --sha256 $expected
.\scripts\verify_environment.ps1
$env:PYTHONPATH='src'
.\.venv-annotation\Scripts\python.exe -m adaptive_rag.annotation32 init
```

Импорт проверяет все члены архива, исходный experiment fingerprint, registered
code/protocol hashes, corpus revision и stage31 tasks. Он не перезаписывает
несовпадающие существующие файлы. Новая `.gitattributes` закрепляет LF для text;
CRLF в registered файлах нарушит hashes. Не renormalize dataset/package вручную.

`verify_environment.ps1` показывает версии Python/SQLite/Streamlit, timezone,
GPU/driver/VRAM из nvidia-smi, hashes. Optional `-CheckTorch` только проверяет
уже существующую отдельную retrieval среду; PyTorch не устанавливает.
Основной uv.lock содержит Windows torch wheel и Linux-only CUDA dependency
markers, но это не доказывает CUDA в Windows wheel. Для будущего retrieval
нужен отдельный согласованный runtime и реальная CUDA tensor операция на5070.
Сейчас не выполняйте `make stage2/stage3` или установку новых нейронных runtime.
Справка: [официальный PyTorch installer](https://pytorch.org/get-started/locally/),
[NVIDIA Blackwell guidance](https://forums.developer.nvidia.com/t/software-migration-guide-for-nvidia-blackwell-rtx-gpus-a-guide-to-cuda-12-8-pytorch-tensorrt-and-llama-cpp/321330).

## Рабочее место человека

```powershell
$env:PYTHONPATH='src'
$env:PYTHONUTF8='1'
.\.venv-annotation\Scripts\python.exe -m streamlit run src/adaptive_rag/annotation32/app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
```

Откройте127.0.0.1:8501, выберите calibration, задайте reviewer_A. Правила,
сохранение/resume/skip/export и счётчики — [WORKFLOW.md](annotation/stage32/WORKFLOW.md).

## API и продолжение

```powershell
Copy-Item .env.example .env  # только если .env ещё отсутствует; не перезаписывать секреты
notepad .env
.\.venv-annotation\Scripts\python.exe scripts/check_llm_api.py --models-only --output artifacts/annotation/stage32/models-001.json
# В .env укажите точный id из /models и реальный SHA-256/revision.
.\.venv-annotation\Scripts\python.exe scripts/check_llm_api.py --limit 5 --output artifacts/annotation/stage32/preflight-001.json
.\.venv-annotation\Scripts\python.exe -m adaptive_rag.annotation32 calibrate --preflight artifacts/annotation/stage32/preflight-001.json --limit 5
```

Полная инструкция сервера и 252-pair calibration — [LM_STUDIO.md](annotation/stage32/LM_STUDIO.md).
Тесты на целевой машине после импорта:

```powershell
.\.venv-annotation\Scripts\python.exe -m ruff check src tests scripts
.\.venv-annotation\Scripts\python.exe -m pytest -q
```

Audit закрыт до freeze; stage4, test split, production и Graded Oracle не разрешены.
