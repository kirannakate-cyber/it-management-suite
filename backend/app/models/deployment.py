"""
Software Deployment models
सॉफ्टवेअर डिप्लॉयमेंट मॉडेल्स
"""
import enum
from uuid import uuid4
from datetime import datetime
from sqlalchemy import String, Boolean, Enum, ForeignKey, Text, Integer, DateTime, JSON, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base, TimestampMixin


class PackageType(str, enum.Enum):
    MSI = "msi"
    EXE = "exe"
    POWERSHELL = "powershell"
    SCRIPT = "script"
    ZIP = "zip"


class DeploymentStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    IN_PROGRESS = "in_progress"
    SUCCESS = "success"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"
    CANCELLED = "cancelled"


class TaskStatus(str, enum.Enum):
    PENDING = "pending"
    DOWNLOADING = "downloading"
    INSTALLING = "installing"
    VERIFYING = "verifying"
    SUCCESS = "success"
    FAILED = "failed"
    ROLLING_BACK = "rolling_back"
    SKIPPED = "skipped"


class SoftwarePackage(Base, TimestampMixin):
    __tablename__ = "software_packages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(200), index=True, nullable=False)
    version: Mapped[str] = mapped_column(String(50), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    package_type: Mapped[PackageType] = mapped_column(Enum(PackageType), nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=True)  # Local path or URL
    file_size_mb: Mapped[int] = mapped_column(Integer, nullable=True)
    file_hash: Mapped[str] = mapped_column(String(64), nullable=True)  # SHA256
    install_command: Mapped[str] = mapped_column(Text, nullable=True)
    uninstall_command: Mapped[str] = mapped_column(Text, nullable=True)
    silent_args: Mapped[str] = mapped_column(String(500), nullable=True)
    requires_reboot: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    architecture: Mapped[str] = mapped_column(String(20), nullable=True)  # x86, x64, arm64, all
    min_os_version: Mapped[str] = mapped_column(String(50), nullable=True)
    max_os_version: Mapped[str] = mapped_column(String(50), nullable=True)
    dependencies: Mapped[list] = mapped_column(JSON, nullable=True)  # List of package IDs
    category: Mapped[str] = mapped_column(String(100), nullable=True)
    tags: Mapped[list] = mapped_column(JSON, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)

    # Relationships
    deployments = relationship("Deployment", back_populates="package")
    creator = relationship("User", foreign_keys=[created_by])


class Deployment(Base, TimestampMixin):
    __tablename__ = "deployments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    package_id: Mapped[str] = mapped_column(String(36), ForeignKey("software_packages.id"), nullable=False)
    status: Mapped[DeploymentStatus] = mapped_column(Enum(DeploymentStatus), default=DeploymentStatus.PENDING, index=True, nullable=False)
    deployment_type: Mapped[str] = mapped_column(String(20), default="manual", nullable=False)  # manual, scheduled, pilot, auto_update
    target_type: Mapped[str] = mapped_column(String(20), nullable=False)  # all, group, dynamic_group, computers
    target_ids: Mapped[list] = mapped_column(JSON, nullable=True)  # List of group IDs or computer IDs
    schedule_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    approved_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    approved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    approval_required: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    max_retries: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    retry_interval_minutes: Mapped[int] = mapped_column(Integer, default=60, nullable=False)
    rollback_on_failure: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    pilot_count: Mapped[int] = mapped_column(Integer, default=5, nullable=False)  # For pilot deployments
    pilot_completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)

    # Relationships
    package = relationship("SoftwarePackage", back_populates="deployments")
    tasks = relationship("DeploymentTask", back_populates="deployment", cascade="all, delete-orphan")
    approver = relationship("User", foreign_keys=[approved_by])
    creator = relationship("User", foreign_keys=[created_by])


class DeploymentTask(Base, TimestampMixin):
    __tablename__ = "deployment_tasks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    deployment_id: Mapped[str] = mapped_column(String(36), ForeignKey("deployments.id"), index=True, nullable=False)
    computer_id: Mapped[str] = mapped_column(String(36), ForeignKey("computers.id"), index=True, nullable=False)
    status: Mapped[TaskStatus] = mapped_column(Enum(TaskStatus), default=TaskStatus.PENDING, index=True, nullable=False)
    attempt: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_attempts: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    error_message: Mapped[str] = mapped_column(Text, nullable=True)
    output_log: Mapped[str] = mapped_column(Text, nullable=True)
    exit_code: Mapped[int] = mapped_column(Integer, nullable=True)
    is_pilot: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    rolled_back: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    rollback_reason: Mapped[str] = mapped_column(Text, nullable=True)

    # Relationships
    deployment = relationship("Deployment", back_populates="tasks")
    computer = relationship("Computer", back_populates="deployments")

    __table_args__ = (
        Index('ix_deployment_task_deployment_computer', 'deployment_id', 'computer_id'),
        Index('ix_deployment_task_status', 'status'),
    )