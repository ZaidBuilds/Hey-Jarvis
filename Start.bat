@echo off
setlocal
echo ==========================================
echo       JARVIS AUTOMATED STARTUP SCRIPT     
echo ==========================================
echo.

set "PROJECT_ROOT=%~dp0"+
cd /d "%PROJECT_ROOT%"

set "VENV_DIR=%PROJECT_ROOT%.venv-win"
set "PYTHON_EXE=%VENV_DIR%\Scripts\python.exe"
set "PIP_EXE=%VENV_DIR%\Scripts\pip.exe"
set "RUNTIME_REQS=%PROJECT_ROOT%requirements-runtime.txt"
set "RUN_MODE=dashboard"

if /I "%~1"=="dashboard" (
    set "RUN_MODE=dashboard"
    shift
) else if /I "%~1"=="service" (
    set "RUN_MODE=service"
    shift
) else if /I "%~1"=="verify" (
    set "RUN_MODE=verify"
    shift
)

:: 1. Setup Virtual Environment if missing
if not exist "%PYTHON_EXE%" (
    echo [1/3] No virtual environment found. Creating one at .venv-win...
    python -m venv "%VENV_DIR%"
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment! Make sure Python is installed.
        pause
        exit /b 1
    )
) else (
    echo [1/3] Virtual environment detected.
)

:: 2. Fast check for core packages
if exist "%VENV_DIR%\.req_ready" goto skip_install

echo [2/3] Verifying core packages...
"%PYTHON_EXE%" -m pip install --upgrade pip setuptools wheel --quiet
if exist "%RUNTIME_REQS%" (
    "%PYTHON_EXE%" -m pip install -r "%RUNTIME_REQS%" --quiet
) else (
    "%PYTHON_EXE%" -m pip install "Eel>=0.17.0" "PyYAML>=6.0.2" "psutil>=5.9.0" "google-generativeai>=0.8.4" --quiet
)
if errorlevel 1 (
    echo [ERROR] Failed to install dependencies.
    pause
    exit /b 1
)
    "%PYTHON_EXE%" -m pip install psutil google-generativeai --quiet
    echo Done > "%VENV_DIR%\.req_ready"
)

:skip_install
if errorlevel 1 (
    echo     Warning: optional runtime extras could not be installed.
    echo     Jarvis can still start, but some cloud or system metrics features may be limited.
)

if exist "requirements.txt" (
    echo     Legacy requirements.txt detected.
    echo     Skipping full legacy dependency install during automated startup.
    echo     Use manual setup if you need optional desktop, audio, or experimental extras.
)

:: 3. Launch Jarvis runtime
echo [3/3] Starting Jarvis in %RUN_MODE% mode...
echo.
set "PYTHONPATH=%PROJECT_ROOT%"
"%PYTHON_EXE%" -m scripts.run --mode %RUN_MODE% %*

if errorlevel 1 (
    echo.
    echo [ERROR] Jarvis exited with an error. Please review the logs above.
    pause
)
