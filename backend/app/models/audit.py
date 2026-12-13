"""
Audit and Change Log models
ऑडिट आणि चेंज लॉग मॉडेल्स
"""
import enum
from uuid import uuid4
from datetime import datetime
from sqlalchemy import String, Boolean, Enum, ForeignKey, Text, Integer, DateTime, JSON, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base, TimestampMixin


class AuditAction(str, enum.Enum):
    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    LOGIN = "login"
    LOGOUT = "logout"
    LOGIN_FAILED = "login_failed"
    PASSWORD_CHANGE = "password_change"
    PERMISSION_CHANGE = "permission_change"
    EXPORT = "export"
    IMPORT = "import"
    DEPLOY = "deploy"
    SCAN = "scan"
    APPROVE = "approve"
    REJECT = "reject"
    ACKNOWLEDGE = "acknowledge"
    RESOLVE = "resolve"
    REMOTE_SESSION = "remote_session"
    COMMAND_EXECUTE = "command_execute"
    FILE_TRANSFER = "file_transfer"


class AuditLog(Base, TimestampMixin):
    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), index=True, nullable=True)
    action: Mapped[AuditAction] = mapped_column(Enum(AuditAction), index=True, nullable=False)
    resource_type: Mapped[str] = mapped_column(String(100), index=True, nullable=True)  # computer, user, deployment, etc.
    resource_id: Mapped[str] = mapped_column(String(36), index=True, nullable=True)
    resource_name: Mapped[str] = mapped_column(String(200), nullable=True)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    old_values: Mapped[dict] = mapped_column(JSON, nullable=True)
    new_values: Mapped[dict] = mapped_column(JSON, nullable=True)
    ip_address: Mapped[str] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[str] = mapped_column(String(500), nullable=True)
    session_id: Mapped[str] = mapped_column(String(100), nullable=True)
    success: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    error_message: Mapped[str] = mapped_column(Text, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)

    # Relationships
    user = relationship("User", back_populates="audit_logs")

    __table_args__ = (
        Index('ix_audit_user_action_time', 'user_id', 'action', 'timestamp'),
        Index('ix_audit_resource_time', 'resource_type', 'resource_id', 'timestamp'),
    )


class ChangeLog(Base, TimestampMixin):
    __tablename__ = "change_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), index=True, nullable=False)
    computer_id: Mapped[str] = mapped_column(String(36), ForeignKey("computers.id"), index=True, nullable=True)
    change_type: Mapped[str] = mapped_column(String(50), index=True, nullable=False)  # hardware, software, config, network, security
    category: Mapped[str] = mapped_column(String(100), nullable=False)  # cpu, ram, disk, software_installed, service, registry, etc.
    field_name: Mapped[str] = mapped_column(String(100), nullable=True)
    old_value: Mapped[str] = mapped_column(Text, nullable=True)
    new_value: Mapped[str] = mapped_column(Text, nullable=True)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    source: Mapped[str] = mapped_column(String(50), default="agent", nullable=False)  # agent, manual, scan, ad_sync
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)

    # Relationships
    user = relationship("User", back_populates="change_logs")
    computer = relationship("Computer", back_populates="change_logs")

    __table_args__ = (
        Index('ix_change_computer_type_time', 'computer_id', 'change_type', 'timestamp'),
    )


class SessionLog(Base, TimestampMixin):
    __tablename__ = "session_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), index=True, nullable=False)
    session_id: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    ip_address: Mapped[str] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[str] = mapped_column(String(500), nullable=True)
    device_info: Mapped[dict] = mapped_column(JSON, nullable=True)
    location: Mapped[str] = mapped_column(String(200), nullable=True)  # GeoIP location
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ended_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_seconds: Mapped[int] = mapped_column(Integer, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    logout_reason: Mapped[str] = mapped_column(String(50), nullable=True)  # manual, timeout, forced, expired

    user = relationship("User")


class APIUsageLog(Base, TimestampMixin):
    __tablename__ = "api_usage_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    api_key_id: Mapped[str] = mapped_column(String(36), ForeignKey("api_keys.id"), index=True, nullable=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), index=True, nullable=True)
    endpoint: Mapped[str] = mapped_column(String(200), index=True, nullable=False)
    method: Mapped[str] = mapped_column(String(10), nullable=False)
    status_code: Mapped[int] = mapped_column(Integer, nullable=False)
    response_time_ms: Mapped[int] = mapped_column(Integer, nullable=True)
    request_size: Mapped[int] = mapped_column(Integer, nullable=True)
    response_size: Mapped[int] = mapped_column(Integer, nullable=True)
    ip_address: Mapped[str] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[str] = mapped_column(String(500), nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)


class APIKey(Base, TimestampMixin):
    __tablename__ = "api_keys"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    key_hash: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    key_prefix: Mapped[str] = mapped_column(String(20), nullable=False)  # First 8 chars for identification
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    permissions: Mapped[list] = mapped_column(JSON, nullable=True)  # List of allowed endpoints/actions
    rate_limit: Mapped[int] = mapped_column(Integer, default=1000, nullable=False)  # Requests per hour
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    last_used_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    user = relationship("User")
    usage_logs = relationship("APIUsageLog", back_populates="api_key")


# Add relationship to User model (will be added in user.py)
# User.api_keys = relationship("APIKey", back_populates="user")
# User.sessions = relationship("SessionLog", back_populates="user")