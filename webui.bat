@echo off
setlocal EnableExtensions

cd /d "%~dp0" || exit /b 1
set "ROOT=%CD%"
set "PYTHONPATH=%ROOT%"

echo ***** Project root: %ROOT% *****

if not exist "config.toml" (
  if exist "config.example.toml" (
    copy /y "config.example.toml" "config.toml" >nul
    echo [ok] Created config.toml from config.example.toml — edit API keys and paths as needed.
  ) else (
    echo [warn] config.toml missing and config.example.toml not found.
  )
)

rem Hugging Face mirror (e.g. in China) — uncomment if downloads fail:
rem set HF_ENDPOINT=https://hf-mirror.com

set "ST_ARGS=run .\webui\Main.py --browser.gatherUsageStats=False --server.enableCORS=True"

where uv >nul 2>&1
if errorlevel 1 goto NO_UV

if exist "pyproject.toml" (
  echo [uv] uv sync ^(pyproject.toml^)...
  uv sync
  if errorlevel 1 exit /b 1
  echo [uv] Starting Streamlit...
  uv run streamlit %ST_ARGS%
  goto :END
)

if not exist "requirements.txt" (
  echo [error] requirements.txt not found.
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo [uv] Creating .venv...
  uv venv
  if errorlevel 1 exit /b 1
)

echo [uv] Ensuring dependencies from requirements.txt...
uv pip install -r requirements.txt --python ".venv\Scripts\python.exe"
if errorlevel 1 exit /b 1

echo [uv] Starting Streamlit...
".venv\Scripts\python.exe" -m streamlit %ST_ARGS%
goto :END

:NO_UV
echo [warn] uv not found in PATH. Trying an existing interpreter...
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -m streamlit %ST_ARGS%
  goto :END
)
if exist "Scripts\python.exe" (
  echo [warn] Using project-root Scripts\python.exe ^(embedded/legacy venv layout^).
  "Scripts\python.exe" -m streamlit %ST_ARGS%
  goto :END
)
echo [error] Install uv: https://docs.astral.sh/uv/getting-started/installation/
echo         Or create .venv and: pip install -r requirements.txt
exit /b 1

:END
endlocal
