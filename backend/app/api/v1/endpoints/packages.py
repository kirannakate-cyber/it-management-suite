"""
Software Package endpoints
सॉफ्टवेअर पॅकेज एंडपॉइंट्स
"""
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import get_current_active_user, require_role
from app.models.user import User, UserRole
from app.models.deployment import SoftwarePackage, PackageType

router = APIRouter()


@router.get("", response_model=dict)
async def list_packages(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    search: Optional[str] = None,
    package_type: Optional[PackageType] = None,
    category: Optional[str] = None,
    is_active: Optional[bool] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List software packages"""
    query = select(SoftwarePackage).options(selectinload(SoftwarePackage.creator))

    if search:
        query = query.where(SoftwarePackage.name.ilike(f"%{search}%"))
    if package_type:
        query = query.where(SoftwarePackage.package_type == package_type)
    if category:
        query = query.where(SoftwarePackage.category == category)
    if is_active is not None:
        query = query.where(SoftwarePackage.is_active == is_active)

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(SoftwarePackage.name).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    packages = result.scalars().all()

    return {
        "items": packages,
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/{package_id}", response_model=dict)
async def get_package(
    package_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get package details"""
    result = await db.execute(
        select(SoftwarePackage).options(selectinload(SoftwarePackage.creator)).where(SoftwarePackage.id == package_id)
    )
    package = result.scalar_one_or_none()

    if not package:
        raise HTTPException(status_code=404, detail="Package not found")

    return package


@router.post("", response_model=dict, status_code=201)
async def create_package(
    name: str = Form(...),
    version: str = Form(...),
    package_type: PackageType = Form(...),
    description: Optional[str] = Form(None),
    install_command: Optional[str] = Form(None),
    uninstall_command: Optional[str] = Form(None),
    silent_args: Optional[str] = Form(None),
    requires_reboot: bool = Form(False),
    architecture: Optional[str] = Form(None),
    category: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.TECHNICIAN])),
    db: AsyncSession = Depends(get_db),
):
    """Create a new software package"""
    package = SoftwarePackage(
        name=name,
        version=version,
        package_type=package_type,
        description=description,
        install_command=install_command,
        uninstall_command=uninstall_command,
        silent_args=silent_args,
        requires_reboot=requires_reboot,
        architecture=architecture,
        category=category,
        created_by=current_user.id,
    )

    # Handle file upload
    if file:
        # TODO: Save file to storage, calculate hash, size
        package.file_path = f"/uploads/packages/{package.id}/{file.filename}"
        package.file_size_mb = 0  # Will be updated after upload
        package.file_hash = "sha256_hash_placeholder"

    db.add(package)
    await db.commit()
    await db.refresh(package)
    return {"package": package, "message": "Package created successfully"}


@router.put("/{package_id}", response_model=dict)
async def update_package(
    package_id: str,
    data: dict,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.TECHNICIAN])),
    db: AsyncSession = Depends(get_db),
):
    """Update package"""
    result = await db.execute(select(SoftwarePackage).where(SoftwarePackage.id == package_id))
    package = result.scalar_one_or_none()

    if not package:
        raise HTTPException(status_code=404, detail="Package not found")

    for key, value in data.items():
        if hasattr(package, key):
            setattr(package, key, value)

    await db.commit()
    await db.refresh(package)
    return {"package": package, "message": "Package updated successfully"}


@router.delete("/{package_id}")
async def delete_package(
    package_id: str,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Delete package"""
    result = await db.execute(select(SoftwarePackage).where(SoftwarePackage.id == package_id))
    package = result.scalar_one_or_none()

    if not package:
        raise HTTPException(status_code=404, detail="Package not found")

    # Check if used in deployments
    from app.models.deployment import Deployment
    dep_result = await db.execute(select(Deployment).where(Deployment.package_id == package_id))
    if dep_result.scalars().first():
        raise HTTPException(status_code=400, detail="Package is used in deployments")

    await db.delete(package)
    await db.commit()
    return {"message": "Package deleted successfully"}


@router.post("/{package_id}/upload", response_model=dict)
async def upload_package_file(
    package_id: str,
    file: UploadFile = File(...),
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.TECHNICIAN])),
    db: AsyncSession = Depends(get_db),
):
    """Upload package file"""
    result = await db.execute(select(SoftwarePackage).where(SoftwarePackage.id == package_id))
    package = result.scalar_one_or_none()

    if not package:
        raise HTTPException(status_code=404, detail="Package not found")

    # TODO: Save file, calculate SHA256, update package
    return {"message": "File uploaded", "filename": file.filename}


@router.get("/categories/list", response_model=List[str])
async def list_categories(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get list of unique categories"""
    result = await db.execute(select(SoftwarePackage.category).distinct().where(SoftwarePackage.category.isnot(None)))
    return [row[0] for row in result.all()]


@router.post("/builder", response_model=dict)
async def build_custom_package(
    data: dict,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.TECHNICIAN])),
    db: AsyncSession = Depends(get_db),
):
    """Custom package builder - create package from scripts/files"""
    # TODO: Implement package builder logic
    return {"message": "Custom package builder triggered", "data": data}