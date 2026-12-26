@echo off
rem Starts Claims Knowledge Hub on Windows without Docker.
rem Options are passed on, for example:  .\start.cmd --prepare
setlocal
cd /d "%~dp0"
if exist "backend\.venv\Scripts\python.exe" (
  "backend\.venv\Scripts\python.exe" start.py %*
  goto done
)
where uv >nul 2>nul && (
  uv run --no-project --python 3.13 python start.py %*
  goto done
)
where py >nul 2>nul && (
  py -3 start.py %*
  goto done
)
where python >nul 2>nul && (
  python start.py %*
  goto done
)
echo Python was not found. Install Python 3.11 or newer from https://www.python.org/downloads/
cmd /c exit 1
:done
set "code=%errorlevel%"
if not "%code%"=="0" pause
exit /b %code%
