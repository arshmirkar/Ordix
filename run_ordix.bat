@echo off
setlocal
set "USB_ROOT=%~dp0"

:: 1. Locate Python (Portable USB first, then system Python for GitHub clones)
set "PY_BIN="
if exist "%USB_ROOT%tools\python\pythonw.exe" (
    set "PY_BIN=%USB_ROOT%tools\python\pythonw.exe"
) else if exist "%USB_ROOT%coder\python-3.14.10-embed-amd64\pythonw.exe" (
    set "PY_BIN=%USB_ROOT%coder\python-3.14.10-embed-amd64\pythonw.exe"
) else (
    where pythonw >nul 2>&1
    if not errorlevel 1 (
        set "PY_BIN=pythonw"
    ) else (
        where python >nul 2>&1
        if not errorlevel 1 set "PY_BIN=python"
    )
)

if not defined PY_BIN (
    echo [ORDIX] Python not found. Install Python 3.10+ and run: pip install -r requirements.txt
    pause
    exit /b 1
)

:: 2. Select llama.cpp backend based on hardware (or optional CLI argument)
set "LLAMA_BIN="
if /I "%~1"=="cuda" (
    if exist "%USB_ROOT%tools\llama-cuda\llama-server.exe" set "LLAMA_BIN=%USB_ROOT%tools\llama-cuda\llama-server.exe"
) else if /I "%~1"=="vulkan" (
    if exist "%USB_ROOT%tools\llama-vulkan\llama-server.exe" set "LLAMA_BIN=%USB_ROOT%tools\llama-vulkan\llama-server.exe"
) else (
    nvidia-smi >nul 2>&1
    if not errorlevel 1 (
        if exist "%USB_ROOT%tools\llama-cuda\llama-server.exe" set "LLAMA_BIN=%USB_ROOT%tools\llama-cuda\llama-server.exe"
    )
    if not defined LLAMA_BIN (
        if exist "%USB_ROOT%tools\llama-vulkan\llama-server.exe" set "LLAMA_BIN=%USB_ROOT%tools\llama-vulkan\llama-server.exe"
    )
)

set "ORDIX_LLAMA_SERVER=%LLAMA_BIN%"

:: 3. Launch ORDIX UI
cd /d "%USB_ROOT%"
start "" "%PY_BIN%" "%USB_ROOT%run_ordix.py"
