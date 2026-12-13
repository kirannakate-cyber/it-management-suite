"""
Windows Patch Management models
विंडोज पॅच मॅनेजमेंट मॉडेल्स
"""
import enum
from uuid import uuid4
from datetime import datetime
from sqlalchemy import String, Boolean, Enum, ForeignKey, Text, Integer, DateTime, JSON, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base, TimestampMixin


class UpdateClassification(str, enum.Enum):
    CRITICAL = "critical"
    SECURITY = "security"
    DEFINITION = "definition"
    DRIVER = "driver"
    FEATURE_PACK = "feature_pack"
    ROLLUP = "rollup"
    SERVICE_PACK = "service_pack"
    TOOL = "tool"
    UPDATE = "update"
    UPGRADE = "upgrade"


class UpdateStatus(str, enum.Enum):
    NOT_INSTALLED = "not_installed"
    INSTALLED = "installed"
    FAILED = "failed"
    PENDING_REBOOT = "pending_reboot"
    DOWNLOADING = "downloading"
    DOWNLOADED = "downloaded"
    INSTALLING = "installing"


class ApprovalStatus(str, enum.Enum):
    UNAPPROVED = "unapproved"
    APPROVED = "approved"
    DECLINED = "declined"
    MANUAL = "manual"


class DeploymentPhase(str, enum.Enum):
    PLANNING = "planning"
    DOWNLOADING = "downloading"
    STAGING = "staging"
    INSTALLING = "installing"
    REBOOTING = "rebooting"
    VERIFYING = "verifying"
    COMPLETED = "completed"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"


class WindowsUpdate(Base, TimestampMixin):
    __tablename__ = "windows_updates"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    update_id: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)  # KB number or GUID
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    classification: Mapped[UpdateClassification] = mapped_column(Enum(UpdateClassification), index=True, nullable=False)
    kb_numbers: Mapped[list] = mapped_column(JSON, nullable=True)  # List of KB articles
    cve_ids: Mapped[list] = mapped_column(JSON, nullable=True)  # Related CVEs
    severity: Mapped[str] = mapped_column(String(20), nullable=True)  # Critical, Important, Moderate, Low
    release_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    size_mb: Mapped[int] = mapped_column(Integer, nullable=True)
    download_url: Mapped[str] = mapped_column(String(500), nullable=True)
    supports_wu: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)  # Windows Update
    supports_wsus: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)  # WSUS
    requires_reboot: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    superseded_by: Mapped[str] = mapped_column(String(100), nullable=True)
    supersedes: Mapped[list] = mapped_column(JSON, nullable=True)
    applicable_products: Mapped[list] = mapped_column(JSON, nullable=True)  # Windows versions
    architecture: Mapped[str] = mapped_column(String(20), nullable=True)
    languages: Mapped[list] = mapped_column(JSON, nullable=True)
    is_beta: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    msr_cve: Mapped[str] = mapped_column(String(20), nullable=True)  # MSRC severity


class PatchStatus(Base, TimestampMixin):
    __tablename__ = "patch_status"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    computer_id: Mapped[str] = mapped_column(String(36), ForeignKey("computers.id"), index=True, nullable=False)
    update_id: Mapped[str] = mapped_column(String(36), ForeignKey("windows_updates.id"), index=True, nullable=False)
    status: Mapped[UpdateStatus] = mapped_column(Enum(UpdateStatus), default=UpdateStatus.NOT_INSTALLED, index=True, nullable=False)
    approval_status: Mapped[ApprovalStatus] = mapped_column(Enum(ApprovalStatus), default=ApprovalStatus.UNAPPROVED, nullable=False)
    installed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    failed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    error_code: Mapped[str] = mapped_column(String(20), nullable=True)
    error_message: Mapped[str] = mapped_column(Text, nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_retry: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    deployment_id: Mapped[str] = mapped_column(String(36), ForeignKey("patch_deployments.id"), nullable=True)

    # Relationships
    computer = relationship("Computer", back_populates="patch_status")
    update = relationship("WindowsUpdate")
    deployment = relationship("PatchDeployment", back_populates="patch_statuses")

    __table_args__ = (
        Index('ix_patch_status_computer_update', 'computer_id', 'update_id', unique=True),
    )


class PatchDeployment(Base, TimestampMixin):
    __tablename__ = "patch_deployments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    status: Mapped[DeploymentPhase] = mapped_column(Enum(DeploymentPhase), default=DeploymentPhase.PLANNING, index=True, nullable=False)
    target_type: Mapped[str] = mapped_column(String(20), nullable=False)  # all, group, dynamic, computers
    target_ids: Mapped[list] = mapped_column(JSON, nullable=True)
    update_filters: Mapped[dict] = mapped_column(JSON, nullable=True)  # Classification, severity, date range, etc.
    schedule_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    deadline: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    reboot_behavior: Mapped[str] = mapped_column(String(20), default="prompt", nullable=False)  # prompt, force, suppress, scheduled
    max_reboots: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    maintenance_window_start: Mapped[str] = mapped_column(String(10), nullable=True)  # HH:MM
    maintenance_window_end: Mapped[str] = mapped_column(String(10), nullable=True)
    approve_automatically: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)

    # Relationships
    patch_statuses = relationship("PatchStatus", back_populates="deployment", cascade="all, delete-orphan")
    creator = relationship("User", foreign_keys=[created_by])


class WSUSConfig(Base, TimestampMixin):
    __tablename__ = "wsus_config"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    server_url: Mapped[str] = mapped_column(String(200), nullable=False)
    port: Mapped[int] = mapped_column(Integer, default=8530, nullable=False)
    use_ssl: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    username: Mapped[str] = mapped_column(String(100), nullable=True)
    password_encrypted: Mapped[str] = mapped_column(String(500), nullable=True)
    sync_schedule: Mapped[str] = mapped_column(String(100), nullable=True)  # Cron expression
    last_sync: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    sync_status: Mapped[str] = mapped_column(String(50), nullable=True)
    auto_approve_rules: Mapped[list] = mapped_column(JSON, nullable=True)
    target_groups: Mapped[list] = mapped_column(JSON, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class WindowsBuild(Base, TimestampMixin):
    __tablename__ = "windows_builds"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    computer_id: Mapped[str] = mapped_column(String(36), ForeignKey("computers.id"), index=True, nullable=False)
    build_number: Mapped[str] = mapped_column(String(20), nullable=False)  # e.g., 22621.2715
    version: Mapped[str] = mapped_column(String(20), nullable=True)  # 22H2, 23H2, etc.
    edition: Mapped[str] = mapped_column(String(50), nullable=True)  # Pro, Enterprise, Education
    install_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    ubr: Mapped[int] = mapped_column(Integer, nullable=True)  # Update Build Revision
    is_latest: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    end_of_support: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    upgrade_available: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    target_build: Mapped[str] = mapped_column(String(20), nullable=True)

    computer = relationship("Computer")


class Windows11Upgrade(Base, TimestampMixin):
    __tablename__ = "windows11_upgrades"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    computer_id: Mapped[str] = mapped_column(String(36), ForeignKey("computers.id"), index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="pending", nullable=False)  # pending, checking, compatible, incompatible, downloading, installing, completed, failed
    compatibility_check: Mapped[dict] = mapped_column(JSON, nullable=True)  # TPM, Secure Boot, RAM, CPU, Disk
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    error_message: Mapped[str] = mapped_column(Text, nullable=True)
    rollback_available: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    initiated_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)

    computer = relationship("Computer")
    initiator = relationship("User", foreign_keys=[initiated_by])