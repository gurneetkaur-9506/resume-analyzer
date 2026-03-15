@echo off
REM Test script runner for Synchro API
REM This batch file activates the virtual environment and runs the test

echo Activating virtual environment...
cd "c:\Users\Dell\Desktop\resume analyzer\backend"
call venv\Scripts\activate.bat

echo Running test script...
python "..\test_api.py"

echo.
echo Test completed. Press any key to exit...
pause > nul