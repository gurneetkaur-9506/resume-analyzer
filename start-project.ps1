# start-project.ps1 - Reliable startup script for Synchro project
# This script handles port management, process cleanup, and reliable startup

[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'

Write-Host "=== Synchro Project Startup ===" -ForegroundColor Green
Write-Host "Starting automated setup and launch..." -ForegroundColor Cyan

# Configuration
$backendPorts = 8000..8010
$frontendPort = 8080
$projectRoot = $PSScriptRoot
$venvPath = Join-Path $projectRoot ".venv"
$venvActivate = Join-Path $venvPath "Scripts\Activate.ps1"
$venvPython = Join-Path $venvPath "Scripts\python.exe"
$backendDir = Join-Path $projectRoot "backend"
$frontendDir = Join-Path $projectRoot "syncro-your-career-matchmaker"

# Temporary files for verification
$checkPackagesScript = Join-Path $projectRoot "temp_check_packages.py"
$checkModuleScript = Join-Path $projectRoot "temp_check_module.py"

function Write-Step {
    param([string]$Message)
    Write-Host "[$((Get-Date).ToString('HH:mm:ss'))] $Message" -ForegroundColor Yellow
}

function Write-Success {
    param([string]$Message)
    Write-Host "[$((Get-Date).ToString('HH:mm:ss'))] [OK] $Message" -ForegroundColor Green
}

function Write-Error {
    param([string]$Message)
    Write-Host "[$((Get-Date).ToString('HH:mm:ss'))] [ERROR] $Message" -ForegroundColor Red
}

function Test-PortFree {
    param([int]$Port)
    try {
        $connection = Get-NetTCPConnection -LocalPort $Port -ErrorAction Stop | Where-Object { $_.State -eq 'Listen' }
        return $null -eq $connection
    } catch {
        return $true
    }
}

function Kill-ProcessOnPort {
    param([int]$Port, [string]$ProcessName = $null)
    Write-Step "Checking port $Port for processes..."
    try {
        $connections = Get-NetTCPConnection -LocalPort $Port -ErrorAction Stop | Where-Object { $_.State -eq 'Listen' }
        if ($connections) {
            foreach ($conn in $connections) {
                $process = Get-Process -Id $conn.OwningProcess -ErrorAction SilentlyContinue
                if ($process -and (-not $ProcessName -or $process.ProcessName -eq $ProcessName)) {
                    Write-Step "Killing $($process.ProcessName) (PID: $($process.Id)) on port $Port"
                    Stop-Process -Id $process.Id -Force -ErrorAction SilentlyContinue
                }
            }
            Write-Success "Cleaned up processes on port $Port"
        } else {
            Write-Success "Port $Port is free"
        }
    } catch {
        Write-Success "Port $Port is free (no listeners found)"
    }
}

# Step 1: Kill ghost Node processes on frontend port
Write-Step "Step 1: Killing ghost Node processes on port $frontendPort"
Kill-ProcessOnPort -Port $frontendPort -ProcessName "node"

# Step 2: Kill stale backend processes on ports 8000-8010
Write-Step "Step 2: Killing stale backend processes on ports 8000-8010"
foreach ($port in $backendPorts) {
    Kill-ProcessOnPort -Port $port
}

# Step 3: Find available backend port
Write-Step "Step 3: Finding available backend port"
$backendPort = $null
foreach ($port in $backendPorts) {
    if (Test-PortFree -Port $port) {
        $backendPort = $port
        break
    }
}

if (-not $backendPort) {
    Write-Error "No available ports found in range 8000-8010"
    exit 1
}

Write-Success "Selected backend port: $backendPort"

# Step 4: Find available frontend port (starting from 8080)
Write-Step "Step 4: Finding available frontend port"
$selectedFrontendPort = $null
for ($port = $frontendPort; $port -le ($frontendPort + 10); $port++) {
    if (Test-PortFree -Port $port) {
        $selectedFrontendPort = $port
        break
    }
}

if (-not $selectedFrontendPort) {
    Write-Error "No available ports found near $frontendPort"
    exit 1
}

if ($selectedFrontendPort -ne $frontendPort) {
    Write-Host "   Note: Using alternative frontend port $selectedFrontendPort (preferred $frontendPort occupied)" -ForegroundColor Yellow
}

Write-Success "Selected frontend port: $selectedFrontendPort"

# Step 5: Activate virtual environment
Write-Step "Step 5: Activating Python virtual environment"
if (-not (Test-Path $venvActivate)) {
    Write-Error "Virtual environment not found at $venvActivate"
    Write-Host "   Run: python -m venv .venv" -ForegroundColor Yellow
    exit 1
}

try {
    & $venvActivate
    Write-Success "Virtual environment activated"
} catch {
    Write-Error "Failed to activate virtual environment: $_"
    exit 1
}

# Step 6: Verify Python packages
Write-Step "Step 6: Verifying Python packages"

# Create temporary check script
$checkScriptContent = @(
    'import sys'
    'try:'
    '    import groq'
    '    import PyPDF2'
    '    import docx'
    '    import pytesseract'
    '    from PIL import Image'
    '    print("SUCCESS: All required packages are installed")'
    '    sys.exit(0)'
    'except ImportError as e:'
    '    print(f"ERROR: Missing package - {e}")'
    '    sys.exit(1)'
)
$checkScriptContent | Out-File -FilePath $checkPackagesScript -Encoding UTF8

try {
    $result = & $venvPython $checkPackagesScript 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Success "All required Python packages are installed"
    } else {
        Write-Error "Missing Python packages: $result"
        Write-Host "   Run: pip install -r backend/requirements.txt" -ForegroundColor Yellow
        exit 1
    }
} catch {
    Write-Error "Failed to check packages: $_"
    exit 1
} finally {
    Remove-Item $checkPackagesScript -ErrorAction SilentlyContinue
}

# Step 7: Verify backend module
Write-Step "Step 7: Verifying backend module 'app.main'"

# Create temporary check script
$checkScriptContent = @(
    'import sys'
    'import os'
    'sys.path.insert(0, os.path.join(os.path.dirname(__file__), "backend"))'
    'try:'
    '    import importlib.util'
    '    spec = importlib.util.spec_from_file_location("app.main", os.path.join(os.path.dirname(__file__), "backend", "app", "main.py"))'
    '    if spec is None or spec.loader is None:'
    '        print("ERROR: Cannot find app.main module")'
    '        sys.exit(1)'
    '    print("SUCCESS: Backend module ''app.main'' can be located")'
    '    sys.exit(0)'
    'except Exception as e:'
    '    print(f"ERROR: Cannot locate app.main - {e}")'
    '    sys.exit(1)'
)
$checkScriptContent | Out-File -FilePath $checkModuleScript -Encoding UTF8

try {
    Push-Location $projectRoot
    $result = & $venvPython $checkModuleScript 2>&1
    Pop-Location
    if ($LASTEXITCODE -eq 0) {
        Write-Success "Backend module 'app.main' is valid"
    } else {
        Write-Error "Backend module issue: $result"
        exit 1
    }
} catch {
    Write-Error "Failed to verify backend module: $_"
    exit 1
} finally {
    Remove-Item $checkModuleScript -ErrorAction SilentlyContinue
}

# Step 8: Start backend
Write-Step "Step 8: Starting FastAPI backend on port $backendPort"
try {
    $backendCommand = "cd '$backendDir'; & '$venvActivate'; & '$venvPython' -m uvicorn app.main:app --reload --host 0.0.0.0 --port $backendPort"
    Start-Process -FilePath "powershell.exe" -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-Command", $backendCommand -WindowStyle Normal
    Write-Success "Backend startup initiated in new window"
} catch {
    Write-Error "Failed to start backend: $_"
    exit 1
}

# Step 9: Wait for backend readiness
Write-Step "Step 9: Waiting for backend to be ready"
$maxWait = 30
$waited = 0
$ready = $false

while ($waited -lt $maxWait -and -not $ready) {
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:$backendPort/" -TimeoutSec 2 -ErrorAction Stop
        if ($response.StatusCode -eq 200) {
            $ready = $true
        }
    } catch {
        Start-Sleep -Seconds 2
        $waited += 2
    }
}

if (-not $ready) {
    Write-Error "Backend failed to start within $maxWait seconds"
    Write-Host "   Check the backend PowerShell window for errors" -ForegroundColor Yellow
    exit 1
}

Write-Success "Backend is ready and responding"

# Step 10: Start frontend
Write-Step "Step 10: Starting React frontend on port $selectedFrontendPort"
try {
    $env:VITE_API_BASE_URL = "http://127.0.0.1:$backendPort"
    $frontendCommand = "$env:VITE_API_BASE_URL='http://127.0.0.1:$backendPort'; cd '$frontendDir'; npm run dev -- --port $selectedFrontendPort"
    Start-Process -FilePath "powershell.exe" -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-Command", $frontendCommand -WindowStyle Normal
    Write-Success "Frontend startup initiated in new window"
} catch {
    Write-Error "Failed to start frontend: $_"
    exit 1
}

# Step 11: Wait for frontend and open browser
Write-Step "Step 11: Waiting for frontend and opening browser"
Start-Sleep -Seconds 5

try {
    Start-Process "http://localhost:$selectedFrontendPort"
    Write-Success "Browser opened to http://localhost:$selectedFrontendPort"
} catch {
    Write-Host "   Could not open browser automatically. Please visit http://localhost:$selectedFrontendPort manually" -ForegroundColor Yellow
}

# Final status
Write-Host ""
Write-Host "=== Synchro Started Successfully! ===" -ForegroundColor Green
Write-Host "Backend API: http://localhost:$backendPort" -ForegroundColor Cyan
Write-Host "Frontend UI: http://localhost:$selectedFrontendPort" -ForegroundColor Cyan
Write-Host "API Base URL: http://127.0.0.1:$backendPort" -ForegroundColor Cyan
Write-Host ""
Write-Host "Both services are running in separate PowerShell windows." -ForegroundColor White
Write-Host "Close the windows to stop the services." -ForegroundColor White

exit 0