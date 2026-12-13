"""
Monitoring endpoints
मॉनिटरिंग एंडपॉइंट्स
"""
from typing import Optional, List
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import get_current_active_user
from app.models.user import User
from app.models.computer import Computer
from app.models.monitoring import MonitoringMetric, MetricType

router = APIRouter()


@router.get("/metrics/{computer_id}", response_model=dict)
async def get_computer_metrics(
    computer_id: str,
    metric_type: Optional[MetricType] = None,
    hours: int = Query(24, ge=1, le=168),
    interval: str = Query("raw"),  # raw, 1m, 5m, 15m, 1h
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get monitoring metrics for a computer"""
    # Verify computer access
    computer_result = await db.execute(select(Computer).where(Computer.id == computer_id))
    computer = computer_result.scalar_one_or_none()
    if not computer:
        raise HTTPException(status_code=404, detail="Computer not found")

    since = datetime.utcnow() - timedelta(hours=hours)
    query = select(MonitoringMetric).where(
        and_(
            MonitoringMetric.computer_id == computer_id,
            MonitoringMetric.timestamp >= since,
        )
    )

    if metric_type:
        query = query.where(MonitoringMetric.metric_type == metric_type)

    query = query.order_by(MonitoringMetric.timestamp)
    result = await db.execute(query)
    metrics = result.scalars().all()

    # Group by metric type
    grouped = {}
    for m in metrics:
        key = m.metric_type.value
        if key not in grouped:
            grouped[key] = []
        grouped[key].append({
            "timestamp": m.timestamp.isoformat(),
            "value": m.value,
            "unit": m.unit,
            "metadata": m.metadata,
        })

    return {
        "computer_id": computer_id,
        "hours": hours,
        "metrics": grouped,
    }


@router.get("/realtime/{computer_id}", response_model=dict)
async def get_realtime_metrics(
    computer_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get latest metrics for real-time dashboard"""
    # Get latest metric for each type
    subquery = select(
        MonitoringMetric.metric_type,
        func.max(MonitoringMetric.timestamp).label("max_ts")
    ).where(
        and_(
            MonitoringMetric.computer_id == computer_id,
            MonitoringMetric.timestamp >= datetime.utcnow() - timedelta(minutes=5),
        )
    ).group_by(MonitoringMetric.metric_type).subquery()

    query = select(MonitoringMetric).join(
        subquery,
        and_(
            MonitoringMetric.metric_type == subquery.c.metric_type,
            MonitoringMetric.timestamp == subquery.c.max_ts,
        )
    ).where(MonitoringMetric.computer_id == computer_id)

    result = await db.execute(query)
    metrics = result.scalars().all()

    return {
        "computer_id": computer_id,
        "timestamp": datetime.utcnow().isoformat(),
        "metrics": {
            m.metric_type.value: {
                "value": m.value,
                "unit": m.unit,
                "timestamp": m.timestamp.isoformat(),
            }
            for m in metrics
        },
    }


@router.get("/summary", response_model=dict)
async def get_monitoring_summary(
    site_id: Optional[str] = None,
    group_id: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get monitoring summary for dashboard"""
    from app.models.user import UserRole

    # Base query for computers
    comp_query = select(Computer.id)
    if site_id:
        comp_query = comp_query.where(Computer.site_id == site_id)
    elif current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        comp_query = comp_query.where(Computer.site_id == current_user.site_id)
    if group_id:
        comp_query = comp_query.where(Computer.group_id == group_id)

    comp_result = await db.execute(comp_query)
    computer_ids = [row[0] for row in comp_result.all()]

    if not computer_ids:
        return {"computers": 0, "metrics": {}}

    # Get latest metrics for each computer
    since = datetime.utcnow() - timedelta(minutes=10)
    query = select(MonitoringMetric).where(
        and_(
            MonitoringMetric.computer_id.in_(computer_ids),
            MonitoringMetric.timestamp >= since,
        )
    ).order_by(MonitoringMetric.computer_id, MonitoringMetric.metric_type, MonitoringMetric.timestamp.desc())

    result = await db.execute(query)
    metrics = result.scalars().all()

    # Process - get latest per computer per metric type
    latest = {}
    for m in metrics:
        key = (m.computer_id, m.metric_type.value)
        if key not in latest:
            latest[key] = m

    # Aggregate
    summary = {
        "computers_monitored": len(computer_ids),
        "timestamp": datetime.utcnow().isoformat(),
        "cpu": {"avg": 0, "max": 0, "critical_count": 0},
        "ram": {"avg": 0, "max": 0, "critical_count": 0},
        "disk": {"avg": 0, "max": 0, "critical_count": 0},
    }

    cpu_vals = []
    ram_vals = []
    disk_vals = []

    for m in latest.values():
        if m.metric_type == MetricType.CPU_USAGE:
            cpu_vals.append(m.value)
            if m.value >= 90:
                summary["cpu"]["critical_count"] += 1
        elif m.metric_type == MetricType.RAM_USAGE:
            ram_vals.append(m.value)
            if m.value >= 90:
                summary["ram"]["critical_count"] += 1
        elif m.metric_type == MetricType.DISK_USAGE:
            disk_vals.append(m.value)
            if m.value >= 90:
                summary["disk"]["critical_count"] += 1

    for vals, key in [(cpu_vals, "cpu"), (ram_vals, "ram"), (disk_vals, "disk")]:
        if vals:
            summary[key]["avg"] = round(sum(vals) / len(vals), 1)
            summary[key]["max"] = round(max(vals), 1)

    return summary


@router.post("/collect/{computer_id}")
async def trigger_metric_collection(
    computer_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Trigger metric collection from agent"""
    # TODO: Send command to agent via message queue
    return {"message": "Metric collection triggered", "computer_id": computer_id}