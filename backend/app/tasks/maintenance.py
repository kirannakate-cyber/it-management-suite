"""
Maintenance background tasks
रखाव बॅकग्राउंड टास्क्स
"""
from celery import shared_task
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete, func
from datetime import datetime, timedelta
import asyncio

from app.core.database import AsyncSessionLocal
from app.models.monitoring import MonitoringMetric
from app.models.audit import AuditLog, ChangeLog, SessionLog, APIUsageLog
from app.core.celery_app import celery_app


@shared_task
def cleanup_old_metrics():
    """Clean up old monitoring metrics"""
    async def _cleanup():
        async with AsyncSessionLocal() as db:
            # Keep metrics for 30 days
            cutoff = datetime.utcnow() - timedelta(days=30)

            result = await db.execute(
                delete(MonitoringMetric).where(MonitoringMetric.timestamp < cutoff)
            )
            print(f"Cleaned up {result.rowcount} old metrics")

    asyncio.run(_cleanup())


@shared_task
def cleanup_old_audit_logs():
    """Clean up old audit logs"""
    async def _cleanup():
        async with AsyncSessionLocal() as db:
            # Keep audit logs for 1 year
            cutoff = datetime.utcnow() - timedelta(days=365)

            result = await db.execute(
                delete(AuditLog).where(AuditLog.timestamp < cutoff)
            )
            print(f"Cleaned up {result.rowcount} old audit logs")

            # Keep change logs for 1 year
            result = await db.execute(
                delete(ChangeLog).where(ChangeLog.timestamp < cutoff)
            )
            print(f"Cleaned up {result.rowcount} old change logs")

            # Keep session logs for 90 days
            session_cutoff = datetime.utcnow() - timedelta(days=90)
            result = await db.execute(
                delete(SessionLog).where(SessionLog.started_at < session_cutoff)
            )
            print(f"Cleaned up {result.rowcount} old session logs")

            # Keep API usage logs for 90 days
            api_cutoff = datetime.utcnow() - timedelta(days=90)
            result = await db.execute(
                delete(APIUsageLog).where(APIUsageLog.timestamp < api_cutoff)
            )
            print(f"Cleaned up {result.rowcount} old API usage logs")

    asyncio.run(_cleanup())


@shared_task
def aggregate_metrics():
    """Aggregate metrics for faster dashboard queries"""
    async def _aggregate():
        async with AsyncSessionLocal() as db:
            # This would create hourly/daily aggregates
            # For now, just log
            print("Aggregating metrics...")

    asyncio.run(_aggregate())