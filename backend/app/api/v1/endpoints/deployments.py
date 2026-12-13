"""
Deployment endpoints
डिप्लॉयमेंट एंडपॉइंट्स
"""
from typing import Optional, List
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import get_current_active_user, require_role
from app.models.user import User, UserRole
from app.models.deployment import (
    Deployment, DeploymentTask, DeploymentStatus, TaskStatus,
    SoftwarePackage, PackageType
)

router = APIRouter()


@router.get("", response_model=dict)
async def list_deployments(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    status: Optional[DeploymentStatus] = None,
    package_id: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List deployments"""
    query = select(Deployment).options(
        selectinload(Deployment.package),
        selectinload(Deployment.tasks),
    )

    if status:
        query = query.where(Deployment.status == status)
    if package_id:
        query = query.where(Deployment.package_id == package_id)

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(Deployment.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    deployments = result.scalars().all()

    # Add task summary
    items = []
    for d in deployments:
        task_counts = {}
        for t in d.tasks:
            task_counts[t.status.value] = task_counts.get(t.status.value, 0) + 1
        items.append({
            **d.__dict__,
            "task_summary": task_counts,
            "success_count": task_counts.get("success", 0),
            "failed_count": task_counts.get("failed", 0),
            "pending_count": task_counts.get("pending", 0) + task_counts.get("installing", 0),
        })

    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/{deployment_id}", response_model=dict)
async def get_deployment(
    deployment_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get deployment details with tasks"""
    result = await db.execute(
        select(Deployment)
        .options(
            selectinload(Deployment.package),
            selectinload(Deployment.tasks).selectinload(DeploymentTask.computer),
        )
        .where(Deployment.id == deployment_id)
    )
    deployment = result.scalar_one_or_none()

    if not deployment:
        raise HTTPException(status_code=404, detail="Deployment not found")

    return deployment


@router.post("", response_model=dict, status_code=201)
async def create_deployment(
    data: dict,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.TECHNICIAN])),
    db: AsyncSession = Depends(get_db),
):
    """Create a new deployment"""
    # Extract task-related fields
    target_type = data.pop("target_type", "computers")
    target_ids = data.pop("target_ids", [])

    deployment = Deployment(
        **data,
        created_by=current_user.id,
        target_type=target_type,
        target_ids=target_ids,
    )
    db.add(deployment)
    await db.flush()

    # Create tasks for target computers
    computers = []
    if target_type == "computers":
        comp_result = await db.execute(select(Computer).where(Computer.id.in_(target_ids)))
        computers = comp_result.scalars().all()
    elif target_type == "group":
        for group_id in target_ids:
            comp_result = await db.execute(select(Computer).where(Computer.group_id == group_id))
            computers.extend(comp_result.scalars().all())
    # TODO: dynamic_group, all

    # Create deployment tasks
    for computer in computers:
        task = DeploymentTask(
            deployment_id=deployment.id,
            computer_id=computer.id,
            max_attempts=deployment.max_retries,
            is_pilot=deployment.deployment_type == "pilot",
        )
        db.add(task)

    await db.commit()
    await db.refresh(deployment)
    return {"deployment": deployment, "message": "Deployment created successfully"}


@router.post("/{deployment_id}/start", response_model=dict)
async def start_deployment(
    deployment_id: str,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.TECHNICIAN])),
    db: AsyncSession = Depends(get_db),
):
    """Start a deployment"""
    result = await db.execute(select(Deployment).where(Deployment.id == deployment_id))
    deployment = result.scalar_one_or_none()

    if not deployment:
        raise HTTPException(status_code=404, detail="Deployment not found")

    if deployment.status != DeploymentStatus.PENDING and deployment.status != DeploymentStatus.APPROVED:
        raise HTTPException(status_code=400, detail="Deployment cannot be started")

    if deployment.approval_required and deployment.status != DeploymentStatus.APPROVED:
        raise HTTPException(status_code=400, detail="Deployment requires approval")

    deployment.status = DeploymentStatus.IN_PROGRESS
    deployment.started_at = datetime.utcnow()
    await db.commit()

    # TODO: Trigger actual deployment via Celery task
    return {"message": "Deployment started", "deployment_id": deployment_id}


@router.post("/{deployment_id}/approve", response_model=dict)
async def approve_deployment(
    deployment_id: str,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Approve a deployment"""
    result = await db.execute(select(Deployment).where(Deployment.id == deployment_id))
    deployment = result.scalar_one_or_none()

    if not deployment:
        raise HTTPException(status_code=404, detail="Deployment not found")

    deployment.status = DeploymentStatus.APPROVED
    deployment.approved_by = current_user.id
    deployment.approved_at = datetime.utcnow()
    await db.commit()

    return {"message": "Deployment approved"}


@router.post("/{deployment_id}/reject", response_model=dict)
async def reject_deployment(
    deployment_id: str,
    reason: str,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Reject a deployment"""
    result = await db.execute(select(Deployment).where(Deployment.id == deployment_id))
    deployment = result.scalar_one_or_none()

    if not deployment:
        raise HTTPException(status_code=404, detail="Deployment not found")

    deployment.status = DeploymentStatus.REJECTED
    await db.commit()

    return {"message": "Deployment rejected"}


@router.post("/{deployment_id}/cancel", response_model=dict)
async def cancel_deployment(
    deployment_id: str,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.TECHNICIAN])),
    db: AsyncSession = Depends(get_db),
):
    """Cancel a deployment"""
    result = await db.execute(
        select(Deployment)
        .options(selectinload(Deployment.tasks))
        .where(Deployment.id == deployment_id)
    )
    deployment = result.scalar_one_or_none()

    if not deployment:
        raise HTTPException(status_code=404, detail="Deployment not found")

    deployment.status = DeploymentStatus.CANCELLED
    # Cancel pending tasks
    for task in deployment.tasks:
        if task.status in [TaskStatus.PENDING, TaskStatus.DOWNLOADING]:
            task.status = TaskStatus.SKIPPED

    await db.commit()
    return {"message": "Deployment cancelled"}


@router.post("/{deployment_id}/retry-failed", response_model=dict)
async def retry_failed_tasks(
    deployment_id: str,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.TECHNICIAN])),
    db: AsyncSession = Depends(get_db),
):
    """Retry failed deployment tasks"""
    result = await db.execute(
        select(DeploymentTask)
        .where(DeploymentTask.deployment_id == deployment_id, DeploymentTask.status == TaskStatus.FAILED)
    )
    tasks = result.scalars().all()

    for task in tasks:
        if task.attempt < task.max_attempts:
            task.status = TaskStatus.PENDING
            task.attempt += 1
            task.error_message = None

    await db.commit()
    return {"message": f"Retrying {len(tasks)} failed tasks"}


@router.get("/{deployment_id}/tasks", response_model=dict)
async def get_deployment_tasks(
    deployment_id: str,
    status: Optional[TaskStatus] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(100, ge=1, le=500),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get deployment tasks"""
    query = select(DeploymentTask).options(selectinload(DeploymentTask.computer)).where(
        DeploymentTask.deployment_id == deployment_id
    )

    if status:
        query = query.where(DeploymentTask.status == status)

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(DeploymentTask.created_at).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    tasks = result.scalars().all()

    return {
        "items": tasks,
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.post("/{deployment_id}/rollback", response_model=dict)
async def rollback_deployment(
    deployment_id: str,
    computer_ids: List[str],
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Rollback deployment on specific computers"""
    # TODO: Execute uninstall commands
    return {"message": f"Rollback initiated for {len(computer_ids)} computers"}


# Import Computer
from app.models.computer import Computer