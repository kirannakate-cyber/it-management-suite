<#
.SYNOPSIS
    IT Management Suite - Windows सेव्हा हटवा
.DESCRIPTION
    NSSM द्वारे तयार केलेली सर्व Windows सेव्हा हटवते
#>

$ErrorActionPreference = "Continue"

$installDir = Join-Path $env:ProgramFiles "IT Management Suite"
$nssmPath = Join-Path $installDir "nssm.exe"

Write-Host "=== Windows सेव्हा हटवत आहे ===" -ForegroundColor Cyan

$services = @(
    "ITMS-Flower",
    "ITMS-Frontend",
    "ITMS-CeleryBeat",
    "ITMS-CeleryWorker",
    "ITMS-Backend"
)

foreach ($svc in $services) {
    Write-Host "सेव्हा हटवत आहे: $svc" -ForegroundColor Yellow

    # सेव्हा थांबवा
    try {
        Stop-Service $svc -Force -ErrorAction SilentlyContinue
        Start-Sleep -Seconds 2
    } catch {}

    # NSSM द्वारे हटवा
    if (Test-Path $nssmPath) {
        & $nssm stop $svc
        & $nssm remove $svc confirm
    } else {
        # sc delete द्वारे हटवा
        sc.exe delete $svc 2>$null
    }

    Write-Host "सेव्हा हटवली: $svc" -ForegroundColor Green
}

# लॉग फाईल्स हटवा
$logDir = Join-Path $installDir "logs"
if (Test-Path $logDir) {
    Remove-Item $logDir -Recurse -Force -ErrorAction SilentlyContinue
}

Write-Host "=== सर्व सेव्हा यशस्वीरित्या हटवली ===" -ForegroundColor Green