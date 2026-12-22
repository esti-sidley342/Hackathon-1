@echo off
rem Starts the Meal Planner desktop app (double-click this file).
cd /d "%~dp0"
set "PY="
for %%P in ("%USERPROFILE%\anaconda3\python.exe" "%LOCALAPPDATA%\anaconda3\python.exe" "C:\ProgramData\anaconda3\python.exe" "%USERPROFILE%\miniconda3\python.exe") do if not defined PY if exist %%P set "PY=%%~P"
if not defined PY set "PY=py"
echo Using Python: %PY%
"%PY%" -c "import customtkinter, PIL, matplotlib" 2>nul || (
  echo Installing the packages the desktop app needs...
  "%PY%" -m pip install customtkinter pillow matplotlib seaborn pandas
)
echo Opening Meal Planner...
"%PY%" desktop_app.py
if errorlevel 1 pause
