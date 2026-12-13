<#
.SYNOPSIS
    IT Management Suite - Windows सेव्हा तयार करा
.DESCRIPTION
    बैकएंड, सेलेरी वर्कर, सेलेरी बीट, फ्रंटएंड यांची Windows सेव्हा तयार करते
#>

$ErrorActionPreference = "Stop"

$installDir = Join-Path $env:ProgramFiles "IT Management Suite"
$pythonExe = (Get-Command python -ErrorAction SilentlyContinue).Source
$nodeExe = (Get-Command node -ErrorAction SilentlyContinue).Source

Write-Host "=== Windows सेव्हा तयार करत आहे ===" -ForegroundColor Cyan

# NSSM (Non-Sucking Service Manager) डाउनलोड करा
function Ensure-NSSM {
    $nssmPath = Join-Path $installDir "nssm.exe"
    if (Test-Path $nssmPath) {
        return $nssmPath
    }

    Write-Host "NSSM डाउनलोड करत आहे..." -ForegroundColor Yellow
    $nssmUrl = "https://github.com/nssm/nssm/releases/download/v2.24/nssm-2.24.zip"
    $tempZip = [System.IO.Path]::GetTempFileName() + ".zip"
    Invoke-WebRequest -Uri $nssmUrl -OutFile $tempZip
    Expand-Archive -Path $tempZip -DestinationPath (Join-Path $installDir "nssm-temp") -Force
    Copy-Item (Join-Path $installDir "nssm-temp\win64\nssm.exe") $nssmPath
    Remove-Item (Join-Path $installDir "nssm-temp") -Recurse -Force
    Remove-Item $tempZip -Force
    return $nssmPath
}

$nssm = Ensure-NSSM

# सेव्हा तयार करणारा फंक्शन
function Create-Service {
    param(
        [string]$Name,
        [string]$DisplayName,
        [string]$Description,
        [string]$Executable,
        [string]$Arguments,
        [string]$WorkingDirectory,
        [string[]]$Dependencies = @(),
        [string]$User = "LocalSystem"
    )

    Write-Host "सेव्हा तयार करत आहे: $DisplayName" -ForegroundColor Yellow

    # सेव्हा इंस्टॉल करा
    & $nssm install $Name $Executable $Arguments
    & $nssm set $Name AppDirectory $WorkingDirectory
    & $nssm set $Name DisplayName $DisplayName
    & $nssm set $Name Description $Description
    & $nssm set $Name Start SERVICE_AUTO_START
    & $nssm set $Name AppStdout (Join-Path $installDir "logs\$Name.out.log")
    & $nssm set $Name AppStderr (Join-Path $installDir "logs\$Name.err.log")
    & $nssm set $Name AppRotateFiles 1
    & $nssm set $Name AppRotateBytes 10485760

    if ($Dependencies.Count -gt 0) {
        & $nssm set $Name DependOnService ($Dependencies -join " ")
    }

    if ($User -ne "LocalSystem") {
        & $nssm set $Name ObjectName $User
    }

    # लॉग डिरेक्टरी तयार करा
    New-Item -ItemType Directory -Force -Path (Join-Path $installDir "logs") | Out-Null

    Write-Host "सेव्हा तयार झाली: $Name" -ForegroundColor Green
}

# 1. बैकएंड API सेव्हा
Create-Service `
    -Name "ITMS-Backend" `
    -DisplayName "IT Management Suite - Backend API" `
    -Description "FastAPI बैकएंड सर्व्हर" `
    -Executable $pythonExe `
    -Arguments "-m uvicorn app.main:app --host 0.0.0.0 --port 8000" `
    -WorkingDirectory (Join-Path $installDir "backend") `
    -Dependencies @("postgresql-x64-15", "Redis")

# 2. सेलेरी वर्कर सेव्हा
Create-Service `
    -Name "ITMS-CeleryWorker" `
    -DisplayName "IT Management Suite - Celery Worker" `
    -Description "बॅकग्राउंड टास्क प्रोसेसर" `
    -Executable $pythonExe `
    -Arguments "-m celery -A app.tasks.celery_app worker --loglevel=info --concurrency=4" `
    -WorkingDirectory (Join-Path $installDir "backend") `
    -Dependencies @("ITMS-Backend", "Redis")

# 3. सेलेरी बीट (शेड्यूलर) सेव्हा
Create-Service `
    -Name "ITMS-CeleryBeat" `
    -DisplayName "IT Management Suite - Celery Beat" `
    -Description "आवर्ती टास्क शेड्यूलर" `
    -Executable $pythonExe `
    -Arguments "-m celery -A app.tasks.celery_app beat --loglevel=info" `
    -WorkingDirectory (Join-Path $installDir "backend") `
    -Dependencies @("ITMS-CeleryWorker", "Redis")

# 4. फ्रंटएंड सेव्हा (Node.js)
Create-Service `
    -Name "ITMS-Frontend" `
    -DisplayName "IT Management Suite - Frontend" `
    -Description "React फ्रंटएंड डेव्हलपमेंट सर्व्हर" `
    -Executable $nodeExe `
    -Arguments (Join-Path $installDir "frontend\dist") `
    -WorkingDirectory (Join-Path $installDir "frontend") `
    -Dependencies @("ITMS-Backend")

# 5. फ्लॉवर (मॉनिटरिंग) सेव्हा - वैकल्पिक
Create-Service `
    -Name "ITMS-Flower" `
    -DisplayName "IT Management Suite - Flower Monitor" `
    -Description "Celery मॉनिटरिंग डॅशबोर्ड" `
    -Executable $pythonExe `
    -Arguments "-m celery -A app.tasks.celery_app flower --port=5555" `
    -WorkingDirectory (Join-Path $installDir "backend") `
    -Dependencies @("ITMS-CeleryWorker", "Redis")

Write-Host "=== सर्व सेव्हा तयार झाली ===" -ForegroundColor Green

# सेव्हा सुरू करा
$services = @("ITMS-Backend", "ITMS-CeleryWorker", "ITMS-CeleryBeat", "ITMS-Frontend", "ITMS-Flower")
foreach ($svc in $services) {
    Write-Host "सेव्हा सुरू करत आहे: $svc" -ForegroundColor Yellow
    Start-Service $svc -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 2
    $status = (Get-Service $svc -ErrorAction SilentlyContinue).Status
    Write-Host "$svc स्थिती: $status" -ForegroundColor Green
}