"""
Computer and Inventory endpoints
कंप्यूटर आणि इन्व्हेंटरी एंडपॉइंट्स
"""
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_, and_
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import get_current_active_user, require_role
from app.models.user import User, UserRole
from app.models.computer import Computer, ComputerGroup, HardwareInfo, SoftwareInfo, ComputerStatus, OperatingSystem

router = APIRouter()
hardware_router = APIRouter()
software_router = APIRouter()


# ==================== Computer Endpoints ====================

@router.get("", response_model=dict)
async def list_computers(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    search: Optional[str] = None,
    status: Optional[ComputerStatus] = None,
    os: Optional[OperatingSystem] = None,
    group_id: Optional[str] = None,
    site_id: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List computers with filtering and pagination"""
    query = select(Computer).options(selectinload(Computer.hardware), selectinload(Computer.group), selectinload(Computer.site))

    # Apply filters
    if search:
        query = query.where(
            or_(
                Computer.hostname.ilike(f"%{search}%"),
                Computer.fqdn.ilike(f"%{search}%"),
                Computer.ip_address.ilike(f"%{search}%"),
                Computer.mac_address.ilike(f"%{search}%"),
            )
        )
    if status:
        query = query.where(Computer.status == status)
    if os:
        query = query.where(Computer.os == os)
    if group_id:
        query = query.where(Computer.group_id == group_id)
    if site_id:
        query = query.where(Computer.site_id == site_id)

    # Site restriction for non-admins
    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        query = query.where(Computer.site_id == current_user.site_id)

    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    # Pagination
    query = query.order_by(Computer.hostname).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    computers = result.scalars().all()

    return {
        "items": computers,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size,
    }


@router.get("/{computer_id}", response_model=dict)
async def get_computer(
    computer_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get computer details with hardware and software"""
    query = select(Computer).options(
        selectinload(Computer.hardware),
        selectinload(Computer.software),
        selectinload(Computer.group),
        selectinload(Computer.site),
    ).where(Computer.id == computer_id)

    result = await db.execute(query)
    computer = result.scalar_one_or_none()

    if not computer:
        raise HTTPException(status_code=404, detail="Computer not found")

    # Site restriction
    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id != computer.site_id:
        raise HTTPException(status_code=403, detail="Access denied")

    return {
        "computer": computer,
        "hardware": computer.hardware,
        "software_count": len(computer.software) if computer.software else 0,
    }


@router.post("", response_model=dict, status_code=status.HTTP_201_CREATED)
async def create_computer(
    data: dict,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.TECHNICIAN])),
    db: AsyncSession = Depends(get_db),
):
    """Manually add a computer"""
    computer = Computer(**data)
    db.add(computer)
    await db.commit()
    await db.refresh(computer)
    return {"computer": computer, "message": "Computer created successfully"}


@router.put("/{computer_id}", response_model=dict)
async def update_computer(
    computer_id: str,
    data: dict,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.TECHNICIAN])),
    db: AsyncSession = Depends(get_db),
):
    """Update computer details"""
    result = await db.execute(select(Computer).where(Computer.id == computer_id))
    computer = result.scalar_one_or_none()

    if not computer:
        raise HTTPException(status_code=404, detail="Computer not found")

    for key, value in data.items():
        if hasattr(computer, key):
            setattr(computer, key, value)

    await db.commit()
    await db.refresh(computer)
    return {"computer": computer, "message": "Computer updated successfully"}


@router.delete("/{computer_id}")
async def delete_computer(
    computer_id: str,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Delete a computer"""
    result = await db.execute(select(Computer).where(Computer.id == computer_id))
    computer = result.scalar_one_or_none()

    if not computer:
        raise HTTPException(status_code=404, detail="Computer not found")

    await db.delete(computer)
    await db.commit()
    return {"message": "Computer deleted successfully"}


@router.post("/{computer_id}/wol")
async def wake_on_lan(
    computer_id: str,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.TECHNICIAN])),
    db: AsyncSession = Depends(get_db),
):
    """Send Wake-on-LAN packet"""
    result = await db.execute(select(Computer).where(Computer.id == computer_id))
    computer = result.scalar_one_or_none()

    if not computer:
        raise HTTPException(status_code=404, detail="Computer not found")

    if not computer.mac_address:
        raise HTTPException(status_code=400, detail="MAC address not available")

    # TODO: Implement actual WOL packet sending
    return {"message": f"Wake-on-LAN sent to {computer.hostname} ({computer.mac_address})"}


@router.get("/stats/summary", response_model=dict)
async def get_computers_summary(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get computer statistics for dashboard"""
    query = select(
        func.count(Computer.id).label("total"),
        func.sum(func.cast(Computer.status == ComputerStatus.ONLINE, Integer)).label("online"),
        func.sum(func.cast(Computer.status == ComputerStatus.OFFLINE, Integer)).label("offline"),
        func.sum(func.cast(Computer.status == ComputerStatus.UNKNOWN, Integer)).label("unknown"),
        func.sum(func.cast(Computer.status == ComputerStatus.MAINTENANCE, Integer)).label("maintenance"),
    )

    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        query = query.where(Computer.site_id == current_user.site_id)

    result = await db.execute(query)
    row = result.first()

    # OS distribution
    os_query = select(Computer.os, func.count(Computer.id)).group_by(Computer.os)
    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        os_query = os_query.where(Computer.site_id == current_user.site_id)
    os_result = await db.execute(os_query)
    os_distribution = {str(row[0]): row[1] for row in os_result.all()}

    return {
        "total": row.total or 0,
        "online": row.online or 0,
        "offline": row.offline or 0,
        "unknown": row.unknown or 0,
        "maintenance": row.maintenance or 0,
        "os_distribution": os_distribution,
    }


# ==================== Hardware Endpoints ====================

@hardware_router.get("/{computer_id}", response_model=dict)
async def get_hardware(
    computer_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get detailed hardware information"""
    result = await db.execute(
        select(HardwareInfo).where(HardwareInfo.computer_id == computer_id)
    )
    hardware = result.scalar_one_or_none()

    if not hardware:
        raise HTTPException(status_code=404, detail="Hardware info not found")

    return hardware


@hardware_router.put("/{computer_id}", response_model=dict)
async def update_hardware(
    computer_id: str,
    data: dict,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.TECHNICIAN])),
    db: AsyncSession = Depends(get_db),
):
    """Update hardware info (from agent scan)"""
    result = await db.execute(
        select(HardwareInfo).where(HardwareInfo.computer_id == computer_id)
    )
    hardware = result.scalar_one_or_none()

    if not hardware:
        hardware = HardwareInfo(computer_id=computer_id, **data)
        db.add(hardware)
    else:
        for key, value in data.items():
            if hasattr(hardware, key):
                setattr(hardware, key, value)

    await db.commit()
    await db.refresh(hardware)
    return hardware


# ==================== Software Endpoints ====================

@software_router.get("/{computer_id}", response_model=dict)
async def get_software(
    computer_id: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(100, ge=1, le=500),
    search: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get installed software for a computer"""
    query = select(SoftwareInfo).where(SoftwareInfo.computer_id == computer_id)

    if search:
        query = query.where(
            or_(
                SoftwareInfo.name.ilike(f"%{search}%"),
                SoftwareInfo.publisher.ilike(f"%{search}%"),
            )
        )

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(SoftwareInfo.name).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    software = result.scalars().all()

    return {
        "items": software,
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@software_router.post("/{computer_id}/scan", response_model=dict)
async def trigger_software_scan(
    computer_id: str,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.TECHNICIAN])),
    db: AsyncSession = Depends(get_db),
):
    """Trigger software inventory scan"""
    # TODO: Send command to agent
    return {"message": "Software scan triggered", "computer_id": computer_id}


@software_router.get("/report/installed", response_model=dict)
async def get_installed_software_report(
    software_name: Optional[str] = None,
    min_computers: int = Query(1, ge=1),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get software installation report across all computers"""
    query = select(
        SoftwareInfo.name,
        SoftwareInfo.version,
        SoftwareInfo.publisher,
        func.count(SoftwareInfo.computer_id.distinct()).label("install_count"),
    ).group_by(SoftwareInfo.name, SoftwareInfo.version, SoftwareInfo.publisher)

    if software_name:
        query = query.where(SoftwareInfo.name.ilike(f"%{software_name}%"))

    query = query.having(func.count(SoftwareInfo.computer_id.distinct()) >= min_computers)
    query = query.order_by(func.count(SoftwareInfo.computer_id.distinct()).desc())

    result = await db.execute(query)
    rows = result.all()

    return {
        "items": [
            {
                "name": row[0],
                "version": row[1],
                "publisher": row[2],
                "install_count": row[3],
            }
            for row in rows
        ]
    }