@echo off
chcp 65001 >nul
title IT Management Suite - Starting Services

echo ============================================
echo  IT Management Suite - सेवा सुरू करत आहे
echo ============================================

REM प्रशासक अधिकार तपासा
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo प्रशासक अधिकार आवश्यक आहेत!
    echo कृपया "Run as administrator" म्हणून चालवा.
    pause
    exit /b 1
)

set INSTALL_DIR=%~dp0..
cd /d "%INSTALL_DIR%"

echo लॉग डिरेक्टरी तयार करत आहे...
if not exist logs mkdir logs

echo.
echo [1/5] PostgreSQL सेव्हा तपासत आहे...
net start postgresql-x64-15 >nul 2>&1
if %errorLevel% equ 0 (
    echo PostgreSQL: सुरू झाले
) else (
    echo PostgreSQL: आधीच सुरू आहे किंवा त्रुटी
)

echo.
echo [2/5] Redis सेव्हा तपासत आहे...
net start Redis >nul 2>&1
if %errorLevel% equ 0 (
    echo Redis: सुरू झाले
) else (
    echo Redis: आधीच सुरू आहे किंवा त्रुटी
)

echo.
echo [3/5] ITMS सेव्हा सुरू करत आहे...
net start ITMS-Backend >nul 2>&1
timeout /t 3 /nobreak >nul
net start ITMS-CeleryWorker >nul 2>&1
timeout /t 2 /nobreak >nul
net start ITMS-CeleryBeat >nul 2>&1
net start ITMS-Frontend >nul 2>&1
net start ITMS-Flower >nul 2>&1

echo.
echo [4/5] सेव्हा स्थिती तपासत आहे...
echo.
echo सेव्हा स्थिती:
sc query ITMS-Backend | findstr STATE
sc query ITMS-CeleryWorker | findstr STATE
sc query ITMS-CeleryBeat | findstr STATE
sc query ITMS-Frontend | findstr STATE
sc query ITMS-Flower | findstr STATE

echo.
echo [5/5] ब्राउझर उघडत आहे...
timeout /t 3 /nobreak >nul
start "" "http://localhost:3000"

echo.
echo ============================================
echo  IT Management Suite सुरू झाले!
echo ============================================
echo.
echo फ्रंटएंड: http://localhost:3000
echo बॅकएंड API: http://localhost:8000
echo API डॉक्स: http://localhost:8000/docs
echo फ्लॉवर: http://localhost:5555
echo.
echo लॉग इन माहिती:
echo यूजरनेम: admin
echo पासवर्ड: Admin@123 (पहिल्यांदाच बदला)
echo.
echo सेव्हा थांबवण्यासाठी: stop-services.bat चालवा
echo ============================================

pause