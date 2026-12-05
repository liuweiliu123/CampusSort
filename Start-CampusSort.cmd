@echo off
setlocal
cd /d "%~dp0"
where node >nul 2>nul
if errorlevel 1 (
  echo Please install Node.js 22 or newer, then try again.
  pause
  exit /b 1
)
echo Open http://127.0.0.1:4410/ in your browser. Keep this window open.
node scripts\serve.mjs
if errorlevel 1 pause
endlocal
