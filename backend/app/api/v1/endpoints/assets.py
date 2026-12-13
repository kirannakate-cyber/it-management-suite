"""
Asset Management endpoints
एसेट मॅनेजमेंट एंडपॉइंट्स
"""
from typing import Optional, List
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import get_current_active_user, require_role
from app.models.user import User, UserRole
from app.models.asset import (
    Asset, AssetLifecycle, MaintenanceRecord,
    AssetType, AssetStatus, LifecycleStage
)

router = APIRouter()
lifecycle_router = APIRouter()
maintenance_router = APIRouter()


# ==================== Assets ====================

@router.get("", response_model=dict)
async def list_assets(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    search: Optional[str] = None,
    asset_type: Optional[AssetType] = None,
    status: Optional[AssetStatus] = None,
    lifecycle_stage: Optional[LifecycleStage] = None,
    site_id: Optional[str] = None,
    assigned_user_id: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List assets with filtering"""
    query = select(Asset).options(
        selectinload(Asset.assigned_user),
        selectinload(Asset.assigned_computer),
        selectinload(Asset.site),
    )

    if search:
        query = query.where(
            or_(
                Asset.asset_tag.ilike(f"%{search}%"),
                Asset.serial_number.ilike(f"%{search}%"),
                Asset.name.ilike(f"%{search}%"),
                Asset.manufacturer.ilike(f"%{search}%"),
                Asset.model.ilike(f"%{search}%"),
            )
        )
    if asset_type:
        query = query.where(Asset.asset_type == asset_type)
    if status:
        query = query.where(Asset.status == status)
    if lifecycle_stage:
        query = query.where(Asset.lifecycle_stage == lifecycle_stage)
    if site_id:
        query = query.where(Asset.site_id == site_id)
    if assigned_user_id:
        query = query.where(Asset.assigned_to_user_id == assigned_user_id)

    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        query = query.where(Asset.site_id == current_user.site_id)

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(Asset.asset_tag).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    assets = result.scalars().all()

    return {"items": assets, "total": total, "page": page, "page_size": page_size}


@router.get("/{asset_id}", response_model=dict)
async def get_asset(
    asset_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get asset details"""
    result = await db.execute(
        select(Asset)
        .options(
            selectinload(Asset.assigned_user),
            selectinload(Asset.assigned_computer),
            selectinload(Asset.site),
            selectinload(Asset.lifecycles),
            selectinload(Asset.licenses),
            selectinload(Asset.maintenance_records),
        )
        .where(Asset.id == asset_id)
    )
    asset = result.scalar_one_or_none()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    return asset


@router.post("", response_model=dict, status_code=201)
async def create_asset(
    data: dict,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.TECHNICIAN])),
    db: AsyncSession = Depends(get_db),
):
    """Create a new asset"""
    # Generate asset tag if not provided
    if "asset_tag" not in data:
        prefix = data.get("asset_type", "AST")[:3].upper()
        count_result = await db.execute(select(func.count(Asset.id)).where(Asset.asset_tag.like(f"{prefix}%")))
        count = count_result.scalar() + 1
        data["asset_tag"] = f"{prefix}{count:06d}"

    asset = Asset(**data)
    db.add(asset)

    # Create initial lifecycle record
    lifecycle = AssetLifecycle(
        asset_id=asset.id,
        stage=LifecycleStage.PROCUREMENT,
        description="Asset created",
        performed_by=current_user.id,
    )
    db.add(lifecycle)

    await db.commit()
    await db.refresh(asset)
    return {"asset": asset, "message": "Asset created successfully"}


@router.put("/{asset_id}", response_model=dict)
async def update_asset(
    asset_id: str,
    data: dict,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.TECHNICIAN])),
    db: AsyncSession = Depends(get_db),
):
    """Update asset"""
    result = await db.execute(select(Asset).where(Asset.id == asset_id))
    asset = result.scalar_one_or_none()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")

    old_stage = asset.lifecycle_stage
    for key, value in data.items():
        if hasattr(asset, key):
            setattr(asset, key, value)

    # Create lifecycle record if stage changed
    if "lifecycle_stage" in data and data["lifecycle_stage"] != old_stage:
        lifecycle = AssetLifecycle(
            asset_id=asset_id,
            stage=data["lifecycle_stage"],
            description=f"Stage changed from {old_stage} to {data['lifecycle_stage']}",
            performed_by=current_user.id,
        )
        db.add(lifecycle)

        # Set timestamps
        if data["lifecycle_stage"] == LifecycleStage.DEPLOYMENT:
            asset.deployed_at = datetime.utcnow()
        elif data["lifecycle_stage"] == LifecycleStage.RETIREMENT:
            asset.retired_at = datetime.utcnow()
        elif data["lifecycle_stage"] == LifecycleStage.DISPOSAL:
            asset.disposed_at = datetime.utcnow()

    await db.commit()
    await db.refresh(asset)
    return {"asset": asset, "message": "Asset updated"}


@router.delete("/{asset_id}")
async def delete_asset(
    asset_id: str,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Delete asset"""
    result = await db.execute(select(Asset).where(Asset.id == asset_id))
    asset = result.scalar_one_or_none()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")

    await db.delete(asset)
    await db.commit()
    return {"message": "Asset deleted"}


@router.get("/stats/summary", response_model=dict)
async def get_asset_stats(
    site_id: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get asset statistics for dashboard"""
    query = select(
        Asset.asset_type,
        func.count(Asset.id),
    ).group_by(Asset.asset_type)

    if site_id:
        query = query.where(Asset.site_id == site_id)
    elif current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        query = query.where(Asset.site_id == current_user.site_id)

    result = await db.execute(query)
    type_rows = result.all()

    status_query = select(
        Asset.status,
        func.count(Asset.id),
    ).group_by(Asset.status)

    if site_id:
        status_query = status_query.where(Asset.site_id == site_id)
    elif current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        status_query = status_query.where(Asset.site_id == current_user.site_id)

    status_result = await db.execute(status_query)
    status_rows = status_result.all()

    stage_query = select(
        Asset.lifecycle_stage,
        func.count(Asset.id),
    ).group_by(Asset.lifecycle_stage)

    if site_id:
        stage_query = stage_query.where(Asset.site_id == site_id)
    elif current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        stage_query = stage_query.where(Asset.site_id == current_user.site_id)

    stage_result = await db.execute(stage_query)
    stage_rows = stage_result.all()

    # Warranty expiring soon
    from datetime import timedelta
    warranty_expiring = await db.scalar(
        select(func.count(Asset.id)).where(
            Asset.warranty_end.isnot(None),
            Asset.warranty_end <= datetime.utcnow() + timedelta(days=30),
            Asset.warranty_end >= datetime.utcnow(),
        )
    )

    return {
        "by_type": {r[0].value: r[1] for r in type_rows},
        "by_status": {r[0].value: r[1] for r in status_rows},
        "by_stage": {r[0].value: r[1] for r in stage_rows},
        "warranty_expiring_30_days": warranty_expiring,
        "total": sum(r[1] for r in type_rows),
    }


# ==================== Asset Lifecycle ====================

@lifecycle_router.get("/{asset_id}", response_model=dict)
async def get_asset_lifecycle(
    asset_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get asset lifecycle history"""
    result = await db.execute(
        select(AssetLifecycle)
        .options(selectinload(AssetLifecycle.performer))
        .where(AssetLifecycle.asset_id == asset_id)
        .order_by(AssetLifecycle.created_at)
    )
    lifecycles = result.scalars().all()
    return {"asset_id": asset_id, "lifecycles": lifecycles}


@lifecycle_router.post("/{asset_id}", response_model=dict)
async def add_lifecycle_record(
    asset_id: str,
    data: dict,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.TECHNICIAN])),
    db: AsyncSession = Depends(get_db),
):
    """Add lifecycle record"""
    result = await db.execute(select(Asset).where(Asset.id == asset_id))
    asset = result.scalar_one_or_none()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")

    lifecycle = AssetLifecycle(
        asset_id=asset_id,
        performed_by=current_user.id,
        **data,
    )
    db.add(lifecycle)

    # Update asset stage if provided
    if "stage" in data:
        asset.lifecycle_stage = data["stage"]

    await db.commit()
    await db.refresh(lifecycle)
    return {"lifecycle": lifecycle, "message": "Lifecycle record added"}


# ==================== Maintenance ====================

@maintenance_router.get("/{asset_id}", response_model=dict)
async def get_maintenance_records(
    asset_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get maintenance records for asset"""
    result = await db.execute(
        select(MaintenanceRecord)
        .options(selectinload(MaintenanceRecord.performer))
        .where(MaintenanceRecord.asset_id == asset_id)
        .order_by(MaintenanceRecord.started_at.desc())
    )
    records = result.scalars().all()
    return {"asset_id": asset_id, "records": records}


@maintenance_router.post("/{asset_id}", response_model=dict)
async def create_maintenance_record(
    asset_id: str,
    data: dict,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.TECHNICIAN])),
    db: AsyncSession = Depends(get_db),
):
    """Create maintenance record"""
    result = await db.execute(select(Asset).where(Asset.id == asset_id))
    asset = result.scalar_one_or_none()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")

    record = MaintenanceRecord(
        asset_id=asset_id,
        performed_by=current_user.id,
        **data,
    )
    db.add(record)
    await db.commit()
    await db.refresh(record)
    return {"record": record, "message": "Maintenance record created"}


@maintenance_router.get("/schedule/upcoming", response_model=dict)
async def get_upcoming_maintenance(
    days: int = Query(30, ge=1),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get upcoming maintenance"""
    from datetime import timedelta
    cutoff = datetime.utcnow() + timedelta(days=days)

    query = select(MaintenanceRecord).options(
        selectinload(MaintenanceRecord.asset)
    ).where(
        MaintenanceRecord.next_maintenance_at.isnot(None),
        MaintenanceRecord.next_maintenance_at <= cutoff,
        MaintenanceRecord.next_maintenance_at >= datetime.utcnow(),
    )

    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        query = query.join(MaintenanceRecord.asset).where(Asset.site_id == current_user.site_id)

    result = await db.execute(query.order_by(MaintenanceRecord.next_maintenance_at))
    records = result.scalars().all()

    return {"items": records, "count": len(records)}