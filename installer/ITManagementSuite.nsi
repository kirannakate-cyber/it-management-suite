; IT Management Suite - NSIS Installer Script
; कंपाइल करण्यासाठी: makensis ITManagementSuite.nsi
; पूर्वापेक्षा: NSIS 3.0+ इंस्टॉल केलेले असावे

!include "MUI2.nsh"
!include "LogicLib.nsh"
!include "x64.nsh"
!include "FileFunc.nsh"
!include "WinMessages.nsh"

; ========================================
; इंस्टॉलर माहिती
; ========================================
Name "IT Management Suite"
OutFile "ITManagementSuite-Setup.exe"
InstallDir "$PROGRAMFILES\IT Management Suite"
InstallDirRegKey HKLM "Software\ITManagementSuite" "InstallDir"
RequestExecutionLevel admin
XPStyle on
Icon "assets\icon.ico"
UninstallIcon "assets\icon.ico"

; ========================================
; पृष्ठे (Pages)
; ========================================
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_LICENSE "assets\LICENSE.txt"
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH

!insertmacro MUI_UNPAGE_WELCOME
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_UNPAGE_FINISH

; ========================================
; भाषा
; ========================================
!insertmacro MUI_LANGUAGE "English"
; मराठीत अनुवाद खालील VAR लिहिले आहेत

; ========================================
; वेरिएबल्स
; ========================================
Var /GLOBAL INSTALL_PYTHON
Var /GLOBAL INSTALL_NODEJS
Var /GLOBAL INSTALL_POSTGRES
Var /GLOBAL INSTALL_REDIS
Var /GLOBAL CREATE_DESKTOP_SHORTCUT
Var /GLOBAL CREATE_STARTMENU_SHORTCUT
Var /GLOBAL AUTO_START_SERVICES
Var /GLOBAL DB_PASSWORD
Var /GLOBAL SECRET_KEY
Var /GLOBAL ADMIN_USER
Var /GLOBAL ADMIN_PASS

; ========================================
; सेक्शन्स (Components)
; ========================================

Section "MainFiles" SEC_MAIN
    SectionIn RO
    SetOutPath "$INSTDIR"

    ; बैकएंड फाईल्स
    File /r "backend\*"

    ; फ्रंटएंड बिल्ड फाईल्स
    File /r "frontend\dist\*"

    ; एजंट फाईल्स
    File /r "agent\*"

    ; कॉन्फिगरेशन फाईल्स
    File "docker-compose.yml"
    File ".env.example"
    File "README.md"

    ; स्टार्टअप स्क्रिप्ट्स
    File "scripts\start-services.bat"
    File "scripts\stop-services.bat"
    File "scripts\install-deps.ps1"
    File "scripts\setup-database.ps1"
    File "scripts\create-admin.ps1"

    ; अनइंस्टॉलर
    WriteUninstaller "$INSTDIR\Uninstall.exe"
SectionEnd

Section "Python" SEC_PYTHON
    ; Python 3.11+ इंस्टॉल करा (जर नसेल तर)
    ${IfNot} ${FileExists} "$SYSDIR\python3.dll"
        ; Python इंस्टॉलर डाउनलोड करा
        nsExec::ExecToLog '"$INSTDIR\scripts\install-python.ps1"'
    ${EndIf}

    ; Python dependencies इंस्टॉल करा
    nsExec::ExecToLog '"$INSTDIR\scripts\install-python-deps.ps1"'
SectionEnd

Section "NodeJS" SEC_NODEJS
    ${IfNot} ${FileExists} "$PROGRAMFILES\nodejs\node.exe"
        nsExec::ExecToLog '"$INSTDIR\scripts\install-nodejs.ps1"'
    ${EndIf}

    ; Frontend build करा
    nsExec::ExecToLog '"$INSTDIR\scripts\build-frontend.ps1"'
SectionEnd

Section "PostgreSQL" SEC_POSTGRES
    ${IfNot} ${FileExists} "$PROGRAMFILES\PostgreSQL\15\bin\postgres.exe"
        nsExec::ExecToLog '"$INSTDIR\scripts\install-postgres.ps1"'
    ${EndIf}

    ; डेटाबेस सेटअप
    nsExec::ExecToLog '"$INSTDIR\scripts\setup-database.ps1"'
SectionEnd

Section "Redis" SEC_REDIS
    ${IfNot} ${FileExists} "$PROGRAMFILES\Redis\redis-server.exe"
        nsExec::ExecToLog '"$INSTDIR\scripts\install-redis.ps1"'
    ${EndIf}
SectionEnd

Section "WindowsServices" SEC_SERVICES
    ; Windows सेव्हा तयार करा
    nsExec::ExecToLog '"$INSTDIR\scripts\create-services.ps1"'

    ${If} $AUTO_START_SERVICES
        nsExec::ExecToLog '"$INSTDIR\scripts\start-services.bat"'
    ${EndIf}
SectionEnd

Section "Shortcuts" SEC_SHORTCUTS
    ${If} $CREATE_DESKTOP_SHORTCUT
        CreateShortCut "$DESKTOP\IT Management Suite.lnk" "$INSTDIR\scripts\start-services.bat" "" "$INSTDIR\assets\icon.ico" 0
    ${EndIf}

    ${If} $CREATE_STARTMENU_SHORTCUT
        CreateDirectory "$SMPROGRAMS\IT Management Suite"
        CreateShortCut "$SMPROGRAMS\IT Management Suite\Start IT Management Suite.lnk" "$INSTDIR\scripts\start-services.bat" "" "$INSTDIR\assets\icon.ico" 0
        CreateShortCut "$SMPROGRAMS\IT Management Suite\Stop IT Management Suite.lnk" "$INSTDIR\scripts\stop-services.bat" "" "$INSTDIR\assets\icon.ico" 0
        CreateShortCut "$SMPROGRAMS\IT Management Suite\Uninstall.lnk" "$INSTDIR\Uninstall.exe" "" "$INSTDIR\assets\icon.ico" 0
    ${EndIf}
SectionEnd

; ========================================
; फंक्शन्स
; ========================================

Function .onInit
    ; प्रशासक अधिकार तपासा
    UserInfo::GetAccountType
    Pop $0
    StrCmp $0 "Admin" 0 NotAdmin
    Goto DoneAdminCheck

    NotAdmin:
    MessageBox MB_ICONSTOP "हे इंस्टॉलर प्रशासक अधिकाराने चालवले पाहिजे. कृपया 'Run as administrator' निवडा."
    Abort

    DoneAdminCheck:

    ; डिफॉल्ट मूल्य
    StrCpy $INSTALL_PYTHON 1
    StrCpy $INSTALL_NODEJS 1
    StrCpy $INSTALL_POSTGRES 1
    StrCpy $INSTALL_REDIS 1
    StrCpy $CREATE_DESKTOP_SHORTCUT 1
    StrCpy $CREATE_STARTMENU_SHORTCUT 1
    StrCpy $AUTO_START_SERVICES 1
FunctionEnd

Function .onInstSuccess
    ; इंस्टॉलेशन यशस्वी झाल्यावर
    MessageBox MB_ICONINFORMATION "IT Management Suite यशस्वीरित्या इंस्टॉल झाले!ॲप्लिकेशन सुरू करण्यासाठी डेस्कटॉपवरचे आयकॉन क्लिक करा किंवा स्टार्ट मेनूमधून सुरू करा."
FunctionEnd

; ========================================
; कस्टम पृष्ठे - कॉन्फिगरेशन
; ========================================

!define MUI_CUSTOMFUNCTION_PRE MUI_PAGE_CUSTOMFUNCTION_PRE
!define MUI_CUSTOMFUNCTION_LEAVE MUI_PAGE_CUSTOMFUNCTION_LEAVE

!insertmacro MUI_PAGE_COMPONENTS

Function ComponentPageShow
    ; घटक पृष्ठ दाखवा
FunctionEnd

; ========================================
; अनइंस्टॉलर
; ========================================

Section "Uninstall"
    ; सेव्हा थांबवा व हटवा
    nsExec::ExecToLog '"$INSTDIR\scripts\stop-services.bat"'
    nsExec::ExecToLog '"$INSTDIR\scripts\remove-services.ps1"'

    ; फाईल्स हटवा
    RMDir /r "$INSTDIR"

    ; शॉर्टकट्स हटवा
    Delete "$DESKTOP\IT Management Suite.lnk"
    Delete "$SMPROGRAMS\IT Management Suite\*.lnk"
    RMDir "$SMPROGRAMS\IT Management Suite"

    ; रजिस्ट्री हटवा
    DeleteRegKey HKLM "Software\ITManagementSuite"
    DeleteRegKey HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\ITManagementSuite"
SectionEnd

; ========================================
; रजिस्ट्री एन्ट्री (अनइंस्टॉलरकरिता)
; ========================================

Function WriteUninstallRegistry
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\ITManagementSuite" \
        "DisplayName" "IT Management Suite"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\ITManagementSuite" \
        "UninstallString" "$INSTDIR\Uninstall.exe"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\ITManagementSuite" \
        "DisplayIcon" "$INSTDIR\assets\icon.ico"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\ITManagementSuite" \
        "DisplayVersion" "1.0.0"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\ITManagementSuite" \
        "Publisher" "IT Management Suite Team"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\ITManagementSuite" \
        "InstallLocation" "$INSTDIR"
    WriteRegDWORD HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\ITManagementSuite" \
        "NoModify" 1
    WriteRegDWORD HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\ITManagementSuite" \
        "NoRepair" 1
FunctionEnd

; ========================================
; UI सेटिंग्ज
; ========================================
!define MUI_ABORTWARNING
!define MUI_ICON "${NSISDIR}\Contrib\Graphics\Icons\modern-install.ico"
!define MUI_UNICON "${NSISDIR}\Contrib\Graphics\Icons\modern-uninstall.ico"

; ========================================
; कस्टम डायलॉग - डेटाबेस कॉन्फिगरेशन
; ========================================

Page Custom ShowDBConfigPage LeaveDBConfigPage

Function ShowDBConfigPage
    !insertmacro MUI_HEADER_TEXT "डेटाबेस कॉन्फिगरेशन" "PostgreSQL डेटाबेस सेटिंग्ज द्या"

    ; डेटाबेस पासवर्ड फील्ड
    nsDialogs::Create 1018
    Pop $0

    ${NSD_CreateLabel} 10 10 100 20 "Database Password:"
    Pop $1
    ${NSD_CreatePassword} 120 10 200 20 ""
    Pop $2

    ${NSD_CreateLabel} 10 50 100 20 "Admin Username:"
    Pop $3
    ${NSD_CreateText} 120 50 200 20 "admin"
    Pop $4

    ${NSD_CreateLabel} 10 90 100 20 "Admin Password:"
    Pop $5
    ${NSD_CreatePassword} 120 90 200 20 ""
    Pop $6

    nsDialogs::Show
FunctionEnd

Function LeaveDBConfigPage
    ${NSD_GetText} $2 $DB_PASSWORD
    ${NSD_GetText} $4 $ADMIN_USER
    ${NSD_GetText} $6 $ADMIN_PASS

    ; Secret key जनरेट करा
    System::Call 'KERNEL32::GetTickCount()i.r0'
    StrCpy $SECRET_KEY "itms_$0_$(GetRandom)"
FunctionEnd

; ========================================
; हेल्पर फंक्शन्स
; ========================================

Function GetRandom
    Push $R0
    System::Call 'KERNEL32::GetTickCount()i.r0'
    IntOp $R0 $R0 % 1000000
    StrCpy $R0 $R0
    Pop $R0
    Exch $R0
FunctionEnd