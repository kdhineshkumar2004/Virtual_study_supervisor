@echo off
echo ===================================================
echo   Building Study Supervisor Standalone Windows Executable
echo ===================================================

REM Check Python installation
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo Error: Python is not installed or not added to PATH.
    exit /b 1
)

REM Install required dependencies
echo Installing requirements...
python -m pip install -r requirements.txt

REM Clean previous build artifacts
echo Cleaning previous builds...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

REM Run PyInstaller
echo Packaging with PyInstaller...
python -m PyInstaller ^
    --noconfirm ^
    --onedir ^
    --windowed ^
    --name "StudySupervisor" ^
    --icon "assets/icon.ico" ^
    --add-data "assets;assets" ^
    --add-data "study_supervisor;study_supervisor" ^
    --hidden-import "plyer.platforms.win.notification" ^
    --hidden-import "PIL._tkinter_finder" ^
    main.py

if %errorlevel% equ 0 (
    echo.
    echo ===================================================
    echo BUILD SUCCESSFUL!
    echo Executable located at: dist\StudySupervisor\StudySupervisor.exe
    echo ===================================================
) else (
    echo.
    echo Build failed with error code %errorlevel%.
)

pause
