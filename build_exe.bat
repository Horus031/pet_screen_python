@echo off
setlocal

set "APP_NAME=MochiPacmanFrog"
set "PROJECT_DIR=%~dp0"
set "PYTHON=%PROJECT_DIR%venv\Scripts\python.exe"

if not exist "%PYTHON%" set "PYTHON=python"

"%PYTHON%" -c "import PyInstaller" >nul 2>&1
if errorlevel 1 (
  echo ERROR: PyInstaller is not installed for "%PYTHON%".
  echo Install it with: "%PYTHON%" -m pip install -r requirements-build.txt
  exit /b 1
)

pushd "%PROJECT_DIR%"
"%PYTHON%" -m PyInstaller --noconfirm --clean MochiPacmanFrog.spec
if errorlevel 1 (
  set "BUILD_EXIT=%ERRORLEVEL%"
  popd
  echo ERROR: Build failed.
  exit /b %BUILD_EXIT%
)
popd

echo.
echo Built dist\%APP_NAME%.exe
exit /b 0
