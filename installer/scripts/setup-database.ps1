<#
.SYNOPSIS
    IT Management Suite - डेटाबेस सेटअप
.DESCRIPTION
    PostgreSQL डेटाबेस, टेबल्स आणि प्रारंभिक डेटा तयार करते
#>

$ErrorActionPreference = "Stop"

param(
    [string]$DbHost = "localhost",
    [int]$DbPort = 5432,
    [string]$DbName = "it_management",
    [string]$DbUser = "postgres",
    [string]$DbPassword = "postgres",
    [string]$AdminUser = "admin",
    [string]$AdminPass = "Admin@123",
    [string]$SecretKey = ""
)

Write-Host "=== डेटाबेस सेटअप सुरू ===" -ForegroundColor Cyan

# PostgreSQL कनेक्शन तपासा
function Test-PostgresConnection {
    param($Host, $Port, $User, $Password)
    try {
        $connStr = "Host=$Host;Port=$Port;Username=$User;Password=$Password;Database=postgres;Timeout=10;"
        Add-Type -AssemblyName Npgsql
        $conn = New-Object Npgsql.NpgsqlConnection($connStr)
        $conn.Open()
        $conn.Close()
        return $true
    } catch {
        return $false
    }
}

# PostgreSQL चालू आहे का तपासा
$maxAttempts = 30
$attempt = 0
while ($attempt -lt $maxAttempts) {
    if (Test-PostgresConnection -Host $DbHost -Port $DbPort -User $DbUser -Password $DbPassword) {
        Write-Host "PostgreSQL कनेक्शन यशस्वी!" -ForegroundColor Green
        break
    }
    $attempt++
    Write-Host "PostgreSQL तयार होत आहे... ($attempt/$maxAttempts)" -ForegroundColor Yellow
    Start-Sleep -Seconds 2
}

if ($attempt -ge $maxAttempts) {
    Write-Host "PostgreSQL कनेक्शन अयशस्वी!" -ForegroundColor Red
    exit 1
}

# Npgsql लोड करा
Add-Type -Path "C:\Program Files\PostgreSQL\15\bin\Npgsql.dll" -ErrorAction SilentlyContinue
if (-not ([System.AppDomain]::CurrentDomain.GetAssemblies() | Where-Object { $_.GetName().Name -eq "Npgsql" })) {
    # NuGet पासून डाउनलोड करा
    Write-Host "Npgsql लायब्ररी डाउनलोड करत आहे..." -ForegroundColor Yellow
    $nugetUrl = "https://www.nuget.org/api/v2/package/Npgsql/8.0.2"
    $tempDir = [System.IO.Path]::GetTempPath()
    $zipPath = Join-Path $tempDir "Npgsql.zip"
    Invoke-WebRequest -Uri $nugetUrl -OutFile $zipPath
    Expand-Archive -Path $zipPath -DestinationPath (Join-Path $tempDir "Npgsql") -Force
    Add-Type -Path (Join-Path $tempDir "Npgsql\lib\netstandard2.0\Npgsql.dll")
}

# डेटाबेस तयार करा
function Create-Database {
    param($Host, $Port, $User, $Password, $DbName)
    $connStr = "Host=$Host;Port=$Port;Username=$User;Password=$Password;Database=postgres;"
    $conn = New-Object Npgsql.NpgsqlConnection($connStr)
    $conn.Open()

    # डेटाबेस अस्तित्वात आहे का तपासा
    $checkCmd = $conn.CreateCommand()
    $checkCmd.CommandText = "SELECT 1 FROM pg_database WHERE datname = '$DbName'"
    $exists = $checkCmd.ExecuteScalar()

    if (-not $exists) {
        $createCmd = $conn.CreateCommand()
        $createCmd.CommandText = "CREATE DATABASE $DbName"
        $createCmd.ExecuteNonQuery()
        Write-Host "डेटाबेस '$DbName' तयार झाले" -ForegroundColor Green
    } else {
        Write-Host "डेटाबेस '$DbName' आधीच अस्तित्वात आहे" -ForegroundColor Yellow
    }
    $conn.Close()
}

Create-Database -Host $DbHost -Port $DbPort -User $DbUser -Password $DbPassword -DbName $DbName

# स्कीमा तयार करा (SQLAlchemy द्वारे)
Write-Host "स्कीमा तयार करत आहे..." -ForegroundColor Yellow

# Python स्क्रिप्ट द्वारे माइग्रेशन रन करा
$pythonScript = @"
import sys
sys.path.insert(0, r'$PSScriptRoot\..\..\backend')
import asyncio
from app.core.database import init_db
from app.core.config import get_settings
from app.models import Base

settings = get_settings()
settings.DATABASE_URL = f'postgresql+asyncpg://$DbUser:$DbPassword@$DbHost:$DbPort/$DbName'

async def main():
    await init_db()
    print('Schema created successfully')

asyncio.run(main())
"@

$tempPy = [System.IO.Path]::GetTempFileName() + ".py"
$pythonScript | Out-File -FilePath $tempPy -Encoding UTF8

# Python environment तपासा
$pythonCmd = "python"
if (-not (Get-Command $pythonCmd -ErrorAction SilentlyContinue)) {
    $pythonCmd = "python3"
}

& $pythonCmd $tempPy
if ($LASTEXITCODE -ne 0) {
    Write-Host "स्कीमा तयार करताना त्रुटी आली" -ForegroundColor Red
    exit 1
}

Write-Host "स्कीमा यशस्वीरित्या तयार झाले" -ForegroundColor Green

# प्रारंभिक एडमिन यूजर तयार करा
Write-Host "एडमिन यूजर तयार करत आहे..." -ForegroundColor Yellow

$createAdminScript = @"
import sys
sys.path.insert(0, r'$PSScriptRoot\..\..\backend')
import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from app.models.user import User, UserRole
from app.core.security import get_password_hash

DATABASE_URL = f'postgresql+asyncpg://$DbUser:$DbPassword@$DbHost:$DbPort/$DbName'

async def create_admin():
    engine = create_async_engine(DATABASE_URL)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as db:
        from sqlalchemy import select
        result = await db.execute(select(User).where(User.username == '$AdminUser'))
        user = result.scalar_one_or_none()

        if not user:
            user = User(
                username='$AdminUser',
                email='admin@localhost',
                full_name='System Administrator',
                hashed_password=get_password_hash('$AdminPass'),
                role=UserRole.SUPER_ADMIN,
                is_active=True,
                is_superuser=True
            )
            db.add(user)
            await db.commit()
            print(f'Admin user created: $AdminUser')
        else:
            print('Admin user already exists')

    await engine.dispose()

asyncio.run(create_admin())
"@

$tempAdminPy = [System.IO.Path]::GetTempFileName() + ".py"
$createAdminScript | Out-File -FilePath $tempAdminPy -Encoding UTF8
& $pythonCmd $tempAdminPy

Write-Host "=== डेटाबेस सेटअप पूर्ण ===" -ForegroundColor Cyan
Write-Host "डेटाबेस: $DbName" -ForegroundColor Green
Write-Host "यूजर: $AdminUser" -ForegroundColor Green
Write-Host "पासवर्ड: $AdminPass" -ForegroundColor Green