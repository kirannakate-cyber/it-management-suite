"""
Software License Management endpoints
सॉफ्टवेअर लायसन्स मॅनेजमेंट एंडपॉइंट्स
"""
from typing import Optional, List
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import get_current_active_user, require_role
from app.models.user import User, UserRole
from app.models.asset import SoftwareLicense, Asset

router = APIRouter()


@router.get("", response_model=dict)
async def list_licenses(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    search: Optional[str] = None,
    vendor: Optional[str] = None,
    license_type: Optional[str] = None,
    is_compliant: Optional[bool] = None,
    expiring_days: Optional[int] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List software licenses"""
    query = select(SoftwareLicense).options(
        selectinload(SoftwareLicense.assigned_user),
        selectinload(SoftwareLicense.assigned_computer),
        selectinload(SoftwareLicense.asset),
    )

    if search:
        query = query.where(
            or_(
                SoftwareLicense.name.ilike(f"%{search}%"),
                SoftwareLicense.vendor.ilike(f"%{search}%"),
                SoftwareLicense.license_key.ilike(f"%{search}%"),
            )
        )
    if vendor:
        query = query.where(SoftwareLicense.vendor == vendor)
    if license_type:
        query = query.where(SoftwareLicense.license_type == license_type)
    if is_compliant is not None:
        query = query.where(SoftwareLicense.is_compliant == is_compliant)
    if expiring_days:
        cutoff = datetime.utcnow() + timedelta(days=expiring_days)
        query = query.where(
            SoftwareLicense.expiry_date.isnot(None),
            SoftwareLicense.expiry_date <= cutoff,
            SoftwareLicense.expiry_date >= datetime.utcnow(),
        )

    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        query = query.join(SoftwareLicense.asset).where(Asset.site_id == current_user.site_id)

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(SoftwareLicense.name).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    licenses = result.scalars().all()

    return {"items": licenses, "total": total, "page": page, "page_size": page_size}


@router.get("/{license_id}", response_model=dict)
async def get_license(
    license_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get license details"""
    result = await db.execute(
        select(SoftwareLicense)
        .options(
            selectinload(SoftwareLicense.assigned_user),
            selectinload(SoftwareLicense.assigned_computer),
            selectinload(SoftwareLicense.asset),
        )
        .where(SoftwareLicense.id == license_id)
    )
    license = result.scalar_one_or_none()
    if not license:
        raise HTTPException(status_code=404, detail="License not found")
    return license


@router.post("", response_model=dict, status_code=201)
async def create_license(
    data: dict,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.TECHNICIAN])),
    db: AsyncSession = Depends(get_db),
):
    """Create a new software license"""
    license = SoftwareLicense(**data)
    db.add(license)
    await db.commit()
    await db.refresh(license)
    return {"license": license, "message": "License created successfully"}


@router.put("/{license_id}", response_model=dict)
async def update_license(
    license_id: str,
    data: dict,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.TECHNICIAN])),
    db: AsyncSession = Depends(get_db),
):
    """Update license"""
    result = await db.execute(select(SoftwareLicense).where(SoftwareLicense.id == license_id))
    license = result.scalar_one_or_none()
    if not license:
        raise HTTPException(status_code=404, detail="License not found")

    for key, value in data.items():
        if hasattr(license, key):
            setattr(license, key, value)

    await db.commit()
    await db.refresh(license)
    return {"license": license, "message": "License updated"}


@router.delete("/{license_id}")
async def delete_license(
    license_id: str,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Delete license"""
    result = await db.execute(select(SoftwareLicense).where(SoftwareLicense.id == license_id))
    license = result.scalar_one_or_none()
    if not license:
        raise HTTPException(status_code=404, detail="License not found")

    await db.delete(license)
    await db.commit()
    return {"message": "License deleted"}


@router.get("/dashboard/summary", response_model=dict)
async def get_license_dashboard(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get license dashboard summary"""
    query = select(
        SoftwareLicense.license_type,
        func.count(SoftwareLicense.id),
        func.sum(SoftwareLicense.total_seats),
        func.sum(SoftwareLicense.used_seats),
    ).group_by(SoftwareLicense.license_type)

    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        query = query.join(SoftwareLicense.asset).where(Asset.site_id == current_user.site_id)

    result = await db.execute(query)
    rows = result.all()

    by_type = {}
    total_seats = 0
    used_seats = 0
    for lic_type, count, total, used in rows:
        by_type[lic_type] = {
            "count": count,
            "total_seats": total or 0,
            "used_seats": used or 0,
            "available_seats": (total or 0) - (used or 0),
        }
        total_seats += total or 0
        used_seats += used or 0

    # Expiring soon
    expiring_30 = await db.scalar(
        select(func.count(SoftwareLicense.id)).where(
            SoftwareLicense.expiry_date.isnot(None),
            SoftwareLicense.expiry_date <= datetime.utcnow() + timedelta(days=30),
            SoftwareLicense.expiry_date >= datetime.utcnow(),
        )
    )

    # Expired
    expired = await db.scalar(
        select(func.count(SoftwareLicense.id)).where(
            SoftwareLicense.expiry_date.isnot(None),
            SoftwareLicense.expiry_date < datetime.utcnow(),
        )
    )

    # Non-compliant
    non_compliant = await db.scalar(
        select(func.count(SoftwareLicense.id)).where(SoftwareLicense.is_compliant == False)
    )

    return {
        "by_type": by_type,
        "total_licenses": sum(v["count"] for v in by_type.values()),
        "total_seats": total_seats,
        "used_seats": used_seats,
        "utilization": round((used_seats / total_seats * 100) if total_seats > 0 else 0, 1),
        "expiring_30_days": expiring_30,
        "expired": expired,
        "non_compliant": non_compliant,
    }


@router.get("/compliance/report", response_model=dict)
async def get_license_compliance_report(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get license compliance report"""
    query = select(SoftwareLicense).options(
        selectinload(SoftwareLicense.assigned_user),
        selectinload(SoftwareLicense.assigned_computer),
    )

    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        query = query.join(SoftwareLicense.asset).where(Asset.site_id == current_user.site_id)

    result = await db.execute(query)
    licenses = result.scalars().all()

    report = []
    for lic in licenses:
        utilization = (lic.used_seats / lic.total_seats * 100) if lic.total_seats > 0 else 0
        report.append({
            "id": lic.id,
            "name": lic.name,
            "vendor": lic.vendor,
            "license_type": lic.license_type,
            "total_seats": lic.total_seats,
            "used_seats": lic.used_seats,
            "available_seats": lic.available_seats,
            "utilization_percent": round(utilization, 1),
            "expiry_date": lic.expiry_date.isoformat() if lic.expiry_date else None,
            "is_compliant": lic.is_compliant,
            "assigned_to": lic.assigned_user.username if lic.assigned_user else None,
            "assigned_computer": lic.assigned_computer.hostname if lic.assigned_computer else None,
        })

    return {"items": report, "total": len(report)}