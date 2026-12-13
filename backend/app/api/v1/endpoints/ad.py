"""
Active Directory endpoints
एक्टिव्ह डायरेक्टरी एंडपॉइंट्स
"""
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import get_current_active_user, require_role
from app.models.user import User, UserRole
from app.models.ad import (
    ADUser, ADComputer, ADGroup, ADOU, GPO,
    DomainController, DNSZone, DNSRecord
)

# Separate routers for each AD entity
users_router = APIRouter()
computers_router = APIRouter()
groups_router = APIRouter()
ous_router = APIRouter()
gpos_router = APIRouter()
dcs_router = APIRouter()
dns_router = APIRouter()


# ==================== AD Users ====================

@users_router.get("", response_model=dict)
async def list_ad_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    search: Optional[str] = None,
    is_enabled: Optional[bool] = None,
    ou_dn: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List AD users"""
    query = select(ADUser)

    if search:
        query = query.where(
            or_(
                ADUser.display_name.ilike(f"%{search}%"),
                ADUser.sam_account_name.ilike(f"%{search}%"),
                ADUser.email.ilike(f"%{search}%"),
            )
        )
    if is_enabled is not None:
        query = query.where(ADUser.is_enabled == is_enabled)
    if ou_dn:
        query = query.where(ADUser.ou_dn == ou_dn)

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(ADUser.display_name).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    users = result.scalars().all()

    return {"items": users, "total": total, "page": page, "page_size": page_size}


@users_router.get("/{user_id}", response_model=dict)
async def get_ad_user(
    user_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get AD user details"""
    result = await db.execute(select(ADUser).where(ADUser.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="AD user not found")
    return user


@users_router.post("", response_model=dict, status_code=201)
async def create_ad_user(
    data: dict,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Create AD user"""
    # TODO: Actually create in AD via PowerShell/LDAP
    user = ADUser(**data, last_sync=datetime.utcnow())
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return {"user": user, "message": "AD user created (sync pending)"}


@users_router.post("/bulk", response_model=dict)
async def bulk_create_ad_users(
    file: UploadFile = File(...),
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Bulk create AD users from Excel"""
    # TODO: Parse Excel, create users
    return {"message": "Bulk user creation started"}


@users_router.post("/{user_id}/reset-password", response_model=dict)
async def reset_ad_user_password(
    user_id: str,
    new_password: str,
    unlock: bool = True,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Reset AD user password"""
    result = await db.execute(select(ADUser).where(ADUser.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # TODO: Reset password in AD
    if unlock:
        user.is_locked = False
    user.password_last_set = datetime.utcnow()
    await db.commit()

    return {"message": "Password reset initiated"}


@users_router.post("/{user_id}/unlock", response_model=dict)
async def unlock_ad_user(
    user_id: str,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Unlock AD user account"""
    result = await db.execute(select(ADUser).where(ADUser.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.is_locked = False
    await db.commit()
    return {"message": "Account unlocked"}


@users_router.post("/{user_id}/disable", response_model=dict)
async def disable_ad_user(
    user_id: str,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Disable AD user"""
    result = await db.execute(select(ADUser).where(ADUser.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.is_enabled = False
    await db.commit()
    return {"message": "Account disabled"}


@users_router.post("/{user_id}/enable", response_model=dict)
async def enable_ad_user(
    user_id: str,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Enable AD user"""
    result = await db.execute(select(ADUser).where(ADUser.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.is_enabled = True
    await db.commit()
    return {"message": "Account enabled"}


@users_router.get("/reports/inactive", response_model=dict)
async def get_inactive_users(
    days: int = Query(30, ge=1),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get inactive users report"""
    from datetime import datetime, timedelta
    cutoff = datetime.utcnow() - timedelta(days=days)

    query = select(ADUser).where(
        or_(
            ADUser.last_logon < cutoff,
            ADUser.last_logon_timestamp < cutoff,
        )
    ).where(ADUser.is_enabled == True)

    result = await db.execute(query)
    users = result.scalars().all()

    return {"items": users, "count": len(users), "inactive_days": days}


@users_router.get("/reports/last-logon", response_model=dict)
async def get_last_logon_report(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get last logon report for all users"""
    result = await db.execute(
        select(ADUser.sam_account_name, ADUser.display_name, ADUser.last_logon, ADUser.last_logon_timestamp)
        .order_by(ADUser.last_logon_timestamp.desc().nullslast())
    )
    rows = result.all()

    return {
        "items": [
            {
                "sam_account_name": r[0],
                "display_name": r[1],
                "last_logon": r[2].isoformat() if r[2] else None,
                "last_logon_timestamp": r[3].isoformat() if r[3] else None,
            }
            for r in rows
        ]
    }


# ==================== AD Computers ====================

@computers_router.get("", response_model=dict)
async def list_ad_computers(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    search: Optional[str] = None,
    is_enabled: Optional[bool] = None,
    ou_dn: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List AD computers"""
    query = select(ADComputer)

    if search:
        query = query.where(
            or_(
                ADComputer.sam_account_name.ilike(f"%{search}%"),
                ADComputer.dns_host_name.ilike(f"%{search}%"),
            )
        )
    if is_enabled is not None:
        query = query.where(ADComputer.is_enabled == is_enabled)
    if ou_dn:
        query = query.where(ADComputer.ou_dn == ou_dn)

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(ADComputer.sam_account_name).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    computers = result.scalars().all()

    return {"items": computers, "total": total, "page": page, "page_size": page_size}


@computers_router.get("/stale", response_model=dict)
async def get_stale_computers(
    days: int = Query(30, ge=1),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get stale computer accounts"""
    from datetime import datetime, timedelta
    cutoff = datetime.utcnow() - timedelta(days=days)

    query = select(ADComputer).where(
        or_(
            ADComputer.last_logon < cutoff,
            ADComputer.last_logon_timestamp < cutoff,
        )
    ).where(ADComputer.is_enabled == True)

    result = await db.execute(query)
    computers = result.scalars().all()

    return {"items": computers, "count": len(computers)}


# ==================== AD Groups ====================

@groups_router.get("", response_model=dict)
async def list_ad_groups(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    search: Optional[str] = None,
    group_type: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List AD groups"""
    query = select(ADGroup)

    if search:
        query = query.where(
            or_(
                ADGroup.name.ilike(f"%{search}%"),
                ADGroup.sam_account_name.ilike(f"%{search}%"),
            )
        )
    if group_type:
        query = query.where(ADGroup.group_type == group_type)

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(ADGroup.name).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    groups = result.scalars().all()

    return {"items": groups, "total": total, "page": page, "page_size": page_size}


@groups_router.get("/{group_id}/members", response_model=dict)
async def get_group_members(
    group_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get group members"""
    result = await db.execute(select(ADGroup).where(ADGroup.id == group_id))
    group = result.scalar_one_or_none()
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")

    # TODO: Resolve member DNs to actual objects
    return {"group": group.name, "members": group.members or []}


@groups_router.post("/{group_id}/members", response_model=dict)
async def add_group_member(
    group_id: str,
    member_dn: str,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Add member to group"""
    result = await db.execute(select(ADGroup).where(ADGroup.id == group_id))
    group = result.scalar_one_or_none()
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")

    members = group.members or []
    if member_dn not in members:
        members.append(member_dn)
        group.members = members
        await db.commit()

    return {"message": "Member added"}


@groups_router.delete("/{group_id}/members/{member_dn}")
async def remove_group_member(
    group_id: str,
    member_dn: str,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Remove member from group"""
    result = await db.execute(select(ADGroup).where(ADGroup.id == group_id))
    group = result.scalar_one_or_none()
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")

    members = group.members or []
    if member_dn in members:
        members.remove(member_dn)
        group.members = members
        await db.commit()

    return {"message": "Member removed"}


# ==================== AD OUs ====================

@ous_router.get("", response_model=dict)
async def list_ous(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    parent_dn: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List AD OUs"""
    query = select(ADOU)
    if parent_dn:
        query = query.where(ADOU.parent_dn == parent_dn)
    else:
        query = query.where(ADOU.parent_dn.is_(None))

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(ADOU.name).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    ous = result.scalars().all()

    return {"items": ous, "total": total, "page": page, "page_size": page_size}


@ous_router.get("/tree", response_model=List[dict])
async def get_ou_tree(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get OU hierarchy tree"""
    result = await db.execute(select(ADOU).options(selectinload(ADOU.gpo_links)))
    all_ous = result.scalars().all()

    # Build tree
    ou_map = {ou.distinguished_name: ou for ou in all_ous}
    roots = []

    for ou in all_ous:
        ou.children_list = []

    for ou in all_ous:
        if ou.parent_dn and ou.parent_dn in ou_map:
            ou_map[ou.parent_dn].children_list.append(ou)
        else:
            roots.append(ou)

    def build_tree(ou):
        return {
            "id": ou.id,
            "name": ou.name,
            "distinguished_name": ou.distinguished_name,
            "description": ou.description,
            "gpo_links": ou.gpo_links or [],
            "blocked_inheritance": ou.blocked_inheritance,
            "children": [build_tree(c) for c in ou.children_list],
        }

    return [build_tree(r) for r in roots]


# ==================== GPOs ====================

@gpos_router.get("", response_model=dict)
async def list_gpos(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    search: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List GPOs"""
    query = select(GPO)
    if search:
        query = query.where(GPO.name.ilike(f"%{search}%"))

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(GPO.name).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    gpos = result.scalars().all()

    return {"items": gpos, "total": total, "page": page, "page_size": page_size}


@gpos_router.get("/{gpo_id}/report", response_model=dict)
async def get_gpo_report(
    gpo_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get GPO result report"""
    result = await db.execute(select(GPO).where(GPO.id == gpo_id))
    gpo = result.scalar_one_or_none()
    if not gpo:
        raise HTTPException(status_code=404, detail="GPO not found")

    # TODO: Generate RSoP report
    return {"gpo": gpo.name, "settings": [], "message": "GPO report generation not implemented"}


# ==================== Domain Controllers ====================

@dcs_router.get("", response_model=dict)
async def list_domain_controllers(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List domain controllers"""
    result = await db.execute(select(DomainController))
    dcs = result.scalars().all()
    return {"items": dcs}


@dcs_router.get("/health", response_model=dict)
async def get_dc_health(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get domain controller health summary"""
    result = await db.execute(select(DomainController))
    dcs = result.scalars().all()

    return {
        "total": len(dcs),
        "healthy": len([d for d in dcs if d.replication_status == "success"]),
        "issues": len([d for d in dcs if d.replication_status != "success"]),
        "dcs": [
            {
                "name": d.name,
                "ip": d.ip_address,
                "site": d.site_name,
                "roles": {
                    "pdc": d.is_pdc,
                    "rid": d.is_rid,
                    "infrastructure": d.is_infrastructure,
                    "schema": d.is_schema,
                    "domain_naming": d.is_domain_naming,
                    "gc": d.is_gc,
                },
                "cpu": d.cpu_usage,
                "memory": d.memory_usage,
                "disk_free_gb": d.disk_free_gb,
                "replication": d.replication_status,
                "last_check": d.last_check.isoformat() if d.last_check else None,
            }
            for d in dcs
        ],
    }


# ==================== DNS ====================

@dns_router.get("/zones", response_model=dict)
async def list_dns_zones(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List DNS zones"""
    result = await db.execute(select(DNSZone))
    zones = result.scalars().all()
    return {"items": zones}


@dns_router.get("/zones/{zone_id}/records", response_model=dict)
async def list_dns_records(
    zone_id: str,
    record_type: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List DNS records in a zone"""
    query = select(DNSRecord).where(DNSRecord.zone_id == zone_id)
    if record_type:
        query = query.where(DNSRecord.record_type == record_type)

    result = await db.execute(query)
    records = result.scalars().all()
    return {"items": records}


# Need to import datetime and selectinload
from datetime import datetime