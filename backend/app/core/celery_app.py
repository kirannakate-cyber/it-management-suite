"""
Celery configuration for background tasks
सेलेरी कॉन्फिगरेशन बैकग्राउंड टास्क्सकरिता
"""
from celery import Celery
from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "it_management",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=[
        "app.tasks.monitoring",
        "app.tasks.deployments",
        "app.tasks.security",
        "app.tasks.patches",
        "app.tasks.ad_sync",
        "app.tasks.notifications",
    ],
)

# Celery configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=3600,  # 1 hour
    task_soft_time_limit=3300,  # 55 minutes
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=100,
    result_expires=86400,  # 24 hours
    beat_schedule={
        # Monitoring tasks
        "collect-metrics": {
            "task": "app.tasks.monitoring.collect_all_metrics",
            "schedule": settings.MONITORING_INTERVAL_SECONDS,
        },
        "check-alerts": {
            "task": "app.tasks.monitoring.check_alert_rules",
            "schedule": settings.ALERT_CHECK_INTERVAL_SECONDS,
        },
        # Deployment tasks
        "process-deployments": {
            "task": "app.tasks.deployments.process_pending_deployments",
            "schedule": 60.0,  # Every minute
        },
        "retry-failed-deployments": {
            "task": "app.tasks.deployments.retry_failed_tasks",
            "schedule": 300.0,  # Every 5 minutes
        },
        # Security tasks
        "run-scheduled-scans": {
            "task": "app.tasks.security.run_scheduled_scans",
            "schedule": 3600.0,  # Every hour
        },
        "check-compliance": {
            "task": "app.tasks.security.check_all_compliance",
            "schedule": 86400.0,  # Daily
        },
        # Patch tasks
        "sync-windows-updates": {
            "task": "app.tasks.patches.sync_windows_updates",
            "schedule": 86400.0,  # Daily
        },
        "check-patch-deployments": {
            "task": "app.tasks.patches.check_patch_deployments",
            "schedule": 300.0,  # Every 5 minutes
        },
        # AD Sync
        "sync-active-directory": {
            "task": "app.tasks.ad_sync.sync_all",
            "schedule": 86400.0,  # Daily
        },
        # Notifications
        "send-notifications": {
            "task": "app.tasks.notifications.send_pending_notifications",
            "schedule": 60.0,  # Every minute
        },
        # Cleanup
        "cleanup-old-metrics": {
            "task": "app.tasks.maintenance.cleanup_old_metrics",
            "schedule": 86400.0,  # Daily
        },
        "cleanup-old-audit-logs": {
            "task": "app.tasks.maintenance.cleanup_old_audit_logs",
            "schedule": 604800.0,  # Weekly
        },
    },
)

# Auto-discover tasks
celery_app.autodiscover_tasks()


@celery_app.task(bind=True, ignore_result=True)
def debug_task(self):
    print(f"Request: {self.request!r}")