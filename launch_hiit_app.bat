@echo off
title HIIT Workout AI
echo.
echo  Starting HIIT Workout AI...
echo  Your browser will open automatically.
echo  Keep this window open while using the app.
echo  Close this window to stop the app.
echo.

:: Move into the hiit_app folder (relative to this script's location)
cd /d "%~dp0hiit_app"

:: ── Try common virtual environment locations ─────────────────────────────────

:: 1. venv in the user's home directory  (most likely given your setup)
if exist "%USERPROFILE%\venv\Scripts\streamlit.exe" (
    "%USERPROFILE%\venv\Scripts\streamlit.exe" run app.py
    goto :done
)

:: 2. venv named 'venv' inside the project folder
if exist "%~dp0venv\Scripts\streamlit.exe" (
    "%~dp0venv\Scripts\streamlit.exe" run app.py
    goto :done
)

:: 3. venv named '.venv' inside the project folder
if exist "%~dp0.venv\Scripts\streamlit.exe" (
    "%~dp0.venv\Scripts\streamlit.exe" run app.py
    goto :done
)

:: 4. venv named 'env' inside the project folder
if exist "%~dp0env\Scripts\streamlit.exe" (
    "%~dp0env\Scripts\streamlit.exe" run app.py
    goto :done
)

:: 5. Fall back to whatever 'streamlit' is on the system PATH
echo  (No virtual environment found - using system Python)
streamlit run app.py

:done
echo.
echo  App stopped. Press any key to close this window.
pause > nul
