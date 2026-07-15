@echo off
setlocal

set "APP_NAME=MochiPacmanFrog"
set "PYTHONNOUSERSITE=1"
set "PYTHONUSERBASE=%~dp0.pyuserbase"

if not exist "%PYTHONUSERBASE%" mkdir "%PYTHONUSERBASE%"

python -m PyInstaller ^
  --noconfirm ^
  --clean ^
  --windowed ^
  --onefile ^
  --name "%APP_NAME%" ^
  --add-data "spritesheet.webp;." ^
  frog_screen_pet.py

echo.
echo Built dist\%APP_NAME%.exe
