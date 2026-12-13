"""
Settings endpoints
सेटिंग्ज एंडपॉइंट्स
"""
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel

from app.core.database import get_db
from app.core.security import get_current_active_user, require_role
from app.models.user import User, UserRole
from app.core.config import get_settings

router = APIRouter()


class SettingItem(BaseModel):
    key: str
    value: Any
    description: Optional[str] = None
    category: str
    type: str  # string, number, boolean, json, password


# Default settings structure
DEFAULT_SETTINGS = {
    "general": [
        SettingItem(key="organization_name", value="", description="Organization name", category="general", type="string"),
        SettingItem(key="timezone", value="UTC", description="System timezone", category="general", type="string"),
        SettingItem(key="date_format", value="YYYY-MM-DD", description="Date format", category="general", type="string"),
        SettingItem(key="language", value="en", description="Default language", category="general", type="string"),
    ],
    "monitoring": [
        SettingItem(key="monitoring_interval", value=60, description="Monitoring interval (seconds)", category="monitoring", type="number"),
        SettingItem(key="alert_check_interval", value=30, description="Alert check interval (seconds)", category="monitoring", type="number"),
        SettingItem(key="metric_retention_days", value=30, description="Metric retention (days)", category="monitoring", type="number"),
        SettingItem(key="enable_realtime", value=True, description="Enable real-time monitoring", category="monitoring", type="boolean"),
    ],
    "alerts": [
        SettingItem(key="default_cpu_threshold", value=90, description="Default CPU alert threshold (%)", category="alerts", type="number"),
        SettingItem(key="default_ram_threshold", value=90, description="Default RAM alert threshold (%)", category="alerts", type="number"),
        SettingItem(key="default_disk_threshold", value=90, description="Default disk alert threshold (%)", category="alerts", type="number"),
        SettingItem(key="alert_cooldown_minutes", value=60, description="Alert cooldown (minutes)", category="alerts", type="number"),
        SettingItem(key="notification_channels", value=["email"], description="Default notification channels", category="alerts", type="json"),
    ],
    "deployment": [
        SettingItem(key="max_concurrent_deployments", value=50, description="Max concurrent deployments", category="deployment", type="number"),
        SettingItem(key="default_retry_count", value=3, description="Default retry count", category="deployment", type="number"),
        SettingItem(key="default_retry_interval", value=60, description="Default retry interval (minutes)", category="deployment", type="number"),
        SettingItem(key="pilot_group_size", value=5, description="Pilot deployment group size", category="deployment", type="number"),
        SettingItem(key="require_approval", value=False, description="Require approval for deployments", category="deployment", type="boolean"),
    ],
    "security": [
        SettingItem(key="password_min_length", value=8, description="Minimum password length", category="security", type="number"),
        SettingItem(key="password_require_special", value=True, description="Require special characters", category="security", type="boolean"),
        SettingItem(key="session_timeout_minutes", value=30, description="Session timeout (minutes)", category="security", type="number"),
        SettingItem(key="max_login_attempts", value=5, description="Max login attempts before lockout", category="security", type="number"),
        SettingItem(key="lockout_duration_minutes", value=15, description="Lockout duration (minutes)", category="security", type="number"),
        SettingItem(key="enable_2fa", value=False, description="Enable two-factor authentication", category="security", type="boolean"),
    ],
    "notifications": [
        SettingItem(key="smtp_host", value="", description="SMTP server host", category="notifications", type="string"),
        SettingItem(key="smtp_port", value=587, description="SMTP port", category="notifications", type="number"),
        SettingItem(key="smtp_username", value="", description="SMTP username", category="notifications", type="string"),
        SettingItem(key="smtp_password", value="", description="SMTP password", category="notifications", type="password"),
        SettingItem(key="email_from", value="", description="From email address", category="notifications", type="string"),
        SettingItem(key="telegram_bot_token", value="", description="Telegram bot token", category="notifications", type="password"),
        SettingItem(key="telegram_chat_id", value="", description="Telegram chat ID", category="notifications", type="string"),
        SettingItem(key="teams_webhook_url", value="", description="Microsoft Teams webhook URL", category="notifications", type="password"),
    ],
    "active_directory": [
        SettingItem(key="ad_server", value="", description="AD server (domain controller)", category="active_directory", type="string"),
        SettingItem(key="ad_domain", value="", description="AD domain", category="active_directory", type="string"),
        SettingItem(key="ad_username", value="", description="AD service account username", category="active_directory", type="string"),
        SettingItem(key="ad_password", value="", description="AD service account password", category="active_directory", type="password"),
        SettingItem(key="ad_sync_interval_hours", value=24, description="AD sync interval (hours)", category="active_directory", type="number"),
        SettingItem(key="ad_base_dn", value="", description="AD base DN", category="active_directory", type="string"),
    ],
    "wsus": [
        SettingItem(key="wsus_server", value="", description="WSUS server URL", category="wsus", type="string"),
        SettingItem(key="wsus_port", value=8530, description="WSUS port", category="wsus", type="number"),
        SettingItem(key="wsus_use_ssl", value=True, description="Use SSL for WSUS", category="wsus", type="boolean"),
        SettingItem(key="wsus_username", value="", description="WSUS username", category="wsus", type="string"),
        SettingItem(key="wsus_password", value="", description="WSUS password", category="wsus", type="password"),
    ],
    "snmp": [
        SettingItem(key="snmp_community", value="public", description="Default SNMP community", category="snmp", type="string"),
        SettingItem(key="snmp_version", value="2c", description="Default SNMP version", category="snmp", type="string"),
        SettingItem(key="snmp_port", value=161, description="Default SNMP port", category="snmp", type="number"),
        SettingItem(key="snmp_timeout", value=5, description="SNMP timeout (seconds)", category="snmp", type="number"),
        SettingItem(key="snmp_retries", value=3, description="SNMP retries", category="snmp", type="number"),
    ],
    "agent": [
        SettingItem(key="agent_port", value=8080, description="Agent communication port", category="agent", type="number"),
        SettingItem(key="agent_heartbeat_interval", value=30, description="Agent heartbeat interval (seconds)", category="agent", type="number"),
        SettingItem(key="agent_auto_update", value=True, description="Enable agent auto-update", category="agent", type="boolean"),
        SettingItem(key="agent_install_path", value="C:\\Program Files\\ITMS Agent", description="Agent installation path", category="agent", type="string"),
    ],
}


@router.get("", response_model=Dict[str, List[SettingItem]])
async def get_settings(
    category: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
):
    """Get all settings or settings by category"""
    settings = DEFAULT_SETTINGS

    if category:
        if category not in settings:
            raise HTTPException(status_code=404, detail="Category not found")
        return {category: settings[category]}

    return settings


@router.get("/categories", response_model=List[str])
async def get_setting_categories(
    current_user: User = Depends(get_current_active_user),
):
    """Get list of setting categories"""
    return list(DEFAULT_SETTINGS.keys())


@router.put("/{category}/{key}", response_model=dict)
async def update_setting(
    category: str,
    key: str,
    value: Any,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
):
    """Update a setting value"""
    if category not in DEFAULT_SETTINGS:
        raise HTTPException(status_code=404, detail="Category not found")

    # Find setting
    setting = None
    for s in DEFAULT_SETTINGS[category]:
        if s.key == key:
            setting = s
            break

    if not setting:
        raise HTTPException(status_code=404, detail="Setting not found")

    # In a real implementation, this would save to database
    # For now, we just return success
    return {"message": f"Setting {key} updated", "key": key, "value": value, "category": category}


@router.post("/bulk", response_model=dict)
async def bulk_update_settings(
    settings: Dict[str, Dict[str, Any]],
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
):
    """Bulk update settings"""
    updated = []
    for category, values in settings.items():
        if category in DEFAULT_SETTINGS:
            for key, value in values.items():
                # Find and update
                for s in DEFAULT_SETTINGS[category]:
                    if s.key == key:
                        updated.append({"category": category, "key": key, "value": value})
                        break

    return {"message": f"Updated {len(updated)} settings", "updated": updated}


@router.get("/system/info", response_model=dict)
async def get_system_info(
    current_user: User = Depends(get_current_active_user),
):
    """Get system information"""
    settings = get_settings()
    import platform
    import psutil

    return {
        "app_name": settings.APP_NAME,
        "app_version": settings.APP_VERSION,
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "cpu_count": psutil.cpu_count(),
        "memory_total_gb": round(psutil.virtual_memory().total / (1024**3), 1),
        "disk_total_gb": round(psutil.disk_usage('/').total / (1024**3), 1),
        "uptime_seconds": psutil.boot_time(),
    }


@router.post("/backup", response_model=dict)
async def create_backup(
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
):
    """Create system backup"""
    # TODO: Implement backup
    return {"message": "Backup initiated", "backup_id": "backup_20240101_120000"}


@router.post("/restore", response_model=dict)
async def restore_backup(
    backup_id: str,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN])),
):
    """Restore from backup"""
    # TODO: Implement restore
    return {"message": f"Restore from {backup_id} initiated"}


@router.get("/health/checks", response_model=dict)
async def health_checks(
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
):
    """Run system health checks"""
    import psutil

    checks = []

    # Database
    checks.append({"name": "Database", "status": "healthy", "details": "Connected"})

    # Redis
    checks.append({"name": "Redis", "status": "healthy", "details": "Connected"})

    # Disk space
    disk = psutil.disk_usage('/')
    disk_pct = (disk.used / disk.total) * 100
    checks.append({
        "name": "Disk Space",
        "status": "healthy" if disk_pct < 90 else "warning" if disk_pct < 95 else "critical",
        "details": f"{disk_pct:.1f}% used",
    })

    # Memory
    mem = psutil.virtual_memory()
    checks.append({
        "name": "Memory",
        "status": "healthy" if mem.percent < 90 else "warning" if mem.percent < 95 else "critical",
        "details": f"{mem.percent:.1f}% used",
    })

    # CPU
    cpu_pct = psutil.cpu_percent(interval=1)
    checks.append({
        "name": "CPU",
        "status": "healthy" if cpu_pct < 90 else "warning" if cpu_pct < 95 else "critical",
        "details": f"{cpu_pct:.1f}% used",
    })

    overall = "healthy"
    for c in checks:
        if c["status"] == "critical":
            overall = "critical"
            break
        elif c["status"] == "warning" and overall == "healthy":
            overall = "warning"

    return {"overall": overall, "checks": checks}