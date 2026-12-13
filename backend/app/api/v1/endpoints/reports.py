"""
Reports endpoints
रिपोर्ट्स एंडपॉइंट्स
"""
from typing import Optional, List
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import get_current_active_user, require_role
from app.models.user import User, UserRole
from app.models.computer import Computer, HardwareInfo, SoftwareInfo
from app.models.monitoring import Alert, AlertStatus
from app.models.deployment import Deployment, DeploymentTask, DeploymentStatus
from app.models.security import Vulnerability, ComplianceCheck, AntivirusInfo
from app.models.patch import PatchStatus, WindowsUpdate
from app.models.ticket import Ticket, TicketStatus
from app.models.asset import Asset, AssetStatus
from app.models.ad import ADUser, ADComputer

router = APIRouter()


@router.get("/inventory/computers", response_model=dict)
async def computer_inventory_report(
    format: str = Query("json", pattern="^(json|csv)$"),
    site_id: Optional[str] = None,
    group_id: Optional[str] = None,
    status: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Computer inventory report"""
    query = select(Computer).options(
        selectinload(Computer.hardware),
        selectinload(Computer.site),
        selectinload(Computer.group),
    )

    if site_id:
        query = query.where(Computer.site_id == site_id)
    elif current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        query = query.where(Computer.site_id == current_user.site_id)
    if group_id:
        query = query.where(Computer.group_id == group_id)
    if status:
        query = query.where(Computer.status == status)

    result = await db.execute(query)
    computers = result.scalars().all()

    data = []
    for c in computers:
        hw = c.hardware
        data.append({
            "hostname": c.hostname,
            "ip_address": c.ip_address,
            "mac_address": c.mac_address,
            "status": c.status.value if c.status else "unknown",
            "os": c.os.value if c.os else "unknown",
            "os_version": c.os_version,
            "domain": c.domain,
            "cpu": hw.cpu_name if hw else None,
            "cpu_cores": hw.cpu_cores if hw else None,
            "ram_gb": hw.total_ram_gb if hw else None,
            "disk_info": hw.disk_info if hw else None,
            "last_seen": c.last_seen.isoformat() if c.last_seen else None,
            "site": c.site.name if c.site else None,
            "group": c.group.name if c.group else None,
        })

    if format == "csv":
        import csv
        import io
        output = io.StringIO()
        if data:
            writer = csv.DictWriter(output, fieldnames=data[0].keys())
            writer.writeheader()
            writer.writerows(data)
        return Response(content=output.getvalue(), media_type="text/csv")

    return {"items": data, "count": len(data)}


@router.get("/inventory/software", response_model=dict)
async def software_inventory_report(
    format: str = Query("json", pattern="^(json|csv)$"),
    computer_id: Optional[str] = None,
    publisher: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Software inventory report"""
    query = select(SoftwareInfo).options(selectinload(SoftwareInfo.computer))

    if computer_id:
        query = query.where(SoftwareInfo.computer_id == computer_id)
    if publisher:
        query = query.where(SoftwareInfo.publisher.ilike(f"%{publisher}%"))

    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        query = query.join(SoftwareInfo.computer).where(Computer.site_id == current_user.site_id)

    result = await db.execute(query)
    software = result.scalars().all()

    data = []
    for s in software:
        data.append({
            "computer": s.computer.hostname if s.computer else "Unknown",
            "name": s.name,
            "version": s.version,
            "publisher": s.publisher,
            "install_date": s.install_date.isoformat() if s.install_date else None,
            "size_mb": s.size_mb,
            "architecture": s.architecture,
        })

    if format == "csv":
        import csv, io
        output = io.StringIO()
        if data:
            writer = csv.DictWriter(output, fieldnames=data[0].keys())
            writer.writeheader()
            writer.writerows(data)
        return Response(content=output.getvalue(), media_type="text/csv")

    return {"items": data, "count": len(data)}


@router.get("/security/vulnerabilities", response_model=dict)
async def vulnerability_report(
    format: str = Query("json", pattern="^(json|csv)$"),
    severity: Optional[str] = None,
    is_patched: Optional[bool] = None,
    days: int = Query(30, ge=1),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Vulnerability report"""
    since = datetime.utcnow() - timedelta(days=days)

    query = select(Vulnerability).options(
        selectinload(Vulnerability.computer)
    ).where(Vulnerability.published_date >= since)

    if severity:
        query = query.where(Vulnerability.severity == severity)
    if is_patched is not None:
        query = query.where(Vulnerability.is_patched == is_patched)

    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        query = query.join(Vulnerability.computer).where(Computer.site_id == current_user.site_id)

    result = await db.execute(query)
    vulns = result.scalars().all()

    data = []
    for v in vulns:
        data.append({
            "computer": v.computer.hostname if v.computer else "Unknown",
            "cve_id": v.cve_id,
            "title": v.title,
            "severity": v.severity.value,
            "cvss_score": v.cvss_score,
            "affected_software": v.affected_software,
            "affected_version": v.affected_version,
            "fixed_version": v.fixed_version,
            "is_patched": v.is_patched,
            "patched_at": v.patched_at.isoformat() if v.patched_at else None,
            "published_date": v.published_date.isoformat() if v.published_date else None,
        })

    if format == "csv":
        import csv, io
        output = io.StringIO()
        if data:
            writer = csv.DictWriter(output, fieldnames=data[0].keys())
            writer.writeheader()
            writer.writerows(data)
        return Response(content=output.getvalue(), media_type="text/csv")

    return {"items": data, "count": len(data)}


@router.get("/security/compliance", response_model=dict)
async def compliance_report(
    format: str = Query("json", pattern="^(json|csv)$"),
    category: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Compliance report"""
    query = select(ComplianceCheck).options(selectinload(ComplianceCheck.computer))

    if category:
        query = query.where(ComplianceCheck.category == category)

    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        query = query.join(ComplianceCheck.computer).where(Computer.site_id == current_user.site_id)

    result = await db.execute(query)
    checks = result.scalars().all()

    # Group by computer
    by_computer = {}
    for c in checks:
        if c.computer_id not in by_computer:
            by_computer[c.computer_id] = {"computer": c.computer.hostname if c.computer else "Unknown", "checks": []}
        by_computer[c.computer_id]["checks"].append({
            "category": c.category,
            "check_name": c.check_name,
            "status": c.status.value,
            "expected": c.expected_value,
            "actual": c.actual_value,
            "severity": c.severity.value,
        })

    data = list(by_computer.values())

    if format == "csv":
        import csv, io
        output = io.StringIO()
        # Flatten for CSV
        flat = []
        for comp in data:
            for check in comp["checks"]:
                flat.append({**{"computer": comp["computer"]}, **check})
        if flat:
            writer = csv.DictWriter(output, fieldnames=flat[0].keys())
            writer.writeheader()
            writer.writerows(flat)
        return Response(content=output.getvalue(), media_type="text/csv")

    return {"items": data, "computers": len(data)}


@router.get("/patches/compliance", response_model=dict)
async def patch_compliance_report(
    format: str = Query("json", pattern="^(json|csv)$"),
    site_id: Optional[str] = None,
    group_id: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Patch compliance report"""
    comp_query = select(Computer.id)
    if site_id:
        comp_query = comp_query.where(Computer.site_id == site_id)
    elif current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        comp_query = comp_query.where(Computer.site_id == current_user.site_id)
    if group_id:
        comp_query = comp_query.where(Computer.group_id == group_id)

    comp_result = await db.execute(comp_query)
    computer_ids = [r[0] for r in comp_result.all()]

    # Get patch statuses with update info
    query = select(PatchStatus, WindowsUpdate, Computer).join(
        WindowsUpdate, PatchStatus.update_id == WindowsUpdate.id
    ).join(
        Computer, PatchStatus.computer_id == Computer.id
    ).where(PatchStatus.computer_id.in_(computer_ids))

    result = await db.execute(query)
    rows = result.all()

    data = []
    for ps, wu, comp in rows:
        data.append({
            "computer": comp.hostname,
            "update_id": wu.update_id,
            "title": wu.title,
            "classification": wu.classification.value if wu.classification else None,
            "severity": wu.severity,
            "status": ps.status.value,
            "approval": ps.approval_status.value,
            "installed_at": ps.installed_at.isoformat() if ps.installed_at else None,
            "release_date": wu.release_date.isoformat() if wu.release_date else None,
        })

    if format == "csv":
        import csv, io
        output = io.StringIO()
        if data:
            writer = csv.DictWriter(output, fieldnames=data[0].keys())
            writer.writeheader()
            writer.writerows(data)
        return Response(content=output.getvalue(), media_type="text/csv")

    return {"items": data, "count": len(data)}


@router.get("/deployments/history", response_model=dict)
async def deployment_history_report(
    format: str = Query("json", pattern="^(json|csv)$"),
    days: int = Query(30, ge=1),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Deployment history report"""
    since = datetime.utcnow() - timedelta(days=days)

    query = select(Deployment).options(
        selectinload(Deployment.package),
        selectinload(Deployment.tasks).selectinload(DeploymentTask.computer),
    ).where(Deployment.created_at >= since)

    result = await db.execute(query)
    deployments = result.scalars().all()

    data = []
    for d in deployments:
        success = sum(1 for t in d.tasks if t.status.value == "success")
        failed = sum(1 for t in d.tasks if t.status.value == "failed")
        data.append({
            "deployment": d.name,
            "package": d.package.name if d.package else None,
            "package_version": d.package.version if d.package else None,
            "status": d.status.value,
            "started_at": d.started_at.isoformat() if d.started_at else None,
            "completed_at": d.completed_at.isoformat() if d.completed_at else None,
            "total_targets": len(d.tasks),
            "success": success,
            "failed": failed,
            "success_rate": round((success / len(d.tasks) * 100) if d.tasks else 0, 1),
        })

    if format == "csv":
        import csv, io
        output = io.StringIO()
        if data:
            writer = csv.DictWriter(output, fieldnames=data[0].keys())
            writer.writeheader()
            writer.writerows(data)
        return Response(content=output.getvalue(), media_type="text/csv")

    return {"items": data, "count": len(data)}


@router.get("/ad/users", response_model=dict)
async def ad_users_report(
    format: str = Query("json", pattern="^(json|csv)$"),
    is_enabled: Optional[bool] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """AD users report"""
    query = select(ADUser)

    if is_enabled is not None:
        query = query.where(ADUser.is_enabled == is_enabled)

    result = await db.execute(query)
    users = result.scalars().all()

    data = []
    for u in users:
        data.append({
            "sam_account_name": u.sam_account_name,
            "display_name": u.display_name,
            "email": u.email,
            "department": u.department,
            "title": u.title,
            "is_enabled": u.is_enabled,
            "is_locked": u.is_locked,
            "last_logon": u.last_logon.isoformat() if u.last_logon else None,
            "password_last_set": u.password_last_set.isoformat() if u.password_last_set else None,
            "ou_dn": u.ou_dn,
        })

    if format == "csv":
        import csv, io
        output = io.StringIO()
        if data:
            writer = csv.DictWriter(output, fieldnames=data[0].keys())
            writer.writeheader()
            writer.writerows(data)
        return Response(content=output.getvalue(), media_type="text/csv")

    return {"items": data, "count": len(data)}


@router.get("/assets/summary", response_model=dict)
async def asset_summary_report(
    format: str = Query("json", pattern="^(json|csv)$"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Asset summary report"""
    query = select(Asset)

    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        query = query.where(Asset.site_id == current_user.site_id)

    result = await db.execute(query)
    assets = result.scalars().all()

    data = []
    for a in assets:
        data.append({
            "asset_tag": a.asset_tag,
            "serial_number": a.serial_number,
            "name": a.name,
            "type": a.asset_type.value,
            "status": a.status.value,
            "lifecycle_stage": a.lifecycle_stage.value,
            "manufacturer": a.manufacturer,
            "model": a.model,
            "assigned_user": a.assigned_user.username if a.assigned_user else None,
            "site": a.site.name if a.site else None,
            "purchase_date": a.purchase_date.isoformat() if a.purchase_date else None,
            "purchase_cost": a.purchase_cost,
            "warranty_end": a.warranty_end.isoformat() if a.warranty_end else None,
        })

    if format == "csv":
        import csv, io
        output = io.StringIO()
        if data:
            writer = csv.DictWriter(output, fieldnames=data[0].keys())
            writer.writeheader()
            writer.writerows(data)
        return Response(content=output.getvalue(), media_type="text/csv")

    return {"items": data, "count": len(data)}