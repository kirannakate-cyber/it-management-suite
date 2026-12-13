"""
Deployment background tasks
डिप्लॉयमेंट बॅकग्राउंड टास्क्स
"""
from celery import shared_task
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from datetime import datetime
import asyncio

from app.core.database import AsyncSessionLocal
from app.models.deployment import Deployment, DeploymentTask, DeploymentStatus, TaskStatus, SoftwarePackage
from app.models.computer import Computer
from app.core.celery_app import celery_app


@shared_task
def process_pending_deployments():
    """Process pending deployments"""
    async def _process():
        async with AsyncSessionLocal() as db:
            # Get deployments ready to start
            result = await db.execute(
                select(Deployment).where(
                    and_(
                        Deployment.status == DeploymentStatus.APPROVED,
                        Deployment.schedule_at <= datetime.utcnow(),
                    )
                )
            )
            deployments = result.scalars().all()

            for deployment in deployments:
                try:
                    await start_deployment(deployment.id, db)
                except Exception as e:
                    print(f"Error starting deployment {deployment.id}: {e}")

    asyncio.run(_process())


async def start_deployment(deployment_id: str, db: AsyncSession):
    """Start a deployment"""
    result = await db.execute(
        select(Deployment)
        .options(selectinload(Deployment.tasks).selectinload(DeploymentTask.computer))
        .where(Deployment.id == deployment_id)
    )
    deployment = result.scalar_one_or_none()

    if not deployment:
        return

    deployment.status = DeploymentStatus.IN_PROGRESS
    deployment.started_at = datetime.utcnow()
    await db.commit()

    # Process tasks in batches
    pending_tasks = [t for t in deployment.tasks if t.status == TaskStatus.PENDING]

    for task in pending_tasks:
        try:
            await execute_deployment_task(task.id, db)
        except Exception as e:
            print(f"Error executing task {task.id}: {e}")
            task.status = TaskStatus.FAILED
            task.error_message = str(e)
            task.completed_at = datetime.utcnow()

    await db.commit()

    # Check if all tasks completed
    await check_deployment_completion(deployment_id, db)


async def execute_deployment_task(task_id: str, db: AsyncSession):
    """Execute a single deployment task"""
    result = await db.execute(
        select(DeploymentTask)
        .options(selectinload(DeploymentTask.deployment).selectinload(Deployment.package))
        .where(DeploymentTask.id == task_id)
    )
    task = result.scalar_one_or_none()

    if not task:
        return

    task.status = TaskStatus.INSTALLING
    task.started_at = datetime.utcnow()
    task.attempt += 1
    await db.commit()

    # Simulate installation (in production, send command to agent)
    await asyncio.sleep(2)  # Simulate work

    # Simulate success/failure
    import random
    if random.random() > 0.1:  # 90% success rate
        task.status = TaskStatus.SUCCESS
        task.exit_code = 0
        task.output_log = "Installation completed successfully"
    else:
        task.status = TaskStatus.FAILED
        task.exit_code = 1
        task.error_message = "Installation failed: simulated error"

    task.completed_at = datetime.utcnow()
    await db.commit()


async def check_deployment_completion(deployment_id: str, db: AsyncSession):
    """Check if deployment is complete"""
    result = await db.execute(
        select(Deployment)
        .options(selectinload(Deployment.tasks))
        .where(Deployment.id == deployment_id)
    )
    deployment = result.scalar_one_or_none()

    if not deployment:
        return

    all_completed = all(t.status in [TaskStatus.SUCCESS, TaskStatus.FAILED, TaskStatus.SKIPPED] for t in deployment.tasks)

    if all_completed:
        failed_count = sum(1 for t in deployment.tasks if t.status == TaskStatus.FAILED)
        if failed_count == 0:
            deployment.status = DeploymentStatus.SUCCESS
        else:
            deployment.status = DeploymentStatus.FAILED
        deployment.completed_at = datetime.utcnow()
        await db.commit()


@shared_task
def retry_failed_tasks():
    """Retry failed deployment tasks"""
    async def _retry():
        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(DeploymentTask).where(
                    and_(
                        DeploymentTask.status == TaskStatus.FAILED,
                        DeploymentTask.attempt < DeploymentTask.max_attempts,
                    )
                )
            )
            tasks = result.scalars().all()

            for task in tasks:
                task.status = TaskStatus.PENDING
                task.error_message = None

            await db.commit()

    asyncio.run(_retry())