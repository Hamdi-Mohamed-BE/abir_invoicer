@echo off
setlocal EnableDelayedExpansion
cd /d "%~dp0"

echo Checking Python...
call :AppendPythonDirsToPath
call :PythonAvailable
if not errorlevel 1 goto HavePy

:NeedPy
where winget >nul 2>nul
if errorlevel 1 (
  echo winget was not found. Install Python from https://www.python.org/downloads/ ^
  checking "Add python.exe to PATH", then run this script again.
  exit /b 1
)
echo Installing Python ^(3.12^) with winget...
winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
if errorlevel 1 exit /b 1

echo Refreshing PATH for this session...
call :AppendPythonDirsToPath
call :PythonAvailable
if not errorlevel 1 goto HavePy
echo Python was installed but is not usable in this terminal yet.
echo Close this window, open a new one, run pre-install.bat again, then install.bat.
exit /b 1

:HavePy
echo Checking uv...
where uv >nul 2>nul
if errorlevel 1 goto InstallUv
uv --version >nul 2>nul
if errorlevel 1 goto InstallUv
goto DoneUv

:InstallUv
echo Installing uv ^(standalone^)...
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "& { [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; Invoke-RestMethod https://astral.sh/uv/install.ps1 ^| Invoke-Expression }"
if errorlevel 1 exit /b 1

REM uv installer commonly adds %%USERPROFILE%%\.local\bin
set "LOCAL_BIN=%USERPROFILE%\.local\bin"
if exist "%LOCAL_BIN%\uv.exe" set "PATH=%LOCAL_BIN%;%PATH%"

where uv >nul 2>nul
if errorlevel 1 (
  echo uv.exe was installed but is not on PATH in this session.
  echo Add "%LOCAL_BIN%" to your user PATH ^(or reopen the terminal^) and run this script again.
  exit /b 1
)
uv --version
if errorlevel 1 exit /b 1

:DoneUv
echo.
echo pre-install.bat finished successfully.
echo Next: install.bat
exit /b 0

:PythonAvailable
where py >nul 2>nul
if errorlevel 1 goto PY_try_exe
py -3 -c "import sys" >nul 2>nul
if errorlevel 1 goto PY_try_exe
exit /b 0
:PY_try_exe
where python >nul 2>nul
if errorlevel 1 exit /b 1
python -c "import sys" >nul 2>nul
exit /b %errorlevel%

:AppendPythonDirsToPath
for /f "delims=" %%D in ('dir /b /ad "%LocalAppData%\Programs\Python\Python3*" 2^>nul') do (
  set "PYTHON_DIR=%LocalAppData%\Programs\Python\%%D"
  if exist "!PYTHON_DIR!\python.exe" (
    set "PATH=!PYTHON_DIR!;!PYTHON_DIR!\Scripts;%PATH%"
  )
)
exit /b 0
