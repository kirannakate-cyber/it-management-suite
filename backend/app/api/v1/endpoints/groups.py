"""
Computer Group endpoints
कंप्यूटर ग्रुप एंडपॉइंट्स
"""
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import get_current_active_user, require_role
from app.models.user import User, UserRole
from app.models.computer import Computer, ComputerGroup

router = APIRouter()


@router.get("", response_model=dict)
async def list_groups(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    search: Optional[str] = None,
    is_dynamic: Optional[bool] = None,
    site_id: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List computer groups"""
    query = select(ComputerGroup).options(selectinload(ComputerGroup.children), selectinload(ComputerGroup.site))

    if search:
        query = query.where(ComputerGroup.name.ilike(f"%{search}%"))
    if is_dynamic is not None:
        query = query.where(ComputerGroup.is_dynamic == is_dynamic)
    if site_id:
        query = query.where(ComputerGroup.site_id == site_id)

    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        query = query.where(ComputerGroup.site_id == current_user.site_id)

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(ComputerGroup.name).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    groups = result.scalars().all()

    return {
        "items": groups,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size,
    }


@router.get("/tree", response_model=List[dict])
async def get_group_tree(
    site_id: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get hierarchical group tree"""
    query = select(ComputerGroup).where(ComputerGroup.parent_id.is_(None))
    if site_id:
        query = query.where(ComputerGroup.site_id == site_id)
    elif current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        query = query.where(ComputerGroup.site_id == current_user.site_id)

    query = query.options(selectinload(ComputerGroup.children))
    result = await db.execute(query)
    root_groups = result.scalars().all()

    def build_tree(group: ComputerGroup) -> dict:
        return {
            "id": group.id,
            "name": group.name,
            "description": group.description,
            "is_dynamic": group.is_dynamic,
            "computer_count": len(group.computers) if group.computers else 0,
            "children": [build_tree(child) for child in group.children] if group.children else [],
        }

    return [build_tree(g) for g in root_groups]


@router.get("/{group_id}", response_model=dict)
async def get_group(
    group_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get group details with computers"""
    result = await db.execute(
        select(ComputerGroup)
        .options(selectinload(ComputerGroup.computers), selectinload(ComputerGroup.children), selectinload(ComputerGroup.site))
        .where(ComputerGroup.id == group_id)
    )
    group = result.scalar_one_or_none()

    if not group:
        raise HTTPException(status_code=404, detail="Group not found")

    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id != group.site_id:
        raise HTTPException(status_code=403, detail="Access denied")

    return {
        "group": group,
        "computer_count": len(group.computers) if group.computers else 0,
        "children_count": len(group.children) if group.children else 0,
    }


@router.post("", response_model=dict, status_code=status.HTTP_201_CREATED)
async def create_group(
    data: dict,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.TECHNICIAN])),
    db: AsyncSession = Depends(get_db),
):
    """Create a new computer group"""
    group = ComputerGroup(**data)
    db.add(group)
    await db.commit()
    await db.refresh(group)
    return {"group": group, "message": "Group created successfully"}


@router.put("/{group_id}", response_model=dict)
async def update_group(
    group_id: str,
    data: dict,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.TECHNICIAN])),
    db: AsyncSession = Depends(get_db),
):
    """Update group"""
    result = await db.execute(select(ComputerGroup).where(ComputerGroup.id == group_id))
    group = result.scalar_one_or_none()

    if not group:
        raise HTTPException(status_code=404, detail="Group not found")

    for key, value in data.items():
        if hasattr(group, key):
            setattr(group, key, value)

    await db.commit()
    await db.refresh(group)
    return {"group": group, "message": "Group updated successfully"}


@router.delete("/{group_id}")
async def delete_group(
    group_id: str,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Delete group"""
    result = await db.execute(select(ComputerGroup).where(ComputerGroup.id == group_id))
    group = result.scalar_one_or_none()

    if not group:
        raise HTTPException(status_code=404, detail="Group not found")

    # Check for children
    children_result = await db.execute(select(ComputerGroup).where(ComputerGroup.parent_id == group_id))
    if children_result.scalars().first():
        raise HTTPException(status_code=400, detail="Cannot delete group with children. Move or delete children first.")

    await db.delete(group)
    await db.commit()
    return {"message": "Group deleted successfully"}


@router.post("/{group_id}/computers", response_model=dict)
async def add_computers_to_group(
    group_id: str,
    computer_ids: List[str],
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.TECHNICIAN])),
    db: AsyncSession = Depends(get_db),
):
    """Add computers to group"""
    result = await db.execute(select(ComputerGroup).where(ComputerGroup.id == group_id))
    group = result.scalar_one_or_none()

    if not group:
        raise HTTPException(status_code=404, detail="Group not found")

    if group.is_dynamic:
        raise HTTPException(status_code=400, detail="Cannot manually add computers to dynamic group")

    computers_result = await db.execute(select(Computer).where(Computer.id.in_(computer_ids)))
    computers = computers_result.scalars().all()

    for computer in computers:
        computer.group_id = group_id

    await db.commit()
    return {"message": f"Added {len(computers)} computers to group"}


@router.delete("/{group_id}/computers/{computer_id}")
async def remove_computer_from_group(
    group_id: str,
    computer_id: str,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.TECHNICIAN])),
    db: AsyncSession = Depends(get_db),
):
    """Remove computer from group"""
    result = await db.execute(select(Computer).where(Computer.id == computer_id, Computer.group_id == group_id))
    computer = result.scalar_one_or_none()

    if not computer:
        raise HTTPException(status_code=404, detail="Computer not found in this group")

    computer.group_id = None
    await db.commit()
    return {"message": "Computer removed from group"}


@router.post("/{group_id}/evaluate-dynamic", response_model=dict)
async def evaluate_dynamic_group(
    group_id: str,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.TECHNICIAN])),
    db: AsyncSession = Depends(get_db),
):
    """Evaluate dynamic group query and update membership"""
    result = await db.execute(select(ComputerGroup).where(ComputerGroup.id == group_id))
    group = result.scalar_one_or_none()

    if not group:
        raise HTTPException(status_code=404, detail="Group not found")

    if not group.is_dynamic or not group.dynamic_query:
        raise HTTPException(status_code=400, detail="Not a dynamic group or no query defined")

    # TODO: Parse and execute dynamic query
    # This would evaluate the JSON query against computers and update membership
    return {"message": "Dynamic group evaluation triggered", "group_id": group_id}