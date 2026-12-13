@echo off
chcp 65001 >nul
title IT Management Suite - Stopping Services

echo ============================================
echo  IT Management Suite - सेवा थांबवत आहे
echo ============================================

REM प्रशासक अधिकार तपासा
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo प्रशासक अधिकार आवश्यक आहेत!
    echo कृपया "Run as administrator" म्हणून चालवा.
    pause
    exit /b 1
)

echo ITMS सेव्हा थांबवत आहे...
net stop ITMS-Flower >nul 2>&1
net stop ITMS-Frontend >nul 2>&1
net stop ITMS-CeleryBeat >nul 2>&1
net stop ITMS-CeleryWorker >nul 2>&1
net stop ITMS-Backend >nul 2>&1

echo.
echo सेव्हा स्थिती:
sc query ITMS-Backend | findstr STATE
sc query ITMS-CeleryWorker | findstr STATE
sc query ITMS-CeleryBeat | findstr STATE
sc query ITMS-Frontend | findstr STATE
sc query ITMS-Flower | findstr STATE

echo.
echo ============================================
echo  सर्व सेव्हा थांबवले गेले!
echo ============================================
echo.
echo पुन्हा सुरू करण्यासाठी: start-services.bat चालवा
echo ============================================

pause