"""
Security and Endpoint Protection models
सिक्युरिटी आणि एंडपॉइंट प्रोटेक्शन मॉडेल्स
"""
import enum
from uuid import uuid4
from datetime import datetime
from sqlalchemy import String, Boolean, Enum, ForeignKey, Text, Integer, Float, DateTime, JSON, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base, TimestampMixin


class AntivirusProduct(str, enum.Enum):
    DEFENDER = "defender"
    SOPHOS = "sophos"
    SYMANTEC = "symantec"
    MCAFEE = "mcafee"
    TREND_MICRO = "trend_micro"
    KASPERSKY = "kaspersky"
    BITDEFENDER = "bitdefender"
    OTHER = "other"
    NONE = "none"


class AntivirusStatus(str, enum.Enum):
    HEALTHY = "healthy"
    OUTDATED = "outdated"
    DISABLED = "disabled"
    EXPIRED = "expired"
    ERROR = "error"
    UNKNOWN = "unknown"


class ScanStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class VulnerabilitySeverity(str, enum.Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class ComplianceStatus(str, enum.Enum):
    COMPLIANT = "compliant"
    NON_COMPLIANT = "non_compliant"
    UNKNOWN = "unknown"
    NOT_APPLICABLE = "not_applicable"


class SecurityScan(Base, TimestampMixin):
    __tablename__ = "security_scans"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    computer_id: Mapped[str] = mapped_column(String(36), ForeignKey("computers.id"), index=True, nullable=False)
    scan_type: Mapped[str] = mapped_column(String(50), nullable=False)  # full, quick, custom, vulnerability
    status: Mapped[ScanStatus] = mapped_column(Enum(ScanStatus), default=ScanStatus.PENDING, nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    threats_found: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    threats_resolved: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    scan_duration_seconds: Mapped[int] = mapped_column(Integer, nullable=True)
    error_message: Mapped[str] = mapped_column(Text, nullable=True)
    triggered_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)

    # Relationships
    computer = relationship("Computer", back_populates="security_scans")
    trigger_user = relationship("User", foreign_keys=[triggered_by])


class AntivirusInfo(Base, TimestampMixin):
    __tablename__ = "antivirus_info"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    computer_id: Mapped[str] = mapped_column(String(36), ForeignKey("computers.id"), unique=True, index=True, nullable=False)
    product: Mapped[AntivirusProduct] = mapped_column(Enum(AntivirusProduct), default=AntivirusProduct.NONE, nullable=False)
    product_version: Mapped[str] = mapped_column(String(50), nullable=True)
    engine_version: Mapped[str] = mapped_column(String(50), nullable=True)
    definition_version: Mapped[str] = mapped_column(String(50), nullable=True)
    definition_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[AntivirusStatus] = mapped_column(Enum(AntivirusStatus), default=AntivirusStatus.UNKNOWN, nullable=False)
    real_time_protection: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_scan: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    last_full_scan: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    next_scheduled_scan: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    exclusions: Mapped[list] = mapped_column(JSON, nullable=True)
    quarantine_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_update: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    update_status: Mapped[str] = mapped_column(String(50), nullable=True)

    # Relationships
    computer = relationship("Computer")


class Vulnerability(Base, TimestampMixin):
    __tablename__ = "vulnerabilities"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    computer_id: Mapped[str] = mapped_column(String(36), ForeignKey("computers.id"), index=True, nullable=False)
    cve_id: Mapped[str] = mapped_column(String(20), index=True, nullable=True)  # CVE-2024-XXXX
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    severity: Mapped[VulnerabilitySeverity] = mapped_column(Enum(VulnerabilitySeverity), nullable=False)
    cvss_score: Mapped[float] = mapped_column(Float, nullable=True)
    affected_software: Mapped[str] = mapped_column(String(200), nullable=True)
    affected_version: Mapped[str] = mapped_column(String(50), nullable=True)
    fixed_version: Mapped[str] = mapped_column(String(50), nullable=True)
    published_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    remediation: Mapped[str] = mapped_column(Text, nullable=True)
    reference_urls: Mapped[list] = mapped_column(JSON, nullable=True)
    is_patched: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    patched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    scan_id: Mapped[str] = mapped_column(String(36), ForeignKey("security_scans.id"), nullable=True)

    # Relationships
    computer = relationship("Computer", back_populates="vulnerabilities")
    scan = relationship("SecurityScan")


class ComplianceCheck(Base, TimestampMixin):
    __tablename__ = "compliance_checks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    computer_id: Mapped[str] = mapped_column(String(36), ForeignKey("computers.id"), index=True, nullable=False)
    check_name: Mapped[str] = mapped_column(String(200), index=True, nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)  # bitlocker, tpm, firewall, updates, usb, admin, etc.
    status: Mapped[ComplianceStatus] = mapped_column(Enum(ComplianceStatus), default=ComplianceStatus.UNKNOWN, nullable=False)
    expected_value: Mapped[str] = mapped_column(String(500), nullable=True)
    actual_value: Mapped[str] = mapped_column(String(500), nullable=True)
    remediation: Mapped[str] = mapped_column(Text, nullable=True)
    severity: Mapped[VulnerabilitySeverity] = mapped_column(Enum(VulnerabilitySeverity), default=VulnerabilitySeverity.MEDIUM, nullable=False)
    checked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    # Relationships
    computer = relationship("Computer", back_populates="compliance_checks")

    __table_args__ = (
        Index('ix_compliance_computer_category', 'computer_id', 'category'),
    )


class FirewallRule(Base, TimestampMixin):
    __tablename__ = "firewall_rules"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    computer_id: Mapped[str] = mapped_column(String(36), ForeignKey("computers.id"), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    direction: Mapped[str] = mapped_column(String(10), nullable=False)  # inbound, outbound
    action: Mapped[str] = mapped_column(String(10), nullable=False)  # allow, block
    protocol: Mapped[str] = mapped_column(String(20), nullable=True)
    local_port: Mapped[str] = mapped_column(String(50), nullable=True)
    remote_port: Mapped[str] = mapped_column(String(50), nullable=True)
    local_address: Mapped[str] = mapped_column(String(100), nullable=True)
    remote_address: Mapped[str] = mapped_column(String(100), nullable=True)
    program: Mapped[str] = mapped_column(String(500), nullable=True)
    service: Mapped[str] = mapped_column(String(100), nullable=True)
    profile: Mapped[str] = mapped_column(String(50), nullable=True)  # domain, private, public
    group: Mapped[str] = mapped_column(String(100), nullable=True)


class BitLockerInfo(Base, TimestampMixin):
    __tablename__ = "bitlocker_info"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    computer_id: Mapped[str] = mapped_column(String(36), ForeignKey("computers.id"), unique=True, index=True, nullable=False)
    drive_letter: Mapped[str] = mapped_column(String(2), nullable=False)
    volume_label: Mapped[str] = mapped_column(String(100), nullable=True)
    protection_status: Mapped[str] = mapped_column(String(50), nullable=False)  # On, Off, Unknown
    encryption_method: Mapped[str] = mapped_column(String(50), nullable=True)  # AES_128, AES_256, XTS_AES_128, XTS_AES_256
    encryption_percentage: Mapped[float] = mapped_column(Float, nullable=True)
    key_protector_type: Mapped[str] = mapped_column(String(50), nullable=True)  # TPM, Password, RecoveryKey, etc.
    recovery_key_backed_up: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    auto_unlock: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    lock_status: Mapped[str] = mapped_column(String(50), nullable=True)  # Locked, Unlocked
    size_gb: Mapped[float] = mapped_column(Float, nullable=True)
    free_space_gb: Mapped[float] = mapped_column(Float, nullable=True)


class USBDevice(Base, TimestampMixin):
    __tablename__ = "usb_devices"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    computer_id: Mapped[str] = mapped_column(String(36), ForeignKey("computers.id"), index=True, nullable=False)
    device_id: Mapped[str] = mapped_column(String(200), nullable=False)  # Hardware ID
    vendor_id: Mapped[str] = mapped_column(String(10), nullable=True)
    product_id: Mapped[str] = mapped_column(String(10), nullable=True)
    manufacturer: Mapped[str] = mapped_column(String(200), nullable=True)
    description: Mapped[str] = mapped_column(String(200), nullable=True)
    class_guid: Mapped[str] = mapped_column(String(50), nullable=True)
    first_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_authorized: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    serial_number: Mapped[str] = mapped_column(String(100), nullable=True)


class LocalAdmin(Base, TimestampMixin):
    __tablename__ = "local_admins"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    computer_id: Mapped[str] = mapped_column(String(36), ForeignKey("computers.id"), index=True, nullable=False)
    username: Mapped[str] = mapped_column(String(100), nullable=False)
    sid: Mapped[str] = mapped_column(String(100), nullable=True)
    is_domain_user: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    domain: Mapped[str] = mapped_column(String(100), nullable=True)
    last_logon: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    is_builtin: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    __table_args__ = (
        Index('ix_local_admin_computer_user', 'computer_id', 'username'),
    )


class SuspiciousProcess(Base, TimestampMixin):
    __tablename__ = "suspicious_processes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    computer_id: Mapped[str] = mapped_column(String(36), ForeignKey("computers.id"), index=True, nullable=False)
    process_name: Mapped[str] = mapped_column(String(200), nullable=False)
    process_path: Mapped[str] = mapped_column(String(500), nullable=True)
    pid: Mapped[int] = mapped_column(Integer, nullable=True)
    parent_pid: Mapped[int] = mapped_column(Integer, nullable=True)
    command_line: Mapped[str] = mapped_column(Text, nullable=True)
    user: Mapped[str] = mapped_column(String(100), nullable=True)
    cpu_percent: Mapped[float] = mapped_column(Float, nullable=True)
    memory_mb: Mapped[float] = mapped_column(Float, nullable=True)
    detection_reason: Mapped[str] = mapped_column(Text, nullable=True)  # Why flagged
    severity: Mapped[VulnerabilitySeverity] = mapped_column(Enum(VulnerabilitySeverity), default=VulnerabilitySeverity.MEDIUM, nullable=False)
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_resolved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    resolved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)


class FailedLogin(Base, TimestampMixin):
    __tablename__ = "failed_logins"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    computer_id: Mapped[str] = mapped_column(String(36), ForeignKey("computers.id"), index=True, nullable=False)
    username: Mapped[str] = mapped_column(String(100), nullable=False)
    domain: Mapped[str] = mapped_column(String(100), nullable=True)
    logon_type: Mapped[str] = mapped_column(String(50), nullable=True)  # Interactive, Network, Service, etc.
    failure_reason: Mapped[str] = mapped_column(String(200), nullable=True)
    source_ip: Mapped[str] = mapped_column(String(45), nullable=True)
    workstation: Mapped[str] = mapped_column(String(100), nullable=True)
    attempted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)

    __table_args__ = (
        Index('ix_failed_login_computer_time', 'computer_id', 'attempted_at'),
    )