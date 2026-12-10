@echo off
REM Double-click to preview the website locally.
REM Pages use root paths (/assets/..., /solutions/...), so they must be served
REM over http:// - opening index.html directly (file:///) will not load styles or links.
cd /d "%~dp0"
set PORT=8000
echo Starting iQrix website at http://localhost:%PORT%/
echo Close this window to stop the server.
start "" http://localhost:%PORT%/
python -m http.server %PORT%
if errorlevel 1 (
  echo.
  echo Python was not found. Install it from https://www.python.org/downloads/
  pause
)
