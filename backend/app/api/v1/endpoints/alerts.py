"""
Alert endpoints
अॅलर्ट एंडपॉइंट्स
"""
from typing import Optional, List
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import get_current_active_user, require_role
from app.models.user import User, UserRole
from app.models.monitoring import Alert, AlertRule, AlertSeverity, AlertStatus, MetricType

router = APIRouter()
rules_router = APIRouter()


# ==================== Alert Endpoints ====================

@router.get("", response_model=dict)
async def list_alerts(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    status: Optional[AlertStatus] = None,
    severity: Optional[AlertSeverity] = None,
    computer_id: Optional[str] = None,
    rule_id: Optional[str] = None,
    site_id: Optional[str] = None,
    hours: int = Query(24, ge=1, le=720),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List alerts with filtering"""
    since = datetime.utcnow() - timedelta(hours=hours)

    query = select(Alert).options(
        selectinload(Alert.computer),
        selectinload(Alert.rule),
        selectinload(Alert.acknowledged_by_user),
    ).where(Alert.created_at >= since)

    if status:
        query = query.where(Alert.status == status)
    if severity:
        query = query.where(Alert.severity == severity)
    if computer_id:
        query = query.where(Alert.computer_id == computer_id)
    if rule_id:
        query = query.where(Alert.rule_id == rule_id)
    if site_id:
        query = query.join(Alert.computer).where(Computer.site_id == site_id)
    elif current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        query = query.join(Alert.computer).where(Computer.site_id == current_user.site_id)

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(Alert.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    alerts = result.scalars().all()

    return {
        "items": alerts,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size,
    }


@router.get("/summary", response_model=dict)
async def get_alert_summary(
    site_id: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get alert summary for dashboard"""
    query = select(
        Alert.status,
        Alert.severity,
        func.count(Alert.id),
    ).group_by(Alert.status, Alert.severity)

    if site_id:
        query = query.join(Alert.computer).where(Computer.site_id == site_id)
    elif current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        query = query.join(Alert.computer).where(Computer.site_id == current_user.site_id)

    result = await db.execute(query)
    rows = result.all()

    summary = {
        "active": {"critical": 0, "warning": 0, "info": 0},
        "acknowledged": {"critical": 0, "warning": 0, "info": 0},
        "resolved": {"critical": 0, "warning": 0, "info": 0},
        "total_active": 0,
    }

    for status, severity, count in rows:
        if status in summary and severity.value in summary[status]:
            summary[status][severity.value] = count
        if status == AlertStatus.ACTIVE:
            summary["total_active"] += count

    return summary


@router.post("/{alert_id}/acknowledge", response_model=dict)
async def acknowledge_alert(
    alert_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Acknowledge an alert"""
    result = await db.execute(select(Alert).where(Alert.id == alert_id))
    alert = result.scalar_one_or_none()

    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    if alert.status != AlertStatus.ACTIVE:
        raise HTTPException(status_code=400, detail="Alert is not active")

    alert.status = AlertStatus.ACKNOWLEDGED
    alert.acknowledged_by = current_user.id
    alert.acknowledged_at = datetime.utcnow()
    await db.commit()

    return {"message": "Alert acknowledged", "alert": alert}


@router.post("/{alert_id}/resolve", response_model=dict)
async def resolve_alert(
    alert_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Resolve an alert"""
    result = await db.execute(select(Alert).where(Alert.id == alert_id))
    alert = result.scalar_one_or_none()

    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    alert.status = AlertStatus.RESOLVED
    alert.resolved_at = datetime.utcnow()
    await db.commit()

    return {"message": "Alert resolved", "alert": alert}


@router.post("/bulk-acknowledge", response_model=dict)
async def bulk_acknowledge_alerts(
    alert_ids: List[str],
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Acknowledge multiple alerts"""
    result = await db.execute(select(Alert).where(Alert.id.in_(alert_ids)))
    alerts = result.scalars().all()

    for alert in alerts:
        if alert.status == AlertStatus.ACTIVE:
            alert.status = AlertStatus.ACKNOWLEDGED
            alert.acknowledged_by = current_user.id
            alert.acknowledged_at = datetime.utcnow()

    await db.commit()
    return {"message": f"Acknowledged {len(alerts)} alerts"}


# ==================== Alert Rule Endpoints ====================

@rules_router.get("", response_model=dict)
async def list_alert_rules(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    is_enabled: Optional[bool] = None,
    metric_type: Optional[MetricType] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List alert rules"""
    query = select(AlertRule)

    if is_enabled is not None:
        query = query.where(AlertRule.is_enabled == is_enabled)
    if metric_type:
        query = query.where(AlertRule.metric_type == metric_type)

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(AlertRule.name).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    rules = result.scalars().all()

    return {
        "items": rules,
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@rules_router.get("/{rule_id}", response_model=dict)
async def get_alert_rule(
    rule_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get alert rule details"""
    result = await db.execute(select(AlertRule).where(AlertRule.id == rule_id))
    rule = result.scalar_one_or_none()

    if not rule:
        raise HTTPException(status_code=404, detail="Alert rule not found")

    return rule


@rules_router.post("", response_model=dict, status_code=status.HTTP_201_CREATED)
async def create_alert_rule(
    data: dict,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Create alert rule"""
    rule = AlertRule(**data)
    db.add(rule)
    await db.commit()
    await db.refresh(rule)
    return {"rule": rule, "message": "Alert rule created successfully"}


@rules_router.put("/{rule_id}", response_model=dict)
async def update_alert_rule(
    rule_id: str,
    data: dict,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Update alert rule"""
    result = await db.execute(select(AlertRule).where(AlertRule.id == rule_id))
    rule = result.scalar_one_or_none()

    if not rule:
        raise HTTPException(status_code=404, detail="Alert rule not found")

    for key, value in data.items():
        if hasattr(rule, key):
            setattr(rule, key, value)

    await db.commit()
    await db.refresh(rule)
    return {"rule": rule, "message": "Alert rule updated successfully"}


@rules_router.delete("/{rule_id}")
async def delete_alert_rule(
    rule_id: str,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Delete alert rule"""
    result = await db.execute(select(AlertRule).where(AlertRule.id == rule_id))
    rule = result.scalar_one_or_none()

    if not rule:
        raise HTTPException(status_code=404, detail="Alert rule not found")

    await db.delete(rule)
    await db.commit()
    return {"message": "Alert rule deleted successfully"}


@rules_router.post("/{rule_id}/test", response_model=dict)
async def test_alert_rule(
    rule_id: str,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Test alert rule against current metrics"""
    result = await db.execute(select(AlertRule).where(AlertRule.id == rule_id))
    rule = result.scalar_one_or_none()

    if not rule:
        raise HTTPException(status_code=404, detail="Alert rule not found")

    # TODO: Evaluate rule against recent metrics
    return {"message": "Rule test triggered", "rule_id": rule_id}


# Need to import timedelta
from datetime import timedelta
from app.models.computer import Computer