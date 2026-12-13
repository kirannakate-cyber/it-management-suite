"""
Patch management background tasks
पॅच मॅनेजमेंट बॅकग्राउंड टास्क्स
"""
from celery import shared_task
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from datetime import datetime, timedelta
import asyncio

from app.core.database import AsyncSessionLocal
from app.models.patch import PatchDeployment, PatchStatus, DeploymentPhase, WindowsUpdate
from app.models.computer import Computer
from app.core.celery_app import celery_app


@shared_task
def sync_windows_updates():
    """Sync Windows updates from Microsoft/WSUS"""
    async def _sync():
        async with AsyncSessionLocal() as db:
            # In production, this would call Microsoft API or WSUS
            # For now, just log
            print("Syncing Windows updates...")

    asyncio.run(_sync())


@shared_task
def check_patch_deployments():
    """Check and process patch deployments"""
    async def _check():
        async with AsyncSessionLocal() as db:
            # Get deployments ready to start
            result = await db.execute(
                select(PatchDeployment).where(
                    and_(
                        PatchDeployment.status == DeploymentPhase.PLANNING,
                        PatchDeployment.schedule_at <= datetime.utcnow(),
                    )
                )
            )
            deployments = result.scalars().all()

            for deployment in deployments:
                try:
                    await process_patch_deployment(deployment.id, db)
                except Exception as e:
                    print(f"Error processing patch deployment {deployment.id}: {e}")

    asyncio.run(_check())


async def process_patch_deployment(deployment_id: str, db: AsyncSession):
    """Process a patch deployment"""
    result = await db.execute(
        select(PatchDeployment)
        .options(selectinload(PatchDeployment.patch_statuses))
        .where(PatchDeployment.id == deployment_id)
    )
    deployment = result.scalar_one_or_none()

    if not deployment:
        return

    deployment.status = DeploymentPhase.DOWNLOADING
    deployment.started_at = datetime.utcnow()
    await db.commit()

    # Simulate download phase
    await asyncio.sleep(2)

    deployment.status = DeploymentPhase.INSTALLING
    await db.commit()

    # Process patch statuses
    for ps in deployment.patch_statuses:
        if ps.status != UpdateStatus.NOT_INSTALLED:
            continue

        # Simulate installation
        await asyncio.sleep(0.1)

        # 95% success rate
        import random
        if random.random() > 0.05:
            ps.status = UpdateStatus.INSTALLED
            ps.installed_at = datetime.utcnow()
        else:
            ps.status = UpdateStatus.FAILED
            ps.error_code = "0x80070002"
            ps.error_message = "Installation failed"
            ps.retry_count += 1

    deployment.status = DeploymentPhase.VERIFYING
    await db.commit()

    await asyncio.sleep(1)

    # Check for reboots
    pending_reboot = any(ps.status == UpdateStatus.INSTALLED for ps in deployment.patch_statuses)

    if pending_reboot and deployment.reboot_behavior != "suppress":
        deployment.status = DeploymentPhase.REBOOTING
        await db.commit()
        await asyncio.sleep(2)  # Simulate reboot

    deployment.status = DeploymentPhase.COMPLETED
    deployment.completed_at = datetime.utcnow()
    await db.commit()