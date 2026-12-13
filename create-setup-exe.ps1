<#
.SYNOPSIS
    IT Management Suite - संपूर्ण Setup.exe तयार करा
.DESCRIPTION
    7-Zip SFX (Self-Extracting) वापरून एका फाईलमध्ये सर्व घटक समाविष्ट करून setup.exe तयार करते
.NOTES
    पूर्वापेक्षा: 7-Zip इंस्टॉल केलेले असावे (https://7-zip.org/)
#>

$ErrorActionPreference = "Stop"

Write-Host "============================================" -ForegroundColor Cyan
Write-Host "IT Management Suite - Setup.exe तयार करत आहे" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan

# पथ सेट करा
$scriptDir = $PSScriptRoot
$projectRoot = Join-Path $scriptDir ".."
$installerDir = Join-Path $projectRoot "installer"
$outputDir = Join-Path $projectRoot "dist"
$outputExe = Join-Path $outputDir "ITManagementSuite-Setup.exe"
$sfxConfig = Join-Path $installerDir "config.txt"
$sevenZipSfx = Join-Path $installerDir "7z.sfx"

# 7-Zip तपासा
$sevenZip = "C:\Program Files\7-Zip\7z.exe"
if (-not (Test-Path $sevenZip)) {
    $sevenZip = "C:\Program Files (x86)\7-Zip\7z.exe"
}
if (-not (Test-Path $sevenZip)) {
    Write-Host "7-Zip आढळले नाही! कृपया इंस्टॉल करा: https://7-zip.org/" -ForegroundColor Red
    exit 1
}

Write-Host "7-Zip आढळले: $sevenZip" -ForegroundColor Green

# आउटपुट डिरेक्टरी तयार करा
New-Item -ItemType Directory -Force -Path $outputDir | Out-Null

# ========================================
# स्टेप 1: फ्रंटएंड बिल्ड करा
# ========================================
Write-Host "`n[1/6] फ्रंटएंड प्रोडक्शन बिल्ड तयार करत आहे..." -ForegroundColor Yellow
$frontendPath = Join-Path $projectRoot "frontend"
$frontendDist = Join-Path $frontendPath "dist"

Set-Location $frontendPath
if (-not (Test-Path $frontendDist) -or (Get-ChildItem $frontendDist -Recurse -File).Count -lt 10) {
    Write-Host "  निर्भरतांची स्थापना..." -ForegroundColor Gray
    npm ci --prefer-offline --no-audit --no-fund 2>&1 | Out-Null

    Write-Host "  प्रोडक्शन बिल्ड करत आहे..." -ForegroundColor Gray
    npm run build 2>&1 | ForEach-Object { Write-Host "  $_" }

    if (-not (Test-Path $frontendDist)) {
        Write-Host "  फ्रंटएंड बिल्ड अयशस्वी!" -ForegroundColor Red
        exit 1
    }
    Write-Host "  फ्रंटएंड बिल्ड पूर्ण!" -ForegroundColor Green
} else {
    Write-Host "  फ्रंटएंड बिल्ड आधीच विद्यमान" -ForegroundColor Green
}

# ========================================
# स्टेप 2: Python व्हील्स तयार करा (ऑफलाइन इंस्टॉलसाठी)
# ========================================
Write-Host "`n[2/6] Python व्हील्स तयार करत आहे..." -ForegroundColor Yellow
$wheelDir = Join-Path $installerDir "wheels"
New-Item -ItemType Directory -Force -Path $wheelDir | Out-Null

$backendReq = Join-Path $projectRoot "backend\requirements.txt"
if (Test-Path $backendReq) {
    Write-Host "  व्हील्स डाउनलोड करत आहे..." -ForegroundColor Gray
    pip download -r $backendReq -d $wheelDir --no-deps -q 2>&1 | Out-Null
    $wheelCount = (Get-ChildItem $wheelDir -Filter "*.whl").Count
    Write-Host "  $wheelCount व्हील्स तयार!" -ForegroundColor Green
}

# एजंट व्हील्स
$agentReq = Join-Path $projectRoot "agent\requirements.txt"
if (Test-Path $agentReq) {
    pip download -r $agentReq -d $wheelDir --no-deps -q 2>&1 | Out-Null
}

# ========================================
# स्टेप 3: 7z SFX मॉड्यूल तयार करा
# ========================================
Write-Host "`n[3/6] 7-Zip SFX मॉड्यूल तयार करत आहे..." -ForegroundColor Yellow

# 7z.sfx डाउनलोड करा (जर नसेल तर)
if (-not (Test-Path $sevenZipSfx)) {
    Write-Host "  7z.sfx डाउनलोड करत आहे..." -ForegroundColor Gray
    $sfxUrl = "https://www.7-zip.org/a/7z2301-extra.7z"
    $temp7z = Join-Path $env:TEMP "7z-extra.7z"
    Invoke-WebRequest -Uri $sfxUrl -OutFile $temp7z -UseBasicParsing
    & $sevenZip x $temp7z -o$installerDir -y 2>&1 | Out-Null
    # 7z.sfx कॉपी करा
    $sfxSource = Join-Path $installerDir "7z.sfx"
    if (Test-Path $sfxSource) {
        Copy-Item $sfxSource $sevenZipSfx -Force
        Write-Host "  7z.sfx तयार!" -ForegroundColor Green
    }
    Remove-Item $temp7z -Force -ErrorAction SilentlyContinue
    Remove-Item (Join-Path $installerDir "7z.dll") -Force -ErrorAction SilentlyContinue
    Remove-Item (Join-Path $installerDir "7zCon.sfx") -Force -ErrorAction SilentlyContinue
}

if (-not (Test-Path $sevenZipSfx)) {
    Write-Host "  7z.sfx आढळले नाही! मॅन्युअली डाउनलोड करा." -ForegroundColor Red
    exit 1
}

# ========================================
# स्टेप 4: SFX कॉन्फिगरेशन फाईल तयार करा
# ========================================
Write-Host "`n[4/6] SFX कॉन्फिगरेशन तयार करत आहे..." -ForegroundColor Yellow

$configContent = @"
;IT Management Suite - 7-Zip SFX Configuration
;==============================================

;संवाद बॉक्स शीर्षक
Title="IT Management Suite 1.0.0 - इंस्टॉलर"

;प्रारंभिक संवाद
BeginPrompt="IT Management Suite 1.0.0 इंस्टॉल करू इच्छिता?\n\nहे खालील घटक इंस्टॉल करेल:\n• बॅकएंड API (FastAPI + Python)\n• फ्रंटएंड (React + TypeScript)\n• लाइटवेट एजंट\n• PostgreSQL 15 डेटाबेस\n• Redis कॅश सर्व्हर\n• Windows सेव्हा (ऑटो-स्टार्ट)\n\nइंस्टॉलेशन सुरू करण्यासाठी 'Yes' क्लिक करा."

;निरस्त करणारा संवाद
CancelPrompt="इंस्टॉलेशन रद्द करू इच्छिता?"

;पूर्ण झाल्यावर
FinishMessage="IT Management Suite यशस्वीरित्या इंस्टॉल झाले!\n\nप्रवेश माहिती:\n• फ्रंटएंड: http://localhost:3000\n• बॅकएंड API: http://localhost:8000\n• API डॉक्युमेंटेशन: http://localhost:8000/docs\n• फ्लॉवर मॉनिटरिंग: http://localhost:5555\n\nलॉग इन क्रिडेन्शियल्स:\nयूजरनेम: admin\nपासवर्ड: Admin@123 (पहिल्यांदाच बदला)\n\nडेस्कटॉपवरचे आयकॉन किंवा स्टार्ट मेनू द्वारे ॲप्लिकेशन सुरू करा."

;निकालण्याचा पथ (रिक्त = ऑटो टेम्प)
ExtractPath=""

;ओव्हरराईट मोड
OverwriteMode="2"

;प्रशासक अधिकार मागा
RequestExecutionLevel="admin"

;रन आफ्टर एक्सट्रॅक्शन
RunProgram="install.cmd"

;आइकॉन (एम्बेड केलेले)
"@

$configContent | Out-File -FilePath $sfxConfig -Encoding UTF8
Write-Host "  कॉन्फिगरेशन तयार!" -ForegroundColor Green

# ========================================
# स्टेप 5: इंस्टॉलेशन स्क्रिप्ट तयार करा (install.cmd)
# ========================================
Write-Host "`n[5/6] इंस्टॉलेशन स्क्रिप्ट तयार करत आहे..." -ForegroundColor Yellow

$installScript = @"
@echo off
chcp 65001 >nul
title IT Management Suite - इंस्टॉलेशन

echo ============================================
echo  IT Management Suite 1.0.0 - इंस्टॉलेशन
echo ============================================
echo.

REM प्रशासक अधिकार तपासा
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo त्रुटी: प्रशासक अधिकार आवश्यक आहेत!
    echo कृपया 'Run as administrator' म्हणून चालवा.
    pause
    exit /b 1
)

set INSTALL_DIR=%ProgramFiles%\IT Management Suite
set TEMP_DIR=%~dp0

echo इंस्टॉलेशन डिरेक्टरी: %INSTALL_DIR%
echo.

REM 1. फाईल्स कॉपी करा
echo [1/8] फाईल्स कॉपी करत आहे...
if not exist "%INSTALL_DIR%" mkdir "%INSTALL_DIR%"
xcopy /E /I /H /Y "%TEMP_DIR%backend" "%INSTALL_DIR%\backend\" >nul
xcopy /E /I /H /Y "%TEMP_DIR%frontend\dist" "%INSTALL_DIR%\frontend\" >nul
xcopy /E /I /H /Y "%TEMP_DIR%agent" "%INSTALL_DIR%\agent\" >nul
xcopy /E /I /H /Y "%TEMP_DIR%installer\scripts" "%INSTALL_DIR%\scripts\" >nul
xcopy /E /I /H /Y "%TEMP_DIR%wheels" "%INSTALL_DIR%\wheels\" >nul
copy /Y "%TEMP_DIR%docker-compose.yml" "%INSTALL_DIR%\" >nul
copy /Y "%TEMP_DIR%README.md" "%INSTALL_DIR%\" >nul
copy /Y "%TEMP_DIR%.env.example" "%INSTALL_DIR%\.env.example" >nul
echo फाईल्स कॉपी पूर्ण झाली.

REM 2. 7-Zip SFX मॉड्यूल कॉपी करा (नंतर सेव्हासाठी)
copy /Y "%TEMP_DIR%7z.sfx" "%INSTALL_DIR%\" >nul

REM 3. Python निर्भरतांची स्थापना
echo [2/8] Python निर्भरतांची स्थापना करत आहे...
cd /d "%INSTALL_DIR%\backend"
if exist wheels (
    pip install --no-index --find-links=..\wheels -r requirements.txt -q 2>nul
) else (
    pip install -r requirements.txt -q 2>nul
)
cd /d "%INSTALL_DIR%\agent"
if exist ..\wheels (
    pip install --no-index --find-links=..\wheels -r requirements.txt -q 2>nul
) else (
    pip install -r requirements.txt -q 2>nul
)
echo Python निर्भरतांची स्थापना पूर्ण.

REM 4. PostgreSQL तपासा/इंस्टॉल करा
echo [3/8] PostgreSQL तपासत आहे...
set PG_PATH=C:\Program Files\PostgreSQL\15\bin\postgres.exe
if not exist "%PG_PATH%" (
    echo PostgreSQL आढळले नाही. Chocolatey द्वारे इंस्टॉल करत आहे...
    if exist "%SystemRoot%\System32\choco.exe" (
        choco install postgresql15 --version=15.6.1 -y --params "/Password:postgres /Port:5432" --no-progress
        refreshenv
    ) else (
        echo Chocolatey आढळले नाही. कृपया मॅन्युअली PostgreSQL 15 इंस्टॉल करा.
        pause
    )
) else (
    echo PostgreSQL आधीच इंस्टॉल आहे.
)

REM 5. Redis तपासा/इंस्टॉल करा
echo [4/8] Redis तपासत आहे...
set REDIS_PATH=C:\Program Files\Redis\redis-server.exe
if not exist "%REDIS_PATH%" (
    echo Redis आढळले नाही. Chocolatey द्वारे इंस्टॉल करत आहे...
    if exist "%SystemRoot%\System32\choco.exe" (
        choco install redis-64 --version=3.2.100 -y --no-progress
        refreshenv
    ) else (
        echo Chocolatey आढळले नाही. कृपया मॅन्युअली Redis इंस्टॉल करा.
        pause
    )
) else (
    echo Redis आधीच इंस्टॉल आहे.
)

REM 6. .env फाईल तयार करा
echo [5/8] कॉन्फिगरेशन फाईल तयार करत आहे...
cd /d "%INSTALL_DIR%"
if not exist .env (
    copy /Y .env.example .env >nul
    REM रँडम सीक्रेट की जनरेट करा
    powershell -Command "[System.IO.File]::WriteAllText('.\.env', [System.IO.File]::ReadAllText('.\.env') -replace 'your-super-secret-key-change-in-production', ('itms_' + (Get-Random -Minimum 1000000000 -Maximum 9999999999) + '_' + (Get-Date -Format 'yyyyMMddHHmmss')))"
    echo .env फाईल तयार झाली.
) else (
    echo .env फाईल आधीच विद्यमान आहे.
)

REM 7. डेटाबेस सेटअप
echo [6/8] डेटाबेस सेटअप करत आहे...
powershell -ExecutionPolicy Bypass -File "%INSTALL_DIR%\scripts\setup-database.ps1" -DbPassword postgres -AdminUser admin -AdminPass "Admin@123"
if %errorLevel% neq 0 (
    echo डेटाबेस सेटअपमध्ये त्रुटी आली. लॉग्स तपासा.
)

REM 8. Windows सेव्हा तयार करा
echo [7/8] Windows सेव्हा तयार करत आहे...
powershell -ExecutionPolicy Bypass -File "%INSTALL_DIR%\scripts\create-services.ps1"
if %errorLevel% neq 0 (
    echo सेव्हा तयार करताना त्रुटी आली.
)

REM 9. सेव्हा सुरू करा
echo [8/8] सर्व्हस सुरू करत आहे...
net start postgresql-x64-15 >nul 2>&1
net start Redis >nul 2>&1
timeout /t 3 /nobreak >nul
net start ITMS-Backend >nul 2>&1
timeout /t 3 /nobreak >nul
net start ITMS-CeleryWorker >nul 2>&1
net start ITMS-CeleryBeat >nul 2>&1
net start ITMS-Frontend >nul 2>&1
net start ITMS-Flower >nul 2>&1

echo.
echo ============================================
echo  इंस्टॉलेशन पूर्ण झाले!
echo ============================================
echo.
echo प्रवेश माहिती:
echo   फ्रंटएंड:     http://localhost:3000
echo   बॅकएंड API:  http://localhost:8000
echo   API डॉक्स:    http://localhost:8000/docs
echo   फ्लॉवर:       http://localhost:5555
echo.
echo लॉग इन क्रिडेन्शियल्स:
echo   यूजरनेम: admin
echo   पासवर्ड: Admin@123 (पहिल्यांदाच बदला)
echo.
echo डेस्कटॉपवरचे 'IT Management Suite' आयकॉन क्लिक करा किंवा
echo स्टार्ट मेनू > IT Management Suite > Start IT Management Suite निवडा.
echo.

REM शॉर्टकट्स तयार करा
powershell -Command "
    \$ws = New-Object -ComObject WScript.Shell
    \$desktop = [Environment]::GetFolderPath('Desktop')
    \$startMenu = [Environment]::GetFolderPath('Programs') + '\IT Management Suite'
    if (!(Test-Path \$startMenu)) { New-Item -ItemType Directory -Path \$startMenu | Out-Null }
    \$s1 = \$ws.CreateShortcut(\$desktop + '\IT Management Suite.lnk')
    \$s1.TargetPath = '%INSTALL_DIR%\scripts\start-services.bat'
    \$s1.IconLocation = '%INSTALL_DIR%\assets\icon.ico'
    \$s1.Save()
    \$s2 = \$ws.CreateShortcut(\$startMenu + '\Start IT Management Suite.lnk')
    \$s2.TargetPath = '%INSTALL_DIR%\scripts\start-services.bat'
    \$s2.IconLocation = '%INSTALL_DIR%\assets\icon.ico'
    \$s2.Save()
    \$s3 = \$ws.CreateShortcut(\$startMenu + '\Stop IT Management Suite.lnk')
    \$s3.TargetPath = '%INSTALL_DIR%\scripts\stop-services.bat'
    \$s3.IconLocation = '%INSTALL_DIR%\assets\icon.ico'
    \$s3.Save()
    \$s4 = \$ws.CreateShortcut(\$startMenu + '\Uninstall.lnk')
    \$s4.TargetPath = 'msiexec.exe'
    \$s4.Arguments = '/x {ITMS-GUID}'
    \$s4.IconLocation = '%INSTALL_DIR%\assets\icon.ico'
    \$s4.Save()
"

echo.
echo ब्राउझर उघडत आहे...
timeout /t 3 /nobreak >nul
start "" "http://localhost:3000"

echo.
echo ============================================
echo  IT Management Suite तयार आहे!
echo ============================================
echo.
echo सेव्हा व्यवस्थापन:
echo   सुरू करा:   start-services.bat (प्रशासक म्हणून)
echo   थांबवा:     stop-services.bat (प्रशासक म्हणून)
echo.
pause
"@

$installScriptPath = Join-Path $installerDir "install.cmd"
$installScript | Out-File -FilePath $installScriptPath -Encoding ASCII
Write-Host "  इंस्टॉलेशन स्क्रिप्ट तयार!" -ForegroundColor Green

# ========================================
# स्टेप 6: अनइंस्टॉलर स्क्रिप्ट तयार करा
# ========================================
$uninstallScript = @"
@echo off
chcp 65001 >nul
title IT Management Suite - अनइंस्टॉलर

echo ============================================
echo  IT Management Suite - अनइंस्टॉलर
echo ============================================
echo.

net session >nul 2>&1
if %errorLevel% neq 0 (
    echo प्रशासक अधिकार आवश्यक आहेत!
    pause
    exit /b 1
)

echo IT Management Suite अनइंस्टॉल करू इच्छिता? (y/N)
set /p confirm=
if /i not "%confirm%"=="y" if /i not "%confirm%"=="yes" (
    echo अनइंस्टॉल रद्द केले.
    pause
    exit /b 0
)

echo सेव्हा थांबवत आहे...
net stop ITMS-Flower >nul 2>&1
net stop ITMS-Frontend >nul 2>&1
net stop ITMS-CeleryBeat >nul 2>&1
net stop ITMS-CeleryWorker >nul 2>&1
net stop ITMS-Backend >nul 2>&1

echo सेव्हा हटवत आहे...
sc delete ITMS-Flower >nul 2>&1
sc delete ITMS-Frontend >nul 2>&1
sc delete ITMS-CeleryBeat >nul 2>&1
sc delete ITMS-CeleryWorker >nul 2>&1
sc delete ITMS-Backend >nul 2>&1

echo शॉर्टकट्स हटवत आहे...
del "%USERPROFILE%\Desktop\IT Management Suite.lnk" >nul 2>&1
rmdir /s /q "%APPDATA%\Microsoft\Windows\Start Menu\Programs\IT Management Suite" >nul 2>&1

echo फाईल्स हटवत आहे...
set INSTALL_DIR=%ProgramFiles%\IT Management Suite
if exist "%INSTALL_DIR%" (
    rmdir /s /q "%INSTALL_DIR%" >nul 2>&1
)

echo.
echo IT Management Suite यशस्वीरित्या अनइंस्टॉल झाले!
pause
"@

$uninstallPath = Join-Path $installerDir "uninstall.cmd"
$uninstallScript | Out-File -FilePath $uninstallPath -Encoding ASCII

# ========================================
# स्टेप 7: असेट्स (आइकॉन) तयार करा
# ========================================
Write-Host "`n[6/6] असेट्स तयार करत आहे..." -ForegroundColor Yellow
$assetsDir = Join-Path $installerDir "assets"
New-Item -ItemType Directory -Force -Path $assetsDir | Out-Null

# आइकॉन तयार करा
$iconPath = Join-Path $assetsDir "icon.ico"
if (-not (Test-Path $iconPath)) {
    Add-Type -AssemblyName System.Drawing
    $bitmap = New-Object System.Drawing.Bitmap(256, 256)
    $graphics = [System.Drawing.Graphics]::FromImage($bitmap)
    $graphics.Clear([System.Drawing.Color]::FromArgb(14, 165, 233))
    $font = New-Object System.Drawing.Font("Segoe UI", 100, [System.Drawing.FontStyle]::Bold)
    $brush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::White)
    $graphics.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    $graphics.DrawString("IT", $font, $brush, 40, 50)
    $bitmap.Save($iconPath, [System.Drawing.Imaging.ImageFormat]::Icon)
    $graphics.Dispose()
    $bitmap.Dispose()
}

# README फाईल
$readmeContent = @"
# IT Management Suite 1.0.0

## इंस्टॉलेशन
1. `ITManagementSuite-Setup.exe` डबल-क्लिक करा
2. 'Yes' क्लिक करा इंस्टॉलेशन सुरू करण्यासाठी
3. प्रशासक अधिकार परवानगी द्या
4. इंस्टॉलेशन पूर्ण होपर्यंत वाट पाहा
5. ब्राउझर स्वयंचलितपणे उघडेल: http://localhost:3000

## प्रवेश माहिती
- **फ्रंटएंड:** http://localhost:3000
- **बॅकएंड API:** http://localhost:8000
- **API डॉक्युमेंटेशन:** http://localhost:8000/docs
- **फ्लॉवर मॉनिटरिंग:** http://localhost:5555

## लॉग इन क्रिडेन्शियल्स
- **यूजरनेम:** admin
- **पासवर्ड:** Admin@123 (पहिल्यांदाच बदला)

## सेव्हा व्यवस्थापन
- **सुरू करा:** `start-services.bat` (प्रशासक म्हणून चालवा)
- **थांबवा:** `stop-services.bat` (प्रशासक म्हणून चालवा)
- **स्थिती:** `sc query ITMS-*`

## फोल्डर संरचना
- `%ProgramFiles%\IT Management Suite\backend` - FastAPI बॅकएंड
- `%ProgramFiles%\IT Management Suite\frontend` - React फ्रंटएंड
- `%ProgramFiles%\IT Management Suite\agent` - लाइटवेट एजंट
- `%ProgramFiles%\IT Management Suite\scripts` - युटिलिटी स्क्रिप्ट्स
- `%ProgramFiles%\IT Management Suite\wheels` - Python व्हील्स (ऑफलाइन इंस्टॉल)

## अनइंस्टॉल करणे
- स्टार्ट मेनू > IT Management Suite > Uninstall
- किंवा `uninstall.cmd` प्रशासक म्हणून चालवा

## समस्यांचे निराकरण
1. **पोर्ट 3000/8000 व्यस्त आहे:** इतर ॲप्स बंध करा किंवा पोर्ट बदला
2. **PostgreSQL कनेक्ट होत नाही:** `net start postgresql-x64-15` चालवा
3. **Redis कनेक्ट होत नाही:** `net start Redis` चालवा
4. **सेव्हा सुरू होत नाही:** इव्हेंट व्यूवर (eventvwr.msc) तपासा

## सिस्टम आवश्यकता
- Windows 10/11 / Windows Server 2019+
- 4 GB RAM (कमीतकमी), 8 GB शिफारस
- 10 GB मुक्त डिस्क स्पेस
- प्रशासक अधिकार
- इंटरनेट कनेक्शन (प्रारंभिक इंस्टॉलसाठी)

## समर्थन
दस्तऐवजीकरण: http://localhost:8000/docs
ईमेल: support@itmanagementsuite.com
"@

$readmePath = Join-Path $installerDir "README.txt"
$readmeContent | Out-File -FilePath $readmePath -Encoding UTF8

Write-Host "  असेट्स तयार!" -ForegroundColor Green

# ========================================
# स्टेप 8: सर्व कंप्रेस करून SFX EXE तयार करा
# ========================================
Write-Host "`n============================================" -ForegroundColor Cyan
Write-Host "7-Zip SFX आर्काइव्ह तयार करत आहे..." -ForegroundColor Cyan
Write-Host "============================================\n" -ForegroundColor Cyan

# अस्थायी फोल्डर तयार करा आर्काइव्हसाठी
$archiveTemp = Join-Path $env:TEMP "ITMS_Installer_$(Get-Random)"
New-Item -ItemType Directory -Force -Path $archiveTemp | Out-Null

# सर्व फाईल्स कॉपी करा आर्काइव्ह फोल्डरमध्ये
$dirsToCopy = @(
    Join-Path $projectRoot "backend",
    Join-Path $projectRoot "frontend\dist",
    Join-Path $projectRoot "agent",
    Join-Path $installerDir "scripts",
    Join-Path $installerDir "wheels",
    Join-Path $projectRoot "docker-compose.yml",
    Join-Path $projectRoot "README.md",
    Join-Path $projectRoot ".env.example",
    $installScriptPath,
    $uninstallPath,
    Join-Path $installerDir "README.txt",
    $iconPath,
    $sevenZipSfx
)

foreach ($item in $dirsToCopy) {
    if (Test-Path $item) {
        $dest = Join-Path $archiveTemp (Split-Path $item -Leaf)
        if (Test-Path $item -PathType Container) {
            Copy-Item $item $dest -Recurse -Force
        } else {
            Copy-Item $item $dest -Force
        }
        Write-Host "  जोडले: $(Split-Path $item -Leaf)" -ForegroundColor Gray
    }
}

# 7-Zip आर्काइव्ह तयार करा (LZMA2 अल्ट्रा कंप्रेशन)
$archive7z = Join-Path $outputDir "ITManagementSuite.7z"
Write-Host "`nआर्काइव्ह तयार करत आहे (हे काही मिनिटे घेऊ शकते)..." -ForegroundColor Yellow

& $sevenZip a -t7z -m0=lzma2 -mx=9 -mfb=64 -md=64m -ms=on `
    $archive7z $archiveTemp\* 2>&1 | ForEach-Object {
        if ($_ -like "*Compressing*") { Write-Host "  $_" -ForegroundColor Gray }
    }

if (-not (Test-Path $archive7z)) {
    Write-Host "आर्काइव्ह तयार करण्यात अयशस्वी!" -ForegroundColor Red
    exit 1
}

$archiveSize = [math]::Round((Get-Item $archive7z).Length / 1MB, 2)
Write-Host "आर्काइव्ह तयार: $archiveSize MB" -ForegroundColor Green

# SFX EXE तयार करा (7z.sfx + config.txt + archive.7z)
Write-Host "`nSFX EXE तयार करत आहे..." -ForegroundColor Yellow

$cmd = "cmd /c copy /b `"$sevenZipSfx`" + `"$sfxConfig`" + `"$archive7z`" `"$outputExe`""
Invoke-Expression $cmd

if ($LASTEXITCODE -eq 0 -and (Test-Path $outputExe)) {
    $exeSize = [math]::Round((Get-Item $outputExe).Length / 1MB, 2)

    # SHA256 हॅश जनरेट करा
    $hash = Get-FileHash -Algorithm SHA256 -Path $outputExe

    Write-Host "`n============================================" -ForegroundColor Green
    Write-Host "SETUP.EXE यशस्वीरित्या तयार झाला!" -ForegroundColor Green
    Write-Host "============================================" -ForegroundColor Green
    Write-Host "फाईल: $outputExe" -ForegroundColor Green
    Write-Host "आकार: $exeSize MB" -ForegroundColor Green
    Write-Host "SHA256: $($hash.Hash)" -ForegroundColor Cyan
    Write-Host "============================================" -ForegroundColor Green

    # अस्थायी फाईल्स क्लिनअप
    Remove-Item $archiveTemp -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item $archive7z -Force -ErrorAction SilentlyContinue

    Write-Host "`nइंस्टॉलर तयार आहे! तुम्ही $outputExe डाउनलोड करून चालवू शकता." -ForegroundColor Cyan
} else {
    Write-Host "SFX EXE तयार करण्यात अयशस्वी!" -ForegroundColor Red
    exit 1
}