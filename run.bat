@echo off
cd /d "%~dp0"
where uv >nul 2>nul
if errorlevel 1 (
  echo uv was not found on PATH. Install it from https://docs.astral.sh/uv/
  exit /b 1
)

uv run python manage.py runserver 127.0.0.1:8000
