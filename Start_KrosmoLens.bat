@echo off
setlocal
cd /d "%~dp0"

set "PY_CMD="
set "PYW_CMD="

where py >nul 2>&1
if %errorlevel%==0 (
    set "PY_CMD=py -3"
    set "PYW_CMD=pyw -3"
) else (
    where python >nul 2>&1
    if %errorlevel%==0 (
        set "PY_CMD=python"
        where pythonw >nul 2>&1 && set "PYW_CMD=pythonw"
    )
)

if not defined PY_CMD (
    echo [KrosmoLens] Python 3 is not installed or not in PATH.
    echo Install Python 3 from https://www.python.org/downloads/ or use dist\KrosmoLens.exe.
    pause
    exit /b 1
)

%PY_CMD% -c "import PyQt5, PIL, numpy" >nul 2>&1
if not %errorlevel%==0 (
    echo [KrosmoLens] Installing dependencies from requirements.txt...
    %PY_CMD% -m pip install -r requirements.txt
    if not %errorlevel%==0 (
        echo [KrosmoLens] Failed to install dependencies. Run manually: pip install -r requirements.txt
        pause
        exit /b 1
    )
)

if defined PYW_CMD (
    start "" %PYW_CMD% "%~dp0KrosmoLens.pyw" %*
) else (
    start "" %PY_CMD% "%~dp0krosmolens.py" %*
)
exit /b 0
