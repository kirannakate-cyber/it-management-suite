<#
.SYNOPSIS
    IT Management Suite - इंस्टॉलर बिल्ड करा (setup.exe)
.DESCRIPTION
    NSIS वापरून setup.exe तयार करते
.NOTES
    पूर्वापेक्षा: NSIS 3.0+ इंस्टॉल केलेले असावे
    डाउनलोड: https://nsis.sourceforge.io/Download
#>

$ErrorActionPreference = "Stop"

Write-Host "=== IT Management Suite - इंस्टॉलर बिल्ड करत आहे ===" -ForegroundColor Cyan

# पथ सेट करा
$scriptDir = $PSScriptRoot
$projectRoot = Join-Path $scriptDir "..\.."
$installerDir = Join-Path $projectRoot "installer"
$nsiFile = Join-Path $installerDir "ITManagementSuite.nsi"
$outputExe = Join-Path $projectRoot "ITManagementSuite-Setup.exe"

# NSIS तपासा
$nsisPath = "C:\Program Files (x86)\NSIS\makensis.exe"
if (-not (Test-Path $nsisPath)) {
    $nsisPath = "C:\Program Files\NSIS\makensis.exe"
}
if (-not (Test-Path $nsisPath)) {
    Write-Host "NSIS आढळले नाही! कृपया NSIS इंस्टॉल करा." -ForegroundColor Red
    Write-Host "डाउनलोड: https://nsis.sourceforge.io/Download" -ForegroundColor Yellow
    exit 1
}

Write-Host "NSIS आढळले: $nsisPath" -ForegroundColor Green

# असेट्स डिरेक्टरी तयार करा
$assetsDir = Join-Path $installerDir "assets"
New-Item -ItemType Directory -Force -Path $assetsDir | Out-Null

# आइकॉन तयार करा (जर नसेल तर)
$iconPath = Join-Path $assetsDir "icon.ico"
if (-not (Test-Path $iconPath)) {
    Write-Host "आइकॉन तयार करत आहे..." -ForegroundColor Yellow
    # एक साधा आइकॉन तयार करा PowerShell द्वारे
    Add-Type -AssemblyName System.Drawing
    $bitmap = New-Object System.Drawing.Bitmap(256, 256)
    $graphics = [System.Drawing.Graphics]::FromImage($bitmap)
    $graphics.Clear([System.Drawing.Color]::FromArgb(14, 165, 233)) # Primary blue
    $font = New-Object System.Drawing.Font("Arial", 100, [System.Drawing.FontStyle]::Bold)
    $brush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::White)
    $graphics.DrawString("IT", $font, $brush, 40, 50)
    $bitmap.Save($iconPath, [System.Drawing.Imaging.ImageFormat]::Icon)
    $graphics.Dispose()
    $bitmap.Dispose()
    Write-Host "आइकॉन तयार झाले" -ForegroundColor Green
}

# लायसेंस फाईल तयार करा
$licenseFile = Join-Path $assetsDir "LICENSE.txt"
if (-not (Test-Path $licenseFile)) {
    @"
IT Management Suite - End User License Agreement

Copyright (c) 2024 IT Management Suite Team

This software is proprietary and confidential. Unauthorized copying,
distribution, or modification is strictly prohibited.

By installing this software, you agree to the terms and conditions
outlined in the full license agreement available at:
https://itmanagementsuite.com/license

This installer will install the following components:
- IT Management Suite Backend (FastAPI)
- IT Management Suite Frontend (React)
- IT Management Suite Agent
- Required dependencies (Python, Node.js, PostgreSQL, Redis)

For support, contact: support@itmanagementsuite.com
"@ | Out-File -FilePath $licenseFile -Encoding UTF8
}

# फ्रंटएंड बिल्ड करा (जर dist फोल्डर नसेल तर)
$frontendDist = Join-Path $projectRoot "frontend\dist"
if (-not (Test-Path $frontendDist)) {
    Write-Host "फ्रंटएंड बिल्ड आढळले नाही, बिल्ड करत आहे..." -ForegroundColor Yellow
    & powershell -ExecutionPolicy Bypass -File (Join-Path $scriptDir "scripts\build-frontend.ps1")
    if ($LASTEXITCODE -ne 0) {
        Write-Host "फ्रंटएंड बिल्ड अयशस्वी!" -ForegroundColor Red
        exit 1
    }
}

# NSIS इंस्टॉलर कंपाइल करा
Write-Host "NSIS इंस्टॉलर कंपाइल करत आहे..." -ForegroundColor Yellow
Write-Host "आउटपुट: $outputExe" -ForegroundColor Cyan

$cmd = "& `"$nsisPath`" `"$nsiFile`" /DOUTPUT `"$outputExe`""
Write-Host "कमांड: $cmd" -ForegroundColor Gray

Invoke-Expression $cmd

if ($LASTEXITCODE -eq 0 -and (Test-Path $outputExe)) {
    $size = (Get-Item $outputExe).Length / 1MB
    Write-Host "============================================" -ForegroundColor Green
    Write-Host "इंस्टॉलर यशस्वीरित्या तयार झाला!" -ForegroundColor Green
    Write-Host "फाईल: $outputExe" -ForegroundColor Green
    Write-Host "आकार: $([math]::Round($size, 2)) MB" -ForegroundColor Green
    Write-Host "============================================" -ForegroundColor Green

    # SHA256 हॅश जनरेट करा
    $hash = Get-FileHash -Algorithm SHA256 -Path $outputExe
    Write-Host "SHA256: $($hash.Hash)" -ForegroundColor Cyan
} else {
    Write-Host "इंस्टॉलर कंपाइल अयशस्वी!" -ForegroundColor Red
    exit 1
}