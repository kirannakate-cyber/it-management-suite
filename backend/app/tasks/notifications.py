"""
Notification background tasks
नोटिफिकेशन बॅकग्राउंड टास्क्स
"""
from celery import shared_task
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from datetime import datetime, timedelta
import asyncio

from app.core.database import AsyncSessionLocal
from app.models.monitoring import Alert, AlertStatus
from app.models.ticket import Ticket, TicketStatus, SLAConfig
from app.core.config import get_settings
from app.core.celery_app import celery_app

settings = get_settings()


@shared_task
def send_pending_notifications():
    """Send pending notifications"""
    async def _send():
        async with AsyncSessionLocal() as db:
            await send_alert_notifications(db)
            await send_sla_breach_notifications(db)

    asyncio.run(_send())


async def send_alert_notifications(db: AsyncSession):
    """Send notifications for new critical alerts"""
    # Get unacknowledged critical alerts from last hour
    since = datetime.utcnow() - timedelta(hours=1)

    result = await db.execute(
        select(Alert).where(
            and_(
                Alert.created_at >= since,
                Alert.status == AlertStatus.ACTIVE,
                Alert.severity.in_(["critical", "warning"]),
            )
        )
    )
    alerts = result.scalars().all()

    for alert in alerts:
        # In production, send email/Telegram/Teams
        print(f"Sending notification for alert: {alert.message}")


async def send_sla_breach_notifications(db: AsyncSession):
    """Send SLA breach notifications"""
    result = await db.execute(
        select(Ticket).where(
            and_(
                Ticket.sla_breach_at.isnot(None),
                Ticket.sla_breach_at <= datetime.utcnow(),
                Ticket.status.in_([TicketStatus.OPEN, TicketStatus.IN_PROGRESS]),
            )
        )
    )
    tickets = result.scalars().all()

    for ticket in tickets:
        print(f"SLA breach notification for ticket: {ticket.ticket_number}")


@shared_task
def send_email_notification(to_email: str, subject: str, body: str):
    """Send email notification"""
    # In production, use SMTP
    print(f"Email to {to_email}: {subject}")


@shared_task
def send_telegram_notification(chat_id: str, message: str):
    """Send Telegram notification"""
    # In production, use Telegram Bot API
    print(f"Telegram to {chat_id}: {message}")


@shared_task
def send_teams_notification(webhook_url: str, message: str):
    """Send Microsoft Teams notification"""
    # In production, use Teams webhook
    print(f"Teams: {message}")