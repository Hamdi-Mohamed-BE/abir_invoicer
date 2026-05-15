@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

where uv >nul 2>nul
if errorlevel 1 (
  echo uv was not found on PATH. Install it from https://docs.astral.sh/uv/
  exit /b 1
)

echo [1/3] uv sync
uv sync
if errorlevel 1 exit /b 1

echo [2/3] makemigrations
uv run python manage.py makemigrations
if errorlevel 1 exit /b 1

echo [3/3] migrate
uv run python manage.py migrate
if errorlevel 1 exit /b 1

echo.
echo Done. Create an admin user next:
echo   createsuperuser.bat
echo   ^(or: uv run python manage.py createsuperuser^)
echo Then start the app:
echo   run.bat
exit /b 0
