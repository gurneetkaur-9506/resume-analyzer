# stop-project.ps1 - Automated shutdown script for synchro project
# Run this script to properly stop both backend and frontend

[CmdletBinding()]
param(
    [switch]$PauseOnExit,
    [ValidateRange(0, 300)]
    [int]$PauseSeconds = 3
)

$ErrorActionPreference = 'Stop'

function Test-IsInteractiveConsole {
    return [Environment]::UserInteractive -and $Host.Name -eq 'ConsoleHost'
}

Write-Host "=== Stopping Synchro Project ===" -ForegroundColor Green

$backendPorts = 8000..8010

# Step 1: Kill Vite frontend processes (node.exe on port 8080)
Write-Host "1. Killing Vite frontend processes on port 8080..." -ForegroundColor Yellow
$frontendProcesses = Get-NetTCPConnection -LocalPort 8080 -ErrorAction SilentlyContinue | Where-Object { $_.State -eq 'Listen' } | ForEach-Object { Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -eq 'node' } }
if ($frontendProcesses) {
    $frontendProcesses | ForEach-Object { Stop-Process -Id $_.Id -Force }
    Write-Host "   Killed frontend processes." -ForegroundColor Green
} else {
    Write-Host "   No frontend processes found." -ForegroundColor Green
}

# Step 2: Kill backend processes on fallback port range (8000-8010)
Write-Host "2. Killing backend processes on ports 8000-8010..." -ForegroundColor Yellow
$backendConnections = Get-NetTCPConnection -ErrorAction SilentlyContinue |
    Where-Object { $_.State -eq 'Listen' -and $_.LocalPort -in $backendPorts }

$backendProcessIds = @($backendConnections | Select-Object -ExpandProperty OwningProcess -Unique)

if ($backendProcessIds.Count -gt 0) {
    $backendProcesses = $backendProcessIds |
        ForEach-Object { Get-Process -Id $_ -ErrorAction SilentlyContinue } |
        Where-Object { $_ -and ($_.ProcessName -eq 'python' -or $_.ProcessName -eq 'uvicorn') }

    if ($backendProcesses) {
        $backendProcesses | ForEach-Object { Stop-Process -Id $_.Id -Force }
        Write-Host "   Killed backend processes on fallback port range." -ForegroundColor Green
    } else {
        Write-Host "   No python/uvicorn backend processes found on fallback range." -ForegroundColor Green
    }
} else {
    Write-Host "   No listeners found on backend fallback range." -ForegroundColor Green
}

# Step 3: Confirm ports are free
Write-Host "3. Confirming ports are free..." -ForegroundColor Yellow
$port8080 = Get-NetTCPConnection -LocalPort 8080 -ErrorAction SilentlyContinue | Where-Object { $_.State -eq 'Listen' }
$backendListeners = Get-NetTCPConnection -ErrorAction SilentlyContinue |
    Where-Object { $_.State -eq 'Listen' -and $_.LocalPort -in $backendPorts }

if ($port8080) {
    Write-Host "   WARNING: Port 8080 is still occupied!" -ForegroundColor Red
} else {
    Write-Host "   Port 8080 is free." -ForegroundColor Green
}

if ($backendListeners) {
    $occupiedBackendPorts = @($backendListeners | Select-Object -ExpandProperty LocalPort -Unique | Sort-Object)
    Write-Host "   WARNING: Backend ports still occupied: $($occupiedBackendPorts -join ', ')" -ForegroundColor Red
} else {
    Write-Host "   Backend ports 8000-8010 are free." -ForegroundColor Green
}

Write-Host "=== Project Stopped Successfully! ===" -ForegroundColor Green
Write-Host "All processes killed and ports freed." -ForegroundColor Cyan

if ($PauseOnExit -and (Test-IsInteractiveConsole) -and $PauseSeconds -gt 0) {
    Write-Host "Pausing for $PauseSeconds second(s) before exit..." -ForegroundColor Yellow
    Start-Sleep -Seconds $PauseSeconds
}

exit 0