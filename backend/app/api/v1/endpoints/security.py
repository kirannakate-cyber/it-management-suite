"""
Security endpoints
सिक्युरिटी एंडपॉइंट्स
"""
from typing import Optional, List
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import get_current_active_user, require_role
from app.models.user import User, UserRole
from app.models.computer import Computer
from app.models.security import (
    SecurityScan, AntivirusInfo, Vulnerability, ComplianceCheck,
    FirewallRule, BitLockerInfo, USBDevice, LocalAdmin,
    SuspiciousProcess, FailedLogin,
    ScanStatus, AntivirusProduct, AntivirusStatus, VulnerabilitySeverity, ComplianceStatus
)

# Separate routers
scans_router = APIRouter()
av_router = APIRouter()
vulns_router = APIRouter()
compliance_router = APIRouter()
firewall_router = APIRouter()
bitlocker_router = APIRouter()
usb_router = APIRouter()
admins_router = APIRouter()
processes_router = APIRouter()
logins_router = APIRouter()


# ==================== Security Scans ====================

@scans_router.get("", response_model=dict)
async def list_scans(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    status: Optional[ScanStatus] = None,
    computer_id: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List security scans"""
    query = select(SecurityScan).options(selectinload(SecurityScan.computer))

    if status:
        query = query.where(SecurityScan.status == status)
    if computer_id:
        query = query.where(SecurityScan.computer_id == computer_id)

    # Site restriction
    from app.models.user import UserRole
    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        query = query.join(SecurityScan.computer).where(Computer.site_id == current_user.site_id)

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(SecurityScan.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    scans = result.scalars().all()

    return {"items": scans, "total": total, "page": page, "page_size": page_size}


@scans_router.post("/{computer_id}/start", response_model=dict)
async def start_scan(
    computer_id: str,
    scan_type: str = "full",
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.TECHNICIAN])),
    db: AsyncSession = Depends(get_db),
):
    """Start security scan on computer"""
    result = await db.execute(select(Computer).where(Computer.id == computer_id))
    computer = result.scalar_one_or_none()
    if not computer:
        raise HTTPException(status_code=404, detail="Computer not found")

    scan = SecurityScan(
        computer_id=computer_id,
        scan_type=scan_type,
        status=ScanStatus.PENDING,
        triggered_by=current_user.id,
    )
    db.add(scan)
    await db.commit()
    await db.refresh(scan)

    # TODO: Trigger actual scan via agent
    return {"scan": scan, "message": "Scan started"}


# ==================== Antivirus ====================

@av_router.get("/{computer_id}", response_model=dict)
async def get_antivirus_info(
    computer_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get antivirus status for computer"""
    result = await db.execute(
        select(AntivirusInfo).where(AntivirusInfo.computer_id == computer_id)
    )
    av = result.scalar_one_or_none()
    if not av:
        raise HTTPException(status_code=404, detail="Antivirus info not found")
    return av


@av_router.get("", response_model=dict)
async def list_antivirus_status(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    product: Optional[AntivirusProduct] = None,
    status: Optional[AntivirusStatus] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List antivirus status across all computers"""
    query = select(AntivirusInfo).options(selectinload(AntivirusInfo.computer))

    if product:
        query = query.where(AntivirusInfo.product == product)
    if status:
        query = query.where(AntivirusInfo.status == status)

    # Site restriction
    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        query = query.join(AntivirusInfo.computer).where(Computer.site_id == current_user.site_id)

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(AntivirusInfo.last_update.desc().nullslast()).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    items = result.scalars().all()

    return {"items": items, "total": total, "page": page, "page_size": page_size}


@av_router.get("/summary/dashboard", response_model=dict)
async def get_av_dashboard(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get antivirus dashboard summary"""
    query = select(
        AntivirusInfo.status,
        func.count(AntivirusInfo.id),
    ).group_by(AntivirusInfo.status)

    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        query = query.join(AntivirusInfo.computer).where(Computer.site_id == current_user.site_id)

    result = await db.execute(query)
    rows = result.all()

    summary = {s.value: 0 for s in AntivirusStatus}
    for status, count in rows:
        summary[status.value] = count

    # Outdated definitions
    cutoff = datetime.utcnow() - timedelta(days=7)
    outdated_query = select(func.count(AntivirusInfo.id)).where(
        AntivirusInfo.definition_date < cutoff
    )
    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        outdated_query = outdated_query.join(AntivirusInfo.computer).where(Computer.site_id == current_user.site_id)
    outdated = await db.scalar(outdated_query)

    return {
        "status_counts": summary,
        "outdated_definitions": outdated,
        "total": sum(summary.values()),
    }


# ==================== Vulnerabilities ====================

@vulns_router.get("", response_model=dict)
async def list_vulnerabilities(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    severity: Optional[VulnerabilitySeverity] = None,
    computer_id: Optional[str] = None,
    is_patched: Optional[bool] = None,
    cve_id: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List vulnerabilities"""
    query = select(Vulnerability).options(selectinload(Vulnerability.computer))

    if severity:
        query = query.where(Vulnerability.severity == severity)
    if computer_id:
        query = query.where(Vulnerability.computer_id == computer_id)
    if is_patched is not None:
        query = query.where(Vulnerability.is_patched == is_patched)
    if cve_id:
        query = query.where(Vulnerability.cve_id == cve_id)

    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        query = query.join(Vulnerability.computer).where(Computer.site_id == current_user.site_id)

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(Vulnerability.severity, Vulnerability.published_date.desc()).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    vulns = result.scalars().all()

    return {"items": vulns, "total": total, "page": page, "page_size": page_size}


@vulns_router.get("/summary", response_model=dict)
async def get_vulnerability_summary(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get vulnerability summary"""
    query = select(
        Vulnerability.severity,
        func.count(Vulnerability.id),
    ).group_by(Vulnerability.severity)

    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        query = query.join(Vulnerability.computer).where(Computer.site_id == current_user.site_id)

    result = await db.execute(query)
    rows = result.all()

    summary = {s.value: 0 for s in VulnerabilitySeverity}
    for severity, count in rows:
        summary[severity.value] = count

    # Unpatched count
    unpatched = await db.scalar(
        select(func.count(Vulnerability.id)).where(Vulnerability.is_patched == False)
    )

    return {
        "by_severity": summary,
        "unpatched": unpatched,
        "total": sum(summary.values()),
    }


@vulns_router.post("/{vuln_id}/mark-patched", response_model=dict)
async def mark_vulnerability_patched(
    vuln_id: str,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.TECHNICIAN])),
    db: AsyncSession = Depends(get_db),
):
    """Mark vulnerability as patched"""
    result = await db.execute(select(Vulnerability).where(Vulnerability.id == vuln_id))
    vuln = result.scalar_one_or_none()
    if not vuln:
        raise HTTPException(status_code=404, detail="Vulnerability not found")

    vuln.is_patched = True
    vuln.patched_at = datetime.utcnow()
    await db.commit()

    return {"message": "Vulnerability marked as patched"}


# ==================== Compliance ====================

@compliance_router.get("/{computer_id}", response_model=dict)
async def get_compliance_checks(
    computer_id: str,
    category: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get compliance checks for computer"""
    query = select(ComplianceCheck).where(ComplianceCheck.computer_id == computer_id)
    if category:
        query = query.where(ComplianceCheck.category == category)

    result = await db.execute(query)
    checks = result.scalars().all()

    # Group by category
    grouped = {}
    for c in checks:
        if c.category not in grouped:
            grouped[c.category] = []
        grouped[c.category].append(c)

    return {"computer_id": computer_id, "checks": grouped}


@compliance_router.get("/summary/dashboard", response_model=dict)
async def get_compliance_dashboard(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get compliance dashboard"""
    query = select(
        ComplianceCheck.category,
        ComplianceCheck.status,
        func.count(ComplianceCheck.id),
    ).group_by(ComplianceCheck.category, ComplianceCheck.status)

    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        query = query.join(ComplianceCheck.computer).where(Computer.site_id == current_user.site_id)

    result = await db.execute(query)
    rows = result.all()

    summary = {}
    for category, status, count in rows:
        if category not in summary:
            summary[category] = {s.value: 0 for s in ComplianceStatus}
        summary[category][status.value] = count

    # Overall score
    total_checks = sum(sum(cat.values()) for cat in summary.values())
    compliant_checks = sum(cat.get("compliant", 0) for cat in summary.values())
    score = round((compliant_checks / total_checks * 100) if total_checks > 0 else 0, 1)

    return {
        "by_category": summary,
        "overall_score": score,
        "total_checks": total_checks,
        "compliant": compliant_checks,
    }


@compliance_router.post("/{computer_id}/run", response_model=dict)
async def run_compliance_check(
    computer_id: str,
    categories: Optional[List[str]] = None,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.TECHNICIAN])),
    db: AsyncSession = Depends(get_db),
):
    """Run compliance checks on computer"""
    # TODO: Trigger actual compliance scan
    return {"message": "Compliance check triggered", "computer_id": computer_id}


# ==================== Firewall ====================

@firewall_router.get("/{computer_id}", response_model=dict)
async def get_firewall_rules(
    computer_id: str,
    enabled_only: bool = False,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get firewall rules for computer"""
    query = select(FirewallRule).where(FirewallRule.computer_id == computer_id)
    if enabled_only:
        query = query.where(FirewallRule.enabled == True)

    result = await db.execute(query.order_by(FirewallRule.name))
    rules = result.scalars().all()

    return {"computer_id": computer_id, "rules": rules}


# ==================== BitLocker ====================

@bitlocker_router.get("/{computer_id}", response_model=dict)
async def get_bitlocker_info(
    computer_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get BitLocker status for computer"""
    result = await db.execute(
        select(BitLockerInfo).where(BitLockerInfo.computer_id == computer_id)
    )
    drives = result.scalars().all()
    return {"computer_id": computer_id, "drives": drives}


@bitlocker_router.get("/summary/dashboard", response_model=dict)
async def get_bitlocker_dashboard(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get BitLocker compliance dashboard"""
    query = select(
        BitLockerInfo.protection_status,
        func.count(BitLockerInfo.id),
    ).group_by(BitLockerInfo.protection_status)

    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        query = query.join(BitLockerInfo.computer).where(Computer.site_id == current_user.site_id)

    result = await db.execute(query)
    rows = result.all()

    return {"status_counts": {r[0]: r[1] for r in rows}}


# ==================== USB Devices ====================

@usb_router.get("/{computer_id}", response_model=dict)
async def get_usb_devices(
    computer_id: str,
    authorized_only: bool = False,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get USB device history for computer"""
    query = select(USBDevice).where(USBDevice.computer_id == computer_id)
    if authorized_only:
        query = query.where(USBDevice.is_authorized == True)

    result = await db.execute(query.order_by(USBDevice.last_seen.desc()))
    devices = result.scalars().all()

    return {"computer_id": computer_id, "devices": devices}


@usb_router.post("/{computer_id}/authorize", response_model=dict)
async def authorize_usb_device(
    computer_id: str,
    device_id: str,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Authorize a USB device"""
    result = await db.execute(
        select(USBDevice).where(
            USBDevice.computer_id == computer_id,
            USBDevice.device_id == device_id
        )
    )
    device = result.scalar_one_or_none()
    if not device:
        raise HTTPException(status_code=404, detail="USB device not found")

    device.is_authorized = True
    await db.commit()
    return {"message": "USB device authorized"}


# ==================== Local Admins ====================

@admins_router.get("/{computer_id}", response_model=dict)
async def get_local_admins(
    computer_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get local administrators on computer"""
    result = await db.execute(
        select(LocalAdmin).where(LocalAdmin.computer_id == computer_id)
    )
    admins = result.scalars().all()
    return {"computer_id": computer_id, "admins": admins}


@admins_router.get("/report/unauthorized", response_model=dict)
async def get_unauthorized_admins_report(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Report on unauthorized local admins"""
    # TODO: Compare against approved list
    result = await db.execute(
        select(LocalAdmin).options(selectinload(LocalAdmin.computer))
        .where(LocalAdmin.is_builtin == False)
    )
    admins = result.scalars().all()

    return {"items": admins, "count": len(admins)}


# ==================== Suspicious Processes ====================

@processes_router.get("", response_model=dict)
async def list_suspicious_processes(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    severity: Optional[VulnerabilitySeverity] = None,
    is_resolved: Optional[bool] = None,
    computer_id: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List suspicious processes"""
    query = select(SuspiciousProcess).options(selectinload(SuspiciousProcess.computer))

    if severity:
        query = query.where(SuspiciousProcess.severity == severity)
    if is_resolved is not None:
        query = query.where(SuspiciousProcess.is_resolved == is_resolved)
    if computer_id:
        query = query.where(SuspiciousProcess.computer_id == computer_id)

    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        query = query.join(SuspiciousProcess.computer).where(Computer.site_id == current_user.site_id)

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(SuspiciousProcess.detected_at.desc()).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    processes = result.scalars().all()

    return {"items": processes, "total": total, "page": page, "page_size": page_size}


@processes_router.post("/{process_id}/resolve", response_model=dict)
async def resolve_suspicious_process(
    process_id: str,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.TECHNICIAN])),
    db: AsyncSession = Depends(get_db),
):
    """Mark suspicious process as resolved"""
    result = await db.execute(select(SuspiciousProcess).where(SuspiciousProcess.id == process_id))
    proc = result.scalar_one_or_none()
    if not proc:
        raise HTTPException(status_code=404, detail="Process not found")

    proc.is_resolved = True
    proc.resolved_at = datetime.utcnow()
    await db.commit()
    return {"message": "Process marked as resolved"}


# ==================== Failed Logins ====================

@logins_router.get("", response_model=dict)
async def list_failed_logins(
    page: int = Query(1, ge=1),
    page_size: int = Query(100, ge=1, le=500),
    computer_id: Optional[str] = None,
    username: Optional[str] = None,
    hours: int = Query(24, ge=1, le=168),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List failed login attempts"""
    since = datetime.utcnow() - timedelta(hours=hours)
    query = select(FailedLogin).options(selectinload(FailedLogin.computer)).where(FailedLogin.attempted_at >= since)

    if computer_id:
        query = query.where(FailedLogin.computer_id == computer_id)
    if username:
        query = query.where(FailedLogin.username.ilike(f"%{username}%"))

    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        query = query.join(FailedLogin.computer).where(Computer.site_id == current_user.site_id)

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(FailedLogin.attempted_at.desc()).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    logins = result.scalars().all()

    return {"items": logins, "total": total, "page": page, "page_size": page_size}


@logins_router.get("/summary/brute-force", response_model=dict)
async def get_brute_force_summary(
    threshold: int = Query(5, ge=1),
    hours: int = Query(1, ge=1),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Detect potential brute force attacks"""
    since = datetime.utcnow() - timedelta(hours=hours)

    query = select(
        FailedLogin.computer_id,
        FailedLogin.username,
        func.count(FailedLogin.id).label("attempts"),
    ).where(FailedLogin.attempted_at >= since).group_by(
        FailedLogin.computer_id, FailedLogin.username
    ).having(func.count(FailedLogin.id) >= threshold)

    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        query = query.join(FailedLogin.computer).where(Computer.site_id == current_user.site_id)

    result = await db.execute(query)
    rows = result.all()

    return {
        "threshold": threshold,
        "hours": hours,
        "potential_attacks": [
            {"computer_id": r[0], "username": r[1], "attempts": r[2]}
            for r in rows
        ],
    }