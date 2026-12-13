"""
Monitoring and Alert models
मॉनिटरिंग आणि अॅलर्ट मॉडेल्स
"""
import enum
from uuid import uuid4
from datetime import datetime
from sqlalchemy import String, Boolean, Enum, ForeignKey, Text, Integer, Float, DateTime, Index, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base, TimestampMixin


class AlertSeverity(str, enum.Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class AlertStatus(str, enum.Enum):
    ACTIVE = "active"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"
    SUPPRESSED = "suppressed"


class MetricType(str, enum.Enum):
    CPU_USAGE = "cpu_usage"
    RAM_USAGE = "ram_usage"
    DISK_USAGE = "disk_usage"
    NETWORK_IN = "network_in"
    NETWORK_OUT = "network_out"
    DISK_READ = "disk_read"
    DISK_WRITE = "disk_write"
    PROCESS_COUNT = "process_count"
    TEMPERATURE = "temperature"
    FAN_SPEED = "fan_speed"
    UPTIME = "uptime"


class MonitoringMetric(Base, TimestampMixin):
    __tablename__ = "monitoring_metrics"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    computer_id: Mapped[str] = mapped_column(String(36), ForeignKey("computers.id"), index=True, nullable=False)
    metric_type: Mapped[MetricType] = mapped_column(Enum(MetricType), index=True, nullable=False)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str] = mapped_column(String(20), nullable=True)  # %, MB, GB, C, RPM
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
    metadata: Mapped[dict] = mapped_column(JSON, nullable=True)

    # Relationships
    computer = relationship("Computer", back_populates="monitoring")

    __table_args__ = (
        Index('ix_monitoring_computer_type_time', 'computer_id', 'metric_type', 'timestamp'),
    )


class AlertRule(Base, TimestampMixin):
    __tablename__ = "alert_rules"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    metric_type: Mapped[MetricType] = mapped_column(Enum(MetricType), nullable=False)
    condition: Mapped[str] = mapped_column(String(20), nullable=False)  # >, <, >=, <=, ==, !=
    threshold: Mapped[float] = mapped_column(Float, nullable=False)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)  # How long condition must persist
    severity: Mapped[AlertSeverity] = mapped_column(Enum(AlertSeverity), default=AlertSeverity.WARNING, nullable=False)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notification_channels: Mapped[list] = mapped_column(JSON, nullable=True)  # email, telegram, teams
    group_ids: Mapped[list] = mapped_column(JSON, nullable=True)  # Apply to specific groups
    site_ids: Mapped[list] = mapped_column(JSON, nullable=True)  # Apply to specific sites
    cooldown_minutes: Mapped[int] = mapped_column(Integer, default=60, nullable=False)


class Alert(Base, TimestampMixin):
    __tablename__ = "alerts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    rule_id: Mapped[str] = mapped_column(String(36), ForeignKey("alert_rules.id"), nullable=False)
    computer_id: Mapped[str] = mapped_column(String(36), ForeignKey("computers.id"), index=True, nullable=False)
    severity: Mapped[AlertSeverity] = mapped_column(Enum(AlertSeverity), nullable=False)
    status: Mapped[AlertStatus] = mapped_column(Enum(AlertStatus), default=AlertStatus.ACTIVE, index=True, nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    current_value: Mapped[float] = mapped_column(Float, nullable=True)
    threshold_value: Mapped[float] = mapped_column(Float, nullable=True)
    acknowledged_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    acknowledged_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    metadata: Mapped[dict] = mapped_column(JSON, nullable=True)

    # Relationships
    rule = relationship("AlertRule")
    computer = relationship("Computer")
    acknowledged_by_user = relationship("User", foreign_keys=[acknowledged_by])

    __table_args__ = (
        Index('ix_alert_computer_status', 'computer_id', 'status'),
        Index('ix_alert_status_created', 'status', 'created_at'),
    )