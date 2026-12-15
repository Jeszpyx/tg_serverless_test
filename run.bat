@echo off
setlocal
cd /d "%~dp0math_bot"

if not exist ".venv\Scripts\activate.bat" (
  echo [.venv not found in math_bot] Create it first:
  echo   cd math_bot
  echo   python -m venv .venv
  echo   .venv\Scripts\pip install -r requirements.txt
  exit /b 1
)

call ".venv\Scripts\activate.bat"
python -m bot
