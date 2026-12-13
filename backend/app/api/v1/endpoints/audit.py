"""
Audit and Change Log endpoints
ऑडिट आणि चेंज लॉग एंडपॉइंट्स
"""
from typing import Optional, List
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import get_current_active_user, require_role
from app.models.user import User, UserRole
from app.models.computer import Computer
from app.models.audit import AuditLog, ChangeLog, SessionLog, APIKey, AuditAction

# Separate routers
logs_router = APIRouter()
changes_router = APIRouter()
sessions_router = APIRouter()
api_router = APIRouter()


# ==================== Audit Logs ====================

@logs_router.get("", response_model=dict)
async def list_audit_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(100, ge=1, le=500),
    user_id: Optional[str] = None,
    action: Optional[AuditAction] = None,
    resource_type: Optional[str] = None,
    resource_id: Optional[str] = None,
    success: Optional[bool] = None,
    hours: int = Query(24, ge=1, le=720),
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """List audit logs (admin only)"""
    since = datetime.utcnow() - timedelta(hours=hours)

    query = select(AuditLog).options(selectinload(AuditLog.user)).where(AuditLog.timestamp >= since)

    if user_id:
        query = query.where(AuditLog.user_id == user_id)
    if action:
        query = query.where(AuditLog.action == action)
    if resource_type:
        query = query.where(AuditLog.resource_type == resource_type)
    if resource_id:
        query = query.where(AuditLog.resource_id == resource_id)
    if success is not None:
        query = query.where(AuditLog.success == success)

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(AuditLog.timestamp.desc()).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    logs = result.scalars().all()

    return {"items": logs, "total": total, "page": page, "page_size": page_size}


@logs_router.get("/summary", response_model=dict)
async def get_audit_summary(
    hours: int = Query(24, ge=1, le=720),
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Get audit log summary"""
    since = datetime.utcnow() - timedelta(hours=hours)

    # By action
    action_query = select(
        AuditLog.action,
        func.count(AuditLog.id),
    ).where(AuditLog.timestamp >= since).group_by(AuditLog.action)
    action_result = await db.execute(action_query)
    by_action = {r[0].value: r[1] for r in action_result.all()}

    # By user
    user_query = select(
        User.username,
        func.count(AuditLog.id),
    ).join(User, AuditLog.user_id == User.id).where(
        AuditLog.timestamp >= since
    ).group_by(User.username).order_by(func.count(AuditLog.id).desc()).limit(10)
    user_result = await db.execute(user_query)
    by_user = [{"username": r[0], "actions": r[1]} for r in user_result.all()]

    # Failed actions
    failed = await db.scalar(
        select(func.count(AuditLog.id)).where(
            AuditLog.timestamp >= since,
            AuditLog.success == False,
        )
    )

    return {
        "hours": hours,
        "by_action": by_action,
        "top_users": by_user,
        "failed_actions": failed,
        "total_actions": sum(by_action.values()),
    }


# ==================== Change Logs ====================

@changes_router.get("", response_model=dict)
async def list_change_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(100, ge=1, le=500),
    computer_id: Optional[str] = None,
    change_type: Optional[str] = None,
    category: Optional[str] = None,
    source: Optional[str] = None,
    hours: int = Query(24, ge=1, le=720),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List change logs"""
    since = datetime.utcnow() - timedelta(hours=hours)

    query = select(ChangeLog).options(
        selectinload(ChangeLog.user),
        selectinload(ChangeLog.computer),
    ).where(ChangeLog.timestamp >= since)

    if computer_id:
        query = query.where(ChangeLog.computer_id == computer_id)
    if change_type:
        query = query.where(ChangeLog.change_type == change_type)
    if category:
        query = query.where(ChangeLog.category == category)
    if source:
        query = query.where(ChangeLog.source == source)

    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        query = query.join(ChangeLog.computer).where(Computer.site_id == current_user.site_id)

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(ChangeLog.timestamp.desc()).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    changes = result.scalars().all()

    return {"items": changes, "total": total, "page": page, "page_size": page_size}


@changes_router.get("/computer/{computer_id}", response_model=dict)
async def get_computer_changes(
    computer_id: str,
    hours: int = Query(168, ge=1),  # 1 week default
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get all changes for a specific computer"""
    since = datetime.utcnow() - timedelta(hours=hours)

    result = await db.execute(
        select(ChangeLog)
        .options(selectinload(ChangeLog.user))
        .where(
            ChangeLog.computer_id == computer_id,
            ChangeLog.timestamp >= since,
        )
        .order_by(ChangeLog.timestamp.desc())
    )
    changes = result.scalars().all()

    # Group by category
    grouped = {}
    for c in changes:
        if c.category not in grouped:
            grouped[c.category] = []
        grouped[c.category].append(c)

    return {"computer_id": computer_id, "changes": grouped, "total": len(changes)}


@changes_router.get("/summary", response_model=dict)
async def get_changes_summary(
    hours: int = Query(24, ge=1, le=720),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get change log summary"""
    since = datetime.utcnow() - timedelta(hours=hours)

    query = select(
        ChangeLog.change_type,
        ChangeLog.category,
        func.count(ChangeLog.id),
    ).where(ChangeLog.timestamp >= since).group_by(ChangeLog.change_type, ChangeLog.category)

    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        query = query.join(ChangeLog.computer).where(Computer.site_id == current_user.site_id)

    result = await db.execute(query)
    rows = result.all()

    by_type = {}
    for change_type, category, count in rows:
        if change_type not in by_type:
            by_type[change_type] = {}
        by_type[change_type][category] = count

    return {"hours": hours, "by_type": by_type}


# ==================== Session Logs ====================

@sessions_router.get("", response_model=dict)
async def list_sessions(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    user_id: Optional[str] = None,
    is_active: Optional[bool] = None,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """List user sessions (admin only)"""
    query = select(SessionLog).options(selectinload(SessionLog.user))

    if user_id:
        query = query.where(SessionLog.user_id == user_id)
    if is_active is not None:
        query = query.where(SessionLog.is_active == is_active)

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(SessionLog.started_at.desc()).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    sessions = result.scalars().all()

    return {"items": sessions, "total": total, "page": page, "page_size": page_size}


@sessions_router.post("/{session_id}/terminate", response_model=dict)
async def terminate_session(
    session_id: str,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Terminate user session"""
    result = await db.execute(select(SessionLog).where(SessionLog.session_id == session_id))
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    session.is_active = False
    session.ended_at = datetime.utcnow()
    session.logout_reason = "forced"
    session.duration_seconds = int((session.ended_at - session.started_at).total_seconds())
    await db.commit()

    return {"message": "Session terminated"}


# ==================== API Keys ====================

@api_router.get("", response_model=dict)
async def list_api_keys(
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """List API keys"""
    result = await db.execute(
        select(APIKey).options(selectinload(APIKey.user))
        .order_by(APIKey.created_at.desc())
    )
    keys = result.scalars().all()
    return {"items": keys}


@api_router.post("", response_model=dict, status_code=201)
async def create_api_key(
    name: str,
    permissions: Optional[List[str]] = None,
    rate_limit: int = 1000,
    expires_days: Optional[int] = None,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Create new API key"""
    import secrets
    raw_key = f"itms_{secrets.token_urlsafe(32)}"
    key_hash = get_password_hash(raw_key)
    key_prefix = raw_key[:12]

    expires_at = None
    if expires_days:
        expires_at = datetime.utcnow() + timedelta(days=expires_days)

    api_key = APIKey(
        name=name,
        key_hash=key_hash,
        key_prefix=key_prefix,
        user_id=current_user.id,
        permissions=permissions or [],
        rate_limit=rate_limit,
        expires_at=expires_at,
    )
    db.add(api_key)
    await db.commit()
    await db.refresh(api_key)

    # Return raw key only once
    return {
        "api_key": api_key,
        "raw_key": raw_key,
        "message": "API key created. Save the raw_key now - it won't be shown again.",
    }


@api_router.delete("/{key_id}")
async def revoke_api_key(
    key_id: str,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Revoke API key"""
    result = await db.execute(select(APIKey).where(APIKey.id == key_id))
    api_key = result.scalar_one_or_none()
    if not api_key:
        raise HTTPException(status_code=404, detail="API key not found")

    api_key.is_active = False
    await db.commit()
    return {"message": "API key revoked"}


@api_router.get("/usage", response_model=dict)
async def get_api_usage(
    hours: int = Query(24, ge=1, le=720),
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Get API usage statistics"""
    from app.models.audit import APIUsageLog
    since = datetime.utcnow() - timedelta(hours=hours)

    query = select(
        APIUsageLog.endpoint,
        APIUsageLog.method,
        func.count(APIUsageLog.id).label("count"),
        func.avg(APIUsageLog.response_time_ms).label("avg_response_time"),
    ).where(APIUsageLog.timestamp >= since).group_by(
        APIUsageLog.endpoint, APIUsageLog.method
    ).order_by(func.count(APIUsageLog.id).desc()).limit(50)

    result = await db.execute(query)
    rows = result.all()

    return {
        "hours": hours,
        "endpoints": [
            {
                "endpoint": r[0],
                "method": r[1],
                "requests": r[2],
                "avg_response_ms": round(r[3], 1) if r[3] else 0,
            }
            for r in rows
        ],
    }


# Need imports
from app.core.security import get_password_hash
from fastapi import HTTPException