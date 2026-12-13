<#
.SYNOPSIS
    IT Management Suite - फ्रंटएंड बिल्ड करा
.DESCRIPTION
    React फ्रंटएंड ची प्रोडक्शन बिल्ड तयार करते
#>

$ErrorActionPreference = "Stop"

Write-Host "=== फ्रंटएंड बिल्ड सुरू ===" -ForegroundColor Cyan

$frontendPath = Join-Path $PSScriptRoot "..\..\frontend"
$distPath = Join-Path $frontendPath "dist"

# Node.js तपासा
if (-not (Get-Command node -ErrorAction SilentlyContinue)) {
    Write-Host "Node.js आढळले नाही!" -ForegroundColor Red
    exit 1
}

Write-Host "Node.js आवृत्ती: $(node --version)" -ForegroundColor Green
Write-Host "npm आवृत्ती: $(npm --version)" -ForegroundColor Green

# फ्रंटएंड डिरेक्टरीमध्ये जा
Set-Location $frontendPath

# निर्भरतांची स्थापना
Write-Host "निर्भरतांची स्थापना करत आहे..." -ForegroundColor Yellow
npm ci --prefer-offline --no-audit --no-fund 2>&1 | Out-Null

# प्रोडक्शन बिल्ड
Write-Host "प्रोडक्शन बिल्ड तयार करत आहे..." -ForegroundColor Yellow
npm run build 2>&1 | ForEach-Object { Write-Host $_ }

# बिल्ड तपासा
if (Test-Path $distPath) {
    $fileCount = (Get-ChildItem $distPath -Recurse -File).Count
    $totalSize = (Get-ChildItem $distPath -Recurse -File | Measure-Object -Property Length -Sum).Sum / 1MB
    Write-Host "बिल्ड पूर्ण झाले! फाईल्स: $fileCount, आकार: $([math]::Round($totalSize, 2)) MB" -ForegroundColor Green
} else {
    Write-Host "बिल्ड अयशस्वी!" -ForegroundColor Red
    exit 1
}

Write-Host "=== फ्रंटएंड बिल्ड पूर्ण ===" -ForegroundColor Cyan