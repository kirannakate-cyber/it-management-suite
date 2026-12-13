<#
.SYNOPSIS
    IT Management Suite - निर्भरतांची स्थापना
.DESCRIPTION
    Python, Node.js, PostgreSQL, Redis यांची स्थापना करते
.NOTES
    प्रशासक अधिकाराने चालवा
#>

param(
    [switch]$InstallPython = $true,
    [switch]$InstallNodeJS = $true,
    [switch]$InstallPostgres = $true,
    [switch]$InstallRedis = $true
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

# रंग परिभाषा
function Write-Log {
    param([string]$Message, [string]$Level = "INFO")
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    $color = switch ($Level) {
        "ERROR" { "Red" }
        "WARN"  { "Yellow" }
        "SUCCESS" { "Green" }
        default { "Cyan" }
    }
    Write-Host "[$timestamp] [$Level] $Message" -ForegroundColor $color
}

# प्रशासक अधिकार तपासा
if (-NOT ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole] "Administrator")) {
    Write-Log "हे स्क्रिप्ट प्रशासक अधिकाराने चालवले पाहिजे!" "ERROR"
    exit 1
}

Write-Log "=== IT Management Suite - निर्भरतांची स्थापना सुरू ===" "INFO"

# Chocolatey तपासा आणि इंस्टॉल करा
function Ensure-Chocolatey {
    if (-not (Get-Command choco -ErrorAction SilentlyContinue)) {
        Write-Log "Chocolatey आढळले नाही, इंस्टॉल करत आहे..." "INFO"
        Set-ExecutionPolicy Bypass -Scope Process -Force
        [System.Net.ServicePointManager]::SecurityProtocol = [System.Net.ServicePointManager]::SecurityProtocol -bor 3072
        iex ((New-Object System.Net.WebClient).DownloadString('https://community.chocolatey.org/install.ps1'))
        refreshenv
        Write-Log "Chocolatey इंस्टॉल झाले" "SUCCESS"
    } else {
        Write-Log "Chocolatey आधीच आढळले" "INFO"
    }
}

# Python इंस्टॉल करा
function Install-Python {
    if ($InstallPython) {
        Write-Log "Python 3.11+ तपासत आहे..." "INFO"
        $pythonPath = (Get-Command python -ErrorAction SilentlyContinue).Source
        if ($pythonPath -and (python --version 2>&1 | Select-String "3\.(1[1-9]|[2-9]\d)")) {
            Write-Log "Python आधीच इंस्टॉल आहे: $(python --version)" "SUCCESS"
            return
        }

        Write-Log "Python 3.11 इंस्टॉल करत आहे..." "INFO"
        choco install python --version=3.11.9 -y --no-progress
        refreshenv

        # pip अपग्रेड करा
        python -m pip install --upgrade pip -q
        Write-Log "Python इंस्टॉल झाले: $(python --version)" "SUCCESS"
    }
}

# Node.js इंस्टॉल करा
function Install-NodeJS {
    if ($InstallNodeJS) {
        Write-Log "Node.js 20 LTS तपासत आहे..." "INFO"
        $nodePath = (Get-Command node -ErrorAction SilentlyContinue).Source
        if ($nodePath -and (node --version | Select-String "v20\.")) {
            Write-Log "Node.js आधीच इंस्टॉल आहे: $(node --version)" "SUCCESS"
            return
        }

        Write-Log "Node.js 20 LTS इंस्टॉल करत आहे..." "INFO"
        choco install nodejs-lts --version=20.12.2 -y --no-progress
        refreshenv
        Write-Log "Node.js इंस्टॉल झाले: $(node --version)" "SUCCESS"
    }
}

# PostgreSQL इंस्टॉल करा
function Install-PostgreSQL {
    if ($InstallPostgres) {
        Write-Log "PostgreSQL 15 तपासत आहे..." "INFO"
        $pgPath = "C:\Program Files\PostgreSQL\15\bin\postgres.exe"
        if (Test-Path $pgPath) {
            Write-Log "PostgreSQL आधीच इंस्टॉल आहे" "SUCCESS"
            return
        }

        Write-Log "PostgreSQL 15 इंस्टॉल करत आहे..." "INFO"
        choco install postgresql15 --version=15.6.1 -y --no-progress --params '/Password:postgres /Port:5432'
        refreshenv

        # PATH मधील जोडा
        $pgBin = "C:\Program Files\PostgreSQL\15\bin"
        if ($env:PATH -notlike "*$pgBin*") {
            [Environment]::SetEnvironmentVariable("PATH", $env:PATH + ";$pgBin", "Machine")
        }

        Write-Log "PostgreSQL इंस्टॉल झाले" "SUCCESS"
    }
}

# Redis इंस्टॉल करा
function Install-Redis {
    if ($InstallRedis) {
        Write-Log "Redis तपासत आहे..." "INFO"
        $redisPath = "C:\Program Files\Redis\redis-server.exe"
        if (Test-Path $redisPath) {
            Write-Log "Redis आधीच इंस्टॉल आहे" "SUCCESS"
            return
        }

        Write-Log "Redis इंस्टॉल करत आहे..." "INFO"
        choco install redis-64 --version=3.2.100 -y --no-progress
        refreshenv
        Write-Log "Redis इंस्टॉल झाले" "SUCCESS"
    }
}

# मुख्य निष्पादन
try {
    Ensure-Chocolatey
    Install-Python
    Install-NodeJS
    Install-PostgreSQL
    Install-Redis

    Write-Log "=== सर्व निर्भरतांची स्थापना पूर्ण झाली ===" "SUCCESS"

    # आवृत्ती दाखवा
    Write-Log "इंस्टॉल केलेली आवृत्ती:" "INFO"
    Write-Log "Python: $(python --version)" "INFO"
    Write-Log "Node.js: $(node --version)" "INFO"
    Write-Log "npm: $(npm --version)" "INFO"
    Write-Log "PostgreSQL: $(psql --version)" "INFO"
    Write-Log "Redis: $(redis-server --version)" "INFO"

} catch {
    Write-Log "त्रुटी आली: $_" "ERROR"
    exit 1
}