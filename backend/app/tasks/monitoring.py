"""
Monitoring background tasks
मॉनिटरिंग बॅकग्राउंड टास्क्स
"""
from celery import shared_task
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from datetime import datetime, timedelta
import psutil
import random

from app.core.database import AsyncSessionLocal
from app.models.computer import Computer, ComputerStatus, HardwareInfo
from app.models.monitoring import MonitoringMetric, MetricType, Alert, AlertRule, AlertStatus, AlertSeverity
from app.core.celery_app import celery_app


@shared_task(bind=True, max_retries=3)
def collect_all_metrics(self):
    """Collect metrics from all online computers"""
    async def _collect():
        async with AsyncSessionLocal() as db:
            # Get online computers
            result = await db.execute(
                select(Computer.id).where(Computer.status == ComputerStatus.ONLINE)
            )
            computer_ids = [r[0] for r in result.all()]

            for computer_id in computer_ids:
                try:
                    await collect_computer_metrics(computer_id, db)
                except Exception as e:
                    print(f"Error collecting metrics for {computer_id}: {e}")

    import asyncio
    asyncio.run(_collect())


async def collect_computer_metrics(computer_id: str, db: AsyncSession):
    """Collect metrics for a single computer"""
    # In production, this would query the agent via HTTP/WebSocket
    # For now, simulate metrics

    metrics = [
        (MetricType.CPU_USAGE, random.uniform(5, 95), "%"),
        (MetricType.RAM_USAGE, random.uniform(20, 90), "%"),
        (MetricType.DISK_USAGE, random.uniform(10, 85), "%"),
        (MetricType.NETWORK_IN, random.uniform(0, 100), "MB/s"),
        (MetricType.NETWORK_OUT, random.uniform(0, 50), "MB/s"),
        (MetricType.PROCESS_COUNT, random.randint(50, 300), "count"),
    ]

    for metric_type, value, unit in metrics:
        metric = MonitoringMetric(
            computer_id=computer_id,
            metric_type=metric_type,
            value=round(value, 2),
            unit=unit,
            timestamp=datetime.utcnow(),
        )
        db.add(metric)

    await db.commit()


@shared_task
def check_alert_rules():
    """Check all alert rules against current metrics"""
    async def _check():
        async with AsyncSessionLocal() as db:
            # Get enabled alert rules
            result = await db.execute(
                select(AlertRule).where(AlertRule.is_enabled == True)
            )
            rules = result.scalars().all()

            for rule in rules:
                try:
                    await evaluate_alert_rule(rule, db)
                except Exception as e:
                    print(f"Error evaluating rule {rule.id}: {e}")

    import asyncio
    asyncio.run(_check())


async def evaluate_alert_rule(rule: AlertRule, db: AsyncSession):
    """Evaluate a single alert rule"""
    # Get recent metrics for the rule's metric type
    since = datetime.utcnow() - timedelta(seconds=rule.duration_seconds or 300)

    query = select(MonitoringMetric).where(
        and_(
            MonitoringMetric.metric_type == rule.metric_type,
            MonitoringMetric.timestamp >= since,
        )
    )

    # Apply group/site filters if specified
    if rule.group_ids:
        query = query.join(Computer).where(Computer.group_id.in_(rule.group_ids))
    if rule.site_ids:
        query = query.join(Computer).where(Computer.site_id.in_(rule.site_ids))

    result = await db.execute(query)
    metrics = result.scalars().all()

    if not metrics:
        return

    # Check if condition is met
    triggered = False
    for metric in metrics:
        value = metric.value
        threshold = rule.threshold
        condition = rule.condition

        if condition == ">" and value > threshold:
            triggered = True
        elif condition == ">=" and value >= threshold:
            triggered = True
        elif condition == "<" and value < threshold:
            triggered = True
        elif condition == "<=" and value <= threshold:
            triggered = True
        elif condition == "==" and value == threshold:
            triggered = True
        elif condition == "!=" and value != threshold:
            triggered = True

        if triggered:
            # Check if alert already exists
            existing = await db.execute(
                select(Alert).where(
                    and_(
                        Alert.rule_id == rule.id,
                        Alert.computer_id == metric.computer_id,
                        Alert.status == AlertStatus.ACTIVE,
                    )
                )
            )
            if existing.scalar_one_or_none():
                return  # Alert already active

            # Create new alert
            alert = Alert(
                rule_id=rule.id,
                computer_id=metric.computer_id,
                severity=rule.severity,
                status=AlertStatus.ACTIVE,
                message=f"{rule.name}: {rule.metric_type.value} is {value}{metric.unit} (threshold: {threshold})",
                current_value=value,
                threshold_value=threshold,
            )
            db.add(alert)
            await db.commit()
            break