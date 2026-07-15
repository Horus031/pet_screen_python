@echo off
setlocal
set "PYTHON=C:\Users\Dell\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
set "SCRIPT=%~dp0frog_screen_pet.py"
"%PYTHON%" "%SCRIPT%" %*
