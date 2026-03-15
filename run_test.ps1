# Test script runner for Synchro API
# This script activates the virtual environment and runs the test

# Change to the backend directory
Set-Location "c:\Users\Dell\Desktop\resume analyzer\backend"

# Activate virtual environment
& ".\venv\Scripts\Activate.ps1"

# Run the test script
& python "..\test_api.py"