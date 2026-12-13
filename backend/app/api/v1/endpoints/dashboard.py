"""
Dashboard endpoints
डॅशबोर्ड एंडपॉइंट्स
"""
from typing import Optional
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import get_current_active_user
from app.models.user import User, UserRole
from app.models.computer import Computer, ComputerStatus, OperatingSystem
from app.models.monitoring import MonitoringMetric, MetricType, Alert, AlertStatus
from app.models.deployment import Deployment, DeploymentStatus
from app.models.security import (
    Vulnerability, VulnerabilitySeverity,
    ComplianceCheck, ComplianceStatus,
    AntivirusInfo, AntivirusStatus
)
from app.models.patch import PatchStatus, UpdateStatus
from app.models.ticket import Ticket, TicketStatus, TicketPriority
from app.models.asset import Asset, AssetStatus

router = APIRouter()


@router.get("/overview", response_model=dict)
async def get_dashboard_overview(
    site_id: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get complete dashboard overview"""
    # Base computer query
    comp_query = select(Computer.id)
    if site_id:
        comp_query = comp_query.where(Computer.site_id == site_id)
    elif current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        comp_query = comp_query.where(Computer.site_id == current_user.site_id)

    comp_result = await db.execute(comp_query)
    computer_ids = [r[0] for r in comp_result.all()]

    # Total computers
    total_computers = len(computer_ids)

    # Online/Offline
    status_query = select(
        Computer.status,
        func.count(Computer.id),
    ).where(Computer.id.in_(computer_ids)).group_by(Computer.status)
    status_result = await db.execute(status_query)
    status_counts = {s.value: 0 for s in ComputerStatus}
    for status, count in status_result.all():
        status_counts[status.value] = count

    # Windows versions
    os_query = select(
        Computer.os,
        func.count(Computer.id),
    ).where(Computer.id.in_(computer_ids)).group_by(Computer.os)
    os_result = await db.execute(os_query)
    os_distribution = {str(r[0]): r[1] for r in os_result.all()}

    # Hardware summary (from latest hardware info)
    hw_query = select(
        func.avg(HardwareInfo.total_ram_gb).label("avg_ram"),
        func.avg(HardwareInfo.cpu_cores).label("avg_cpu_cores"),
    ).where(HardwareInfo.computer_id.in_(computer_ids))
    from app.models.computer import HardwareInfo
    hw_result = await db.execute(hw_query)
    hw_row = hw_result.first()

    # Software count
    sw_query = select(func.count(SoftwareInfo.id.distinct())).where(SoftwareInfo.computer_id.in_(computer_ids))
    from app.models.computer import SoftwareInfo
    total_software = await db.scalar(sw_query)

    # Security score
    vuln_query = select(
        Vulnerability.severity,
        func.count(Vulnerability.id),
    ).where(
        Vulnerability.computer_id.in_(computer_ids),
        Vulnerability.is_patched == False,
    ).group_by(Vulnerability.severity)
    vuln_result = await db.execute(vuln_query)
    vuln_counts = {s.value: 0 for s in VulnerabilitySeverity}
    for sev, count in vuln_result.all():
        vuln_counts[sev.value] = count

    # Compliance
    comp_check_query = select(
        ComplianceCheck.status,
        func.count(ComplianceCheck.id),
    ).where(ComplianceCheck.computer_id.in_(computer_ids)).group_by(ComplianceCheck.status)
    comp_check_result = await db.execute(comp_check_query)
    compliance_counts = {s.value: 0 for s in ComplianceStatus}
    for status, count in comp_check_result.all():
        compliance_counts[status.value] = count

    total_checks = sum(compliance_counts.values())
    compliant_checks = compliance_counts.get("compliant", 0)
    security_score = round((compliant_checks / total_checks * 100) if total_checks > 0 else 100, 1)

    # Patch compliance
    patch_query = select(
        PatchStatus.status,
        func.count(PatchStatus.id),
    ).where(PatchStatus.computer_id.in_(computer_ids)).group_by(PatchStatus.status)
    patch_result = await db.execute(patch_query)
    patch_counts = {s.value: 0 for s in UpdateStatus}
    for status, count in patch_result.all():
        patch_counts[status.value] = count

    total_patches = sum(patch_counts.values())
    installed_patches = patch_counts.get("installed", 0)
    patch_compliance = round((installed_patches / total_patches * 100) if total_patches > 0 else 100, 1)

    # Deployment status
    dep_query = select(
        Deployment.status,
        func.count(Deployment.id),
    ).group_by(Deployment.status)
    dep_result = await db.execute(dep_query)
    dep_counts = {s.value: 0 for s in DeploymentStatus}
    for status, count in dep_result.all():
        dep_counts[status.value] = count

    # AD Users (Active/Disabled)
    from app.models.ad import ADUser
    ad_query = select(
        ADUser.is_enabled,
        func.count(ADUser.id),
    ).group_by(ADUser.is_enabled)
    ad_result = await db.execute(ad_query)
    ad_counts = {"active": 0, "disabled": 0}
    for enabled, count in ad_result.all():
        ad_counts["active" if enabled else "disabled"] = count

    # Critical alerts
    alert_query = select(func.count(Alert.id)).where(
        Alert.computer_id.in_(computer_ids),
        Alert.status == AlertStatus.ACTIVE,
        Alert.severity.in_([AlertSeverity.CRITICAL, AlertSeverity.WARNING]),
    )
    from app.models.monitoring import AlertSeverity
    critical_alerts = await db.scalar(alert_query)

    return {
        "computers": {
            "total": total_computers,
            "online": status_counts.get("online", 0),
            "offline": status_counts.get("offline", 0),
            "unknown": status_counts.get("unknown", 0),
            "maintenance": status_counts.get("maintenance", 0),
        },
        "windows_versions": os_distribution,
        "hardware": {
            "avg_ram_gb": round(hw_row.avg_ram, 1) if hw_row and hw_row.avg_ram else 0,
            "avg_cpu_cores": round(hw_row.avg_cpu_cores, 1) if hw_row and hw_row.avg_cpu_cores else 0,
        },
        "software": {
            "unique_applications": total_software or 0,
        },
        "security": {
            "score": security_score,
            "vulnerabilities": vuln_counts,
            "compliance": compliance_counts,
        },
        "patches": {
            "compliance": patch_compliance,
            "status": patch_counts,
        },
        "deployments": dep_counts,
        "ad_users": ad_counts,
        "critical_alerts": critical_alerts,
    }


@router.get("/widgets/{widget_name}", response_model=dict)
async def get_dashboard_widget(
    widget_name: str,
    site_id: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get specific dashboard widget data"""
    comp_query = select(Computer.id)
    if site_id:
        comp_query = comp_query.where(Computer.site_id == site_id)
    elif current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        comp_query = comp_query.where(Computer.site_id == current_user.site_id)

    comp_result = await db.execute(comp_query)
    computer_ids = [r[0] for r in comp_result.all()]

    if widget_name == "computer_status":
        query = select(Computer.status, func.count(Computer.id)).where(
            Computer.id.in_(computer_ids)
        ).group_by(Computer.status)
        result = await db.execute(query)
        return {"data": {r[0].value: r[1] for r in result.all()}}

    elif widget_name == "os_distribution":
        query = select(Computer.os, func.count(Computer.id)).where(
            Computer.id.in_(computer_ids)
        ).group_by(Computer.os)
        result = await db.execute(query)
        return {"data": {str(r[0]): r[1] for r in result.all()}}

    elif widget_name == "top_cpu":
        since = datetime.utcnow() - timedelta(minutes=10)
        query = select(
            Computer.hostname,
            MonitoringMetric.value,
        ).join(MonitoringMetric).where(
            MonitoringMetric.computer_id.in_(computer_ids),
            MonitoringMetric.metric_type == MetricType.CPU_USAGE,
            MonitoringMetric.timestamp >= since,
        ).order_by(MonitoringMetric.value.desc()).limit(10)
        result = await db.execute(query)
        return {"data": [{"hostname": r[0], "cpu": r[1]} for r in result.all()]}

    elif widget_name == "top_ram":
        since = datetime.utcnow() - timedelta(minutes=10)
        query = select(
            Computer.hostname,
            MonitoringMetric.value,
        ).join(MonitoringMetric).where(
            MonitoringMetric.computer_id.in_(computer_ids),
            MonitoringMetric.metric_type == MetricType.RAM_USAGE,
            MonitoringMetric.timestamp >= since,
        ).order_by(MonitoringMetric.value.desc()).limit(10)
        result = await db.execute(query)
        return {"data": [{"hostname": r[0], "ram": r[1]} for r in result.all()]}

    elif widget_name == "disk_usage":
        since = datetime.utcnow() - timedelta(minutes=10)
        query = select(
            Computer.hostname,
            MonitoringMetric.value,
        ).join(MonitoringMetric).where(
            MonitoringMetric.computer_id.in_(computer_ids),
            MonitoringMetric.metric_type == MetricType.DISK_USAGE,
            MonitoringMetric.timestamp >= since,
        ).order_by(MonitoringMetric.value.desc()).limit(10)
        result = await db.execute(query)
        return {"data": [{"hostname": r[0], "disk": r[1]} for r in result.all()]}

    elif widget_name == "recent_alerts":
        query = select(Alert).options(
            selectinload(Alert.computer)
        ).where(
            Alert.computer_id.in_(computer_ids),
            Alert.status == AlertStatus.ACTIVE,
        ).order_by(Alert.created_at.desc()).limit(10)
        result = await db.execute(query)
        alerts = result.scalars().all()
        return {"data": alerts}

    elif widget_name == "patch_compliance":
        query = select(
            PatchStatus.status,
            func.count(PatchStatus.id),
        ).where(PatchStatus.computer_id.in_(computer_ids)).group_by(PatchStatus.status)
        result = await db.execute(query)
        return {"data": {r[0].value: r[1] for r in result.all()}}

    elif widget_name == "deployment_status":
        query = select(Deployment.status, func.count(Deployment.id)).group_by(Deployment.status)
        result = await db.execute(query)
        return {"data": {r[0].value: r[1] for r in result.all()}}

    elif widget_name == "security_score":
        vuln_query = select(
            Vulnerability.severity,
            func.count(Vulnerability.id),
        ).where(
            Vulnerability.computer_id.in_(computer_ids),
            Vulnerability.is_patched == False,
        ).group_by(Vulnerability.severity)
        vuln_result = await db.execute(vuln_query)
        vuln_counts = {s.value: 0 for s in VulnerabilitySeverity}
        for sev, count in vuln_result.all():
            vuln_counts[sev.value] = count
        return {"data": vuln_counts}

    else:
        return {"data": {}, "error": f"Unknown widget: {widget_name}"}


@router.get("/trends/{metric}", response_model=dict)
async def get_trend_data(
    metric: str,
    hours: int = Query(24, ge=1, le=168),
    site_id: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get trend data for charts"""
    comp_query = select(Computer.id)
    if site_id:
        comp_query = comp_query.where(Computer.site_id == site_id)
    elif current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        comp_query = comp_query.where(Computer.site_id == current_user.site_id)

    comp_result = await db.execute(comp_query)
    computer_ids = [r[0] for r in comp_result.all()]

    since = datetime.utcnow() - timedelta(hours=hours)

    metric_map = {
        "cpu": MetricType.CPU_USAGE,
        "ram": MetricType.RAM_USAGE,
        "disk": MetricType.DISK_USAGE,
        "network_in": MetricType.NETWORK_IN,
        "network_out": MetricType.NETWORK_OUT,
    }

    if metric not in metric_map:
        return {"data": [], "error": "Invalid metric"}

    query = select(
        func.date_trunc('hour', MonitoringMetric.timestamp).label("hour"),
        func.avg(MonitoringMetric.value).label("avg_value"),
        func.max(MonitoringMetric.value).label("max_value"),
    ).where(
        MonitoringMetric.computer_id.in_(computer_ids),
        MonitoringMetric.metric_type == metric_map[metric],
        MonitoringMetric.timestamp >= since,
    ).group_by("hour").order_by("hour")

    result = await db.execute(query)
    rows = result.all()

    return {
        "metric": metric,
        "hours": hours,
        "data": [
            {
                "timestamp": r[0].isoformat() if r[0] else None,
                "avg": round(r[1], 1) if r[1] else 0,
                "max": round(r[2], 1) if r[2] else 0,
            }
            for r in rows
        ],
    }