@echo off
setlocal DisableDelayedExpansion
set "PYLAUNCHER_ALLOW_INSTALL="
set "PYTHON_MANAGER_AUTOMATIC_INSTALL=false"
set "ENTRY=%~dp0src\stillsea\wizard\host.py"
if not exist "%ENTRY%" goto incomplete
if exist "%~dp0.venv\Scripts\python.exe" (
  "%~dp0.venv\Scripts\python.exe" -I -X utf8 "%ENTRY%" --python-test >nul 2>&1
  if not errorlevel 1 goto local
)
python.exe -I -X utf8 "%ENTRY%" --python-test >nul 2>&1
if not errorlevel 1 goto system
for %%V in (3.14 3.13 3.12) do (
  py.exe -%%V -I -X utf8 "%ENTRY%" --python-test >nul 2>&1
  if not errorlevel 1 (
    set "VER=%%V"
    goto launcher
  )
)
echo StillSea needs CPython x64 3.12-3.14 with pip and venv.
echo https://www.python.org/downloads/windows/
echo Enable PATH in the installer or install the Python launcher. Reopen Start StillSea.cmd.
echo See README.zh-CN.md for help. No project setup was run.
goto failed
:incomplete
echo Extract the entire StillSea ZIP to a writable folder first.
:failed
if "%~1"=="" pause
exit /b 2
:local
"%~dp0.venv\Scripts\python.exe" -I -X utf8 -u "%ENTRY%" %*
goto done
:system
python.exe -I -X utf8 -u "%ENTRY%" %*
goto done
:launcher
py.exe -%VER% -I -X utf8 -u "%ENTRY%" %*
:done
set "result=%errorlevel%"
if not "%result%"=="0" if "%~1"=="" pause
exit /b %result%
