# IT Management Suite - GitHub Repository Setup Guide
# GitHub रिपॉझिटरी सेटअप मार्गदर्शक (मराठीत)

<#
.SYNOPSIS
    GitHub Actions वापरून setup.exe बनवण्याचे संपूर्ण मार्गदर्शन
.DESCRIPTION
    हे स्क्रिप्ट तुमच्या प्रकल्पाला GitHub वर अपलोड करण्यासाठी मदत करते
#>

Write-Host "============================================" -ForegroundColor Cyan
Write-Host "IT Management Suite - GitHub सेटअप मार्गदर्शक" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "STEP 1: GitHub खाते तयार करा (जर नसेल तर)" -ForegroundColor Yellow
Write-Host "  - https://github.com/signup वर जा"
Write-Host "  - फ्री खाते तयार करा"
Write-Host ""
Write-Host "STEP 2: Git इंस्टॉल करा (जर नसेल तर)" -ForegroundColor Yellow
Write-Host "  - https://git-scm.com/download/win वरून डाउनलोड करा"
Write-Host ""
Write-Host "STEP 3: Repository तयार करा" -ForegroundColor Yellow
Write-Host "  - https://github.com/new वर जा"
Write-Host "  - Repository name: it-management-suite"
Write-Host "  - Private किंवा Public निवडा"
Write-Host "  - 'Create repository' क्लिक करा"
Write-Host ""
Write-Host "STEP 4: कोड अपलोड करा (खालील कमांड्स चालवा):" -ForegroundColor Yellow
Write-Host ""
Write-Host "```powershell" -ForegroundColor Green
Write-Host "# प्रकल्प फोल्डरमध्ये जा" -ForegroundColor Gray
Write-Host "cd `"C:\Users\Administrator\AppData\Local\Claude-3p\local-agent-mode-sessions\c0cd429b\00000000\b00a2e95\outputs\IT-Management-Suite`""
Write-Host ""
Write-Host "# Git प्रारंभ करा" -ForegroundColor Gray
Write-Host "git init"
Write-Host "git add ."
Write-Host 'git commit -m "Initial commit: IT Management Suite 1.0.0"'
Write-Host ""
Write-Host "# GitHub शी कनेक्ट करा (तुमचे username टाका)" -ForegroundColor Gray
Write-Host "git branch -M main"
Write-Host "git remote add origin https://github.com/USERNAME/it-management-suite.git"
Write-Host "git push -u origin main --force"
Write-Host "```"
Write-Host ""
Write-Host "STEP 5: GitHub Actions बिल्ड पाहा" -ForegroundColor Yellow
Write-Host "  - https://github.com/USERNAME/it-management-suite/actions वर जा"
Write-Host "  - 'Build Windows Installer' workflow चालू होईल (5-10 मिनिट)"
Write-Host "  - पूर्ण झाल्यावर आर्टिफॅक्टमध्ये 'ITManagementSuite-Setup' दिसेल"
Write-Host ""
Write-Host "STEP 6: Setup.exe डाउनलोड करा" -ForegroundColor Yellow
Write-Host "  - Actions टॅब > यशस्वी रन क्लिक करा"
Write-Host "  - खाली 'Artifacts' सेक्शनमध्ये 'ITManagementSuite-Setup' डाउनलोड करा"
Write-Host "  - ZIP अनझिप करा > ITManagementSuite-Setup.exe मिळेल"
Write-Host ""
Write-Host "STEP 7: (वैकल्पिक) Release तयार करा" -ForegroundColor Yellow
Write-Host "  ```powershell" -ForegroundColor Green
Write-Host "  git tag v1.0.0"
Write-Host "  git push origin v1.0.0"
Write-Host "  ```"
Write-Host "  - हे केल्यावर Releases टॅबमध्ये setup.exe सर्वांसाठी उपलब्ध होईल"
Write-Host ""
Write-Host "============================================" -ForegroundColor Cyan
Write-Host "महत्त्वाची टिपा:" -ForegroundColor Magenta
Write-Host "============================================" -ForegroundColor Cyan
Write-Host "1. node_modules अपलोड करू नका (.gitignore मध्ये आहे)"
Write-Host "2. .env फाईल अपलोड करू नका (सीक्रेट्स आहेत)"
Write-Host "3. GitHub Actions फ्री खात्यासाठी महिन्याला 2000 मिनिटे फ्री आहेत"
Write-Host "4. प्रत्येक बिल्डला 5-10 मिनिटे लागतात"
Write-Host ""
