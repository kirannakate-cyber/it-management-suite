# IT Management Suite - Enterprise Edition

A comprehensive IT management platform with agentless discovery, remote management, software deployment, AD management, security, patch management, monitoring, and reporting.

## Features

### 1. Advanced Computer Inventory (Agentless)
- Live Computer Monitoring
- CPU, RAM, Disk Usage Real-Time
- SSD Health / SMART Status
- Battery Health Report
- BIOS Version & Serial Number
- Motherboard & TPM Details
- Windows Activation Status
- Windows License Information
- USB Device History
- Monitor Model & Serial Number
- Printer Inventory
- Last Logged-in User
- Computer Warranty Tracking
- Hardware Change Detection

### 2. Advanced Remote Management
- Remote Desktop / Remote Assistance
- Remote PowerShell Terminal
- Remote CMD
- Remote File Manager
- Remote Task Manager
- Remote Services Manager
- Remote Registry Editor
- Remote Event Viewer
- Remote Restart / Shutdown
- Remote Windows Update
- Remote Disk Cleanup
- Remote Process Kill
- Remote PC Lock
- Wake-on-LAN

### 3. Advanced Software Deployment
- MSI / EXE / PowerShell Deployment
- Silent Installation
- Software Auto Update
- Software Auto Uninstall
- Multiple Software Deployment
- Deployment Success / Failed Status
- Deployment Retry Mechanism
- Deployment Rollback
- Software Version Comparison
- Custom Package Builder
- Deployment Approval System
- Pilot Deployment (5 PCs first, then all PCs)

### 4. Advanced Active Directory Management
- AD User Creation
- Bulk User Creation via Excel
- Password Reset
- Account Unlock
- Account Disable / Enable
- Inactive User Detection
- Last Logon Report
- AD Computer Discovery
- OU Management
- Group Membership Management
- GPO Status Monitoring
- GPO Result Report
- Domain Controller Health Monitoring
- DNS Health Monitoring

### 5. Security & Endpoint Protection
- Antivirus Status Monitoring
- Microsoft Defender Status
- Sophos Endpoint Status
- Firewall Status
- BitLocker Compliance
- TPM Compliance
- Windows Security Updates
- Vulnerability Scanner
- Missing Patch Detection
- USB Device Control
- Unauthorized Software Detection
- Local Administrator Detection
- Suspicious Process Alerts
- Failed Login Monitoring
- Security Compliance Score

### 6. Windows Patch Management
- Centralized Windows Update Management
- Missing Updates Scanner
- Critical / Important Update Classification
- Windows Update Approval
- Scheduled Patch Deployment
- Patch Installation History
- Failed Update Retry
- Reboot Pending Detection
- Windows Build Version Monitoring
- WSUS Integration
- Windows 11 Upgrade Management

### 7. Advanced Monitoring & Alerts
- PC Offline Alert
- CPU Above 90% Alert
- RAM Above 90% Alert
- Disk Space Below 10% Alert
- HDD / SSD Health Warning
- Blue Screen Detection
- Unexpected Restart Detection
- Windows Service Failure Alert
- Antivirus Disabled Alert
- Deployment Failure Alert
- Email / Telegram / Teams Notifications

### 8. Advanced Dashboard & Reports
- Total Computers
- Online / Offline Status
- Windows Versions Distribution
- Hardware Inventory (RAM / CPU / SSD)
- Software Inventory
- Security Score
- Patch Compliance
- Deployment Status
- AD Users (Active / Disabled)
- Critical Alerts

### 9. Enterprise-Level Features
- Custom Dynamic Groups (Automatic PC Grouping)
- Agent Auto Update
- Remote Agent Repair
- IP Range Discovery (Network PC Discovery)
- SNMP Monitoring (Switches / Printers)
- Network Topology (Network Map)
- Software License Management
- Asset Lifecycle (Purchase to Disposal)
- Ticket Management (IT Support Tickets)
- Change Management (PC Changes Tracking)
- REST API (External Integration)
- Role-Based Access (Admin / Technician Permissions)
- Multi-Site Management

## Architecture

```
IT-Management-Suite/
├── backend/                 # Python FastAPI backend
│   ├── app/
│   │   ├── api/            # API routes
│   │   ├── core/           # Core configuration
│   │   ├── models/         # Database models
│   │   ├── schemas/        # Pydantic schemas
│   │   ├── services/       # Business logic
│   │   ├── tasks/          # Background tasks
│   │   └── utils/          # Utilities
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/               # React + TypeScript frontend
│   ├── src/
│   │   ├── components/     # Reusable components
│   │   ├── pages/          # Page components
│   │   ├── hooks/          # Custom hooks
│   │   ├── services/       # API services
│   │   ├── store/          # State management
│   │   ├── types/          # TypeScript types
│   │   └── utils/          # Utilities
│   ├── package.json
│   └── Dockerfile
├── agent/                  # Lightweight agent (optional)
│   ├── src/
│   └── requirements.txt
├── database/               # Database migrations
├── docker-compose.yml
└── docs/
```

## Tech Stack

- **Backend**: Python 3.11+, FastAPI, SQLAlchemy 2.0, PostgreSQL, Redis, Celery
- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, TanStack Query, Zustand
- **Database**: PostgreSQL 15+ with TimescaleDB for metrics
- **Message Queue**: Redis + Celery for background tasks
- **Real-time**: WebSockets for live monitoring
- **Authentication**: JWT with refresh tokens, RBAC
- **Deployment**: Docker, Kubernetes ready

## Quick Start

```bash
# Start all services
docker-compose up -d

# Backend only
cd backend && pip install -r requirements.txt && uvicorn app.main:app --reload

# Frontend only
cd frontend && npm install && npm run dev
```

## API Documentation

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## License

Enterprise License - All rights reserved.