"""
Patch Management endpoints
पॅच मॅनेजमेंट एंडपॉइंट्स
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
from app.models.patch import (
    WindowsUpdate, PatchStatus, PatchDeployment, WSUSConfig,
    WindowsBuild, Windows11Upgrade,
    UpdateClassification, UpdateStatus, ApprovalStatus, DeploymentPhase
)

# Separate routers
updates_router = APIRouter()
deployments_router = APIRouter()
wsus_router = APIRouter()
builds_router = APIRouter()
upgrades_router = APIRouter()


# ==================== Windows Updates ====================

@updates_router.get("", response_model=dict)
async def list_windows_updates(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    classification: Optional[UpdateClassification] = None,
    search: Optional[str] = None,
    severity: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List Windows updates"""
    query = select(WindowsUpdate)

    if classification:
        query = query.where(WindowsUpdate.classification == classification)
    if search:
        query = query.where(
            or_(
                WindowsUpdate.title.ilike(f"%{search}%"),
                WindowsUpdate.update_id.ilike(f"%{search}%"),
            )
        )
    if severity:
        query = query.where(WindowsUpdate.severity == severity)

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(WindowsUpdate.release_date.desc().nullslast()).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    updates = result.scalars().all()

    return {"items": updates, "total": total, "page": page, "page_size": page_size}


@updates_router.get("/{update_id}", response_model=dict)
async def get_windows_update(
    update_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get Windows update details"""
    result = await db.execute(select(WindowsUpdate).where(WindowsUpdate.id == update_id))
    update = result.scalar_one_or_none()
    if not update:
        raise HTTPException(status_code=404, detail="Update not found")
    return update


@updates_router.post("/sync", response_model=dict)
async def sync_windows_updates(
    source: str = "microsoft",  # microsoft, wsus
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Sync Windows updates from Microsoft/WSUS"""
    # TODO: Implement actual sync
    return {"message": f"Update sync from {source} started"}


# ==================== Patch Status ====================

@updates_router.get("/status/{computer_id}", response_model=dict)
async def get_patch_status(
    computer_id: str,
    status: Optional[UpdateStatus] = None,
    approval: Optional[ApprovalStatus] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get patch status for a computer"""
    query = select(PatchStatus).options(selectinload(PatchStatus.update)).where(PatchStatus.computer_id == computer_id)

    if status:
        query = query.where(PatchStatus.status == status)
    if approval:
        query = query.where(PatchStatus.approval_status == approval)

    result = await db.execute(query)
    statuses = result.scalars().all()

    return {"computer_id": computer_id, "patches": statuses}


@updates_router.get("/compliance/dashboard", response_model=dict)
async def get_patch_compliance_dashboard(
    site_id: Optional[str] = None,
    group_id: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get patch compliance dashboard"""
    # Base computer query
    comp_query = select(Computer.id)
    if site_id:
        comp_query = comp_query.where(Computer.site_id == site_id)
    elif current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        comp_query = comp_query.where(Computer.site_id == current_user.site_id)
    if group_id:
        comp_query = comp_query.where(Computer.group_id == group_id)

    comp_result = await db.execute(comp_query)
    computer_ids = [r[0] for r in comp_result.all()]

    if not computer_ids:
        return {"computers": 0, "compliance": {}}

    # Get patch statuses
    query = select(
        PatchStatus.status,
        func.count(PatchStatus.id),
    ).where(PatchStatus.computer_id.in_(computer_ids)).group_by(PatchStatus.status)

    result = await db.execute(query)
    rows = result.all()

    status_counts = {s.value: 0 for s in UpdateStatus}
    for status, count in rows:
        status_counts[status.value] = count

    # Missing critical patches
    missing_critical = await db.scalar(
        select(func.count(PatchStatus.id.distinct()))
        .join(WindowsUpdate)
        .where(
            PatchStatus.computer_id.in_(computer_ids),
            PatchStatus.status == UpdateStatus.NOT_INSTALLED,
            WindowsUpdate.classification.in_([UpdateClassification.CRITICAL, UpdateClassification.SECURITY]),
        )
    )

    total_patches = sum(status_counts.values())
    installed = status_counts.get("installed", 0)
    compliance = round((installed / total_patches * 100) if total_patches > 0 else 100, 1)

    return {
        "computers": len(computer_ids),
        "total_patches": total_patches,
        "status_counts": status_counts,
        "compliance_percentage": compliance,
        "missing_critical": missing_critical,
    }


# ==================== Patch Deployments ====================

@deployments_router.get("", response_model=dict)
async def list_patch_deployments(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    status: Optional[DeploymentPhase] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List patch deployments"""
    query = select(PatchDeployment).options(selectinload(PatchDeployment.creator))

    if status:
        query = query.where(PatchDeployment.status == status)

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(PatchDeployment.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    deployments = result.scalars().all()

    return {"items": deployments, "total": total, "page": page, "page_size": page_size}


@deployments_router.get("/{deployment_id}", response_model=dict)
async def get_patch_deployment(
    deployment_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get patch deployment details"""
    result = await db.execute(
        select(PatchDeployment)
        .options(
            selectinload(PatchDeployment.patch_statuses).selectinload(PatchStatus.update),
            selectinload(PatchDeployment.creator),
        )
        .where(PatchDeployment.id == deployment_id)
    )
    deployment = result.scalar_one_or_none()
    if not deployment:
        raise HTTPException(status_code=404, detail="Deployment not found")
    return deployment


@deployments_router.post("", response_model=dict, status_code=201)
async def create_patch_deployment(
    data: dict,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.TECHNICIAN])),
    db: AsyncSession = Depends(get_db),
):
    """Create a new patch deployment"""
    target_type = data.pop("target_type", "computers")
    target_ids = data.pop("target_ids", [])
    update_filters = data.pop("update_filters", {})

    deployment = PatchDeployment(
        **data,
        created_by=current_user.id,
        target_type=target_type,
        target_ids=target_ids,
        update_filters=update_filters,
    )
    db.add(deployment)
    await db.flush()

    # Find applicable updates based on filters
    update_query = select(WindowsUpdate.id)
    if update_filters.get("classifications"):
        update_query = update_query.where(WindowsUpdate.classification.in_(update_filters["classifications"]))
    if update_filters.get("severities"):
        update_query = update_query.where(WindowsUpdate.severity.in_(update_filters["severities"]))
    if update_filters.get("days_back"):
        cutoff = datetime.utcnow() - timedelta(days=update_filters["days_back"])
        update_query = update_query.where(WindowsUpdate.release_date >= cutoff)

    update_result = await db.execute(update_query)
    update_ids = [r[0] for r in update_result.all()]

    # Find target computers
    computers = []
    if target_type == "computers":
        comp_result = await db.execute(select(Computer).where(Computer.id.in_(target_ids)))
        computers = comp_result.scalars().all()
    elif target_type == "group":
        for group_id in target_ids:
            comp_result = await db.execute(select(Computer).where(Computer.group_id == group_id))
            computers.extend(comp_result.scalars().all())
    # TODO: all, dynamic_group

    # Create patch status entries
    for computer in computers:
        for update_id in update_ids:
            ps = PatchStatus(
                computer_id=computer.id,
                update_id=update_id,
                deployment_id=deployment.id,
                approval_status=ApprovalStatus.APPROVED if deployment.approve_automatically else ApprovalStatus.UNAPPROVED,
            )
            db.add(ps)

    await db.commit()
    await db.refresh(deployment)
    return {"deployment": deployment, "message": "Patch deployment created"}


@deployments_router.post("/{deployment_id}/start", response_model=dict)
async def start_patch_deployment(
    deployment_id: str,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.TECHNICIAN])),
    db: AsyncSession = Depends(get_db),
):
    """Start patch deployment"""
    result = await db.execute(select(PatchDeployment).where(PatchDeployment.id == deployment_id))
    deployment = result.scalar_one_or_none()
    if not deployment:
        raise HTTPException(status_code=404, detail="Deployment not found")

    deployment.status = DeploymentPhase.DOWNLOADING
    deployment.started_at = datetime.utcnow()
    await db.commit()

    # TODO: Trigger actual deployment via Celery
    return {"message": "Patch deployment started"}


@deployments_router.post("/{deployment_id}/approve-updates", response_model=dict)
async def approve_updates_for_deployment(
    deployment_id: str,
    update_ids: List[str],
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Approve specific updates for deployment"""
    result = await db.execute(
        select(PatchStatus).where(
            PatchStatus.deployment_id == deployment_id,
            PatchStatus.update_id.in_(update_ids)
        )
    )
    statuses = result.scalars().all()

    for ps in statuses:
        ps.approval_status = ApprovalStatus.APPROVED

    await db.commit()
    return {"message": f"Approved {len(statuses)} updates"}


# ==================== WSUS ====================

@wsus_router.get("", response_model=dict)
async def list_wsus_configs(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List WSUS configurations"""
    result = await db.execute(select(WSUSConfig))
    configs = result.scalars().all()
    return {"items": configs}


@wsus_router.post("", response_model=dict, status_code=201)
async def create_wsus_config(
    data: dict,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Create WSUS configuration"""
    config = WSUSConfig(**data)
    db.add(config)
    await db.commit()
    await db.refresh(config)
    return {"config": config, "message": "WSUS config created"}


@wsus_router.post("/{config_id}/sync", response_model=dict)
async def sync_wsus(
    config_id: str,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Sync with WSUS server"""
    # TODO: Implement WSUS sync
    return {"message": "WSUS sync started"}


# ==================== Windows Builds ====================

@builds_router.get("", response_model=dict)
async def list_windows_builds(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List Windows build versions across computers"""
    result = await db.execute(
        select(WindowsBuild).options(selectinload(WindowsBuild.computer))
    )
    builds = result.scalars().all()

    # Group by build
    build_stats = {}
    for b in builds:
        key = f"{b.version} ({b.build_number})"
        if key not in build_stats:
            build_stats[key] = {"count": 0, "latest": True, "details": b}
        build_stats[key]["count"] += 1

    return {"items": builds, "summary": build_stats}


@builds_router.get("/compliance", response_model=dict)
async def get_build_compliance(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get Windows build compliance"""
    result = await db.execute(
        select(
            WindowsBuild.version,
            WindowsBuild.build_number,
            func.count(WindowsBuild.id),
        ).group_by(WindowsBuild.version, WindowsBuild.build_number)
    )
    rows = result.all()

    return {
        "builds": [
            {"version": r[0], "build": r[1], "count": r[2]}
            for r in rows
        ]
    }


# ==================== Windows 11 Upgrades ====================

@upgrades_router.get("", response_model=dict)
async def list_win11_upgrades(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    status: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List Windows 11 upgrades"""
    query = select(Windows11Upgrade).options(selectinload(Windows11Upgrade.computer))

    if status:
        query = query.where(Windows11Upgrade.status == status)

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(Windows11Upgrade.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    upgrades = result.scalars().all()

    return {"items": upgrades, "total": total, "page": page, "page_size": page_size}


@upgrades_router.post("/{computer_id}/check-compatibility", response_model=dict)
async def check_win11_compatibility(
    computer_id: str,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.TECHNICIAN])),
    db: AsyncSession = Depends(get_db),
):
    """Check Windows 11 compatibility"""
    result = await db.execute(select(Computer).where(Computer.id == computer_id))
    computer = result.scalar_one_or_none()
    if not computer:
        raise HTTPException(status_code=404, detail="Computer not found")

    # TODO: Run actual compatibility check via agent
    # Check: TPM 2.0, Secure Boot, RAM >= 4GB, CPU gen, Disk >= 64GB

    upgrade = Windows11Upgrade(
        computer_id=computer_id,
        status="checking",
        initiated_by=current_user.id,
    )
    db.add(upgrade)
    await db.commit()

    return {"message": "Compatibility check started", "upgrade_id": upgrade.id}


@upgrades_router.post("/{computer_id}/start-upgrade", response_model=dict)
async def start_win11_upgrade(
    computer_id: str,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Start Windows 11 upgrade"""
    # TODO: Implement actual upgrade
    return {"message": "Windows 11 upgrade initiated"}