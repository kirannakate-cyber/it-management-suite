"""
Computer and Inventory models
कंप्यूटर आणि इन्व्हेंटरी मॉडेल्स
"""
import enum
from uuid import uuid4
from datetime import datetime
from sqlalchemy import String, Boolean, Enum, ForeignKey, Text, Integer, Float, DateTime, Index, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base, TimestampMixin


class ComputerStatus(str, enum.Enum):
    ONLINE = "online"
    OFFLINE = "offline"
    UNKNOWN = "unknown"
    MAINTENANCE = "maintenance"


class OperatingSystem(str, enum.Enum):
    WINDOWS_10 = "windows_10"
    WINDOWS_11 = "windows_11"
    WINDOWS_SERVER_2016 = "windows_server_2016"
    WINDOWS_SERVER_2019 = "windows_server_2019"
    WINDOWS_SERVER_2022 = "windows_server_2022"
    LINUX = "linux"
    MACOS = "macos"
    OTHER = "other"


class Computer(Base, TimestampMixin):
    __tablename__ = "computers"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    hostname: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    fqdn: Mapped[str] = mapped_column(String(255), nullable=True)
    ip_address: Mapped[str] = mapped_column(String(45), index=True, nullable=True)  # IPv4 or IPv6
    mac_address: Mapped[str] = mapped_column(String(17), index=True, nullable=True)
    status: Mapped[ComputerStatus] = mapped_column(Enum(ComputerStatus), default=ComputerStatus.UNKNOWN, nullable=False)
    os: Mapped[OperatingSystem] = mapped_column(Enum(OperatingSystem), nullable=True)
    os_version: Mapped[str] = mapped_column(String(50), nullable=True)
    os_build: Mapped[str] = mapped_column(String(50), nullable=True)
    domain: Mapped[str] = mapped_column(String(100), nullable=True)
    workgroup: Mapped[str] = mapped_column(String(100), nullable=True)
    last_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    last_boot: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    agent_version: Mapped[str] = mapped_column(String(20), nullable=True)
    agent_status: Mapped[str] = mapped_column(String(20), nullable=True)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    site_id: Mapped[str] = mapped_column(String(36), ForeignKey("sites.id"), nullable=True)
    group_id: Mapped[str] = mapped_column(String(36), ForeignKey("computer_groups.id"), nullable=True)

    # Warranty
    warranty_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    warranty_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    warranty_vendor: Mapped[str] = mapped_column(String(100), nullable=True)

    # Relationships
    site = relationship("Site", back_populates="computers")
    group = relationship("ComputerGroup", back_populates="computers")
    hardware = relationship("HardwareInfo", back_populates="computer", uselist=False, cascade="all, delete-orphan")
    software = relationship("SoftwareInfo", back_populates="computer", cascade="all, delete-orphan")
    monitoring = relationship("MonitoringMetric", back_populates="computer", cascade="all, delete-orphan")
    deployments = relationship("DeploymentTask", back_populates="computer", cascade="all, delete-orphan")
    ad_computer = relationship("ADComputer", back_populates="computer", uselist=False)
    security_scans = relationship("SecurityScan", back_populates="computer", cascade="all, delete-orphan")
    vulnerabilities = relationship("Vulnerability", back_populates="computer", cascade="all, delete-orphan")
    compliance_checks = relationship("ComplianceCheck", back_populates="computer", cascade="all, delete-orphan")
    patch_status = relationship("PatchStatus", back_populates="computer", cascade="all, delete-orphan")
    assets = relationship("Asset", back_populates="computer", cascade="all, delete-orphan")
    tickets = relationship("Ticket", back_populates="computer", cascade="all, delete-orphan")
    change_logs = relationship("ChangeLog", back_populates="computer", cascade="all, delete-orphan")


class ComputerGroup(Base, TimestampMixin):
    __tablename__ = "computer_groups"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    is_dynamic: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    dynamic_query: Mapped[str] = mapped_column(Text, nullable=True)  # JSON query for dynamic grouping
    parent_id: Mapped[str] = mapped_column(String(36), ForeignKey("computer_groups.id"), nullable=True)
    site_id: Mapped[str] = mapped_column(String(36), ForeignKey("sites.id"), nullable=True)

    # Relationships
    computers = relationship("Computer", back_populates="group")
    parent = relationship("ComputerGroup", remote_side=[id], back_populates="children")
    children = relationship("ComputerGroup", back_populates="parent")
    site = relationship("Site", back_populates="groups")


class HardwareInfo(Base, TimestampMixin):
    __tablename__ = "hardware_info"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    computer_id: Mapped[str] = mapped_column(String(36), ForeignKey("computers.id"), unique=True, nullable=False)

    # CPU
    cpu_name: Mapped[str] = mapped_column(String(200), nullable=True)
    cpu_cores: Mapped[int] = mapped_column(Integer, nullable=True)
    cpu_threads: Mapped[int] = mapped_column(Integer, nullable=True)
    cpu_max_clock: Mapped[float] = mapped_column(Float, nullable=True)
    cpu_architecture: Mapped[str] = mapped_column(String(20), nullable=True)

    # Memory
    total_ram_gb: Mapped[float] = mapped_column(Float, nullable=True)
    ram_slots: Mapped[int] = mapped_column(Integer, nullable=True)
    ram_type: Mapped[str] = mapped_column(String(20), nullable=True)  # DDR4, DDR5, etc.
    ram_speed: Mapped[int] = mapped_column(Integer, nullable=True)

    # Motherboard
    motherboard_manufacturer: Mapped[str] = mapped_column(String(100), nullable=True)
    motherboard_model: Mapped[str] = mapped_column(String(100), nullable=True)
    motherboard_serial: Mapped[str] = mapped_column(String(100), nullable=True)
    bios_version: Mapped[str] = mapped_column(String(50), nullable=True)
    bios_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    bios_vendor: Mapped[str] = mapped_column(String(100), nullable=True)

    # TPM
    tpm_version: Mapped[str] = mapped_column(String(20), nullable=True)
    tpm_manufacturer: Mapped[str] = mapped_column(String(100), nullable=True)

    # Disk
    disk_info: Mapped[dict] = mapped_column(JSON, nullable=True)  # List of disks with details

    # GPU
    gpu_info: Mapped[dict] = mapped_column(JSON, nullable=True)

    # Monitors
    monitor_info: Mapped[dict] = mapped_column(JSON, nullable=True)

    # Printers
    printer_info: Mapped[dict] = mapped_column(JSON, nullable=True)

    # USB History
    usb_history: Mapped[dict] = mapped_column(JSON, nullable=True)

    # Battery (for laptops)
    battery_info: Mapped[dict] = mapped_column(JSON, nullable=True)

    # Chassis
    chassis_type: Mapped[str] = mapped_column(String(50), nullable=True)
    chassis_serial: Mapped[str] = mapped_column(String(100), nullable=True)
    manufacturer: Mapped[str] = mapped_column(String(100), nullable=True)
    model: Mapped[str] = mapped_column(String(100), nullable=True)

    # Relationships
    computer = relationship("Computer", back_populates="hardware")


class SoftwareInfo(Base, TimestampMixin):
    __tablename__ = "software_info"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    computer_id: Mapped[str] = mapped_column(String(36), ForeignKey("computers.id"), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), index=True, nullable=False)
    version: Mapped[str] = mapped_column(String(50), nullable=True)
    publisher: Mapped[str] = mapped_column(String(200), nullable=True)
    install_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    install_location: Mapped[str] = mapped_column(String(500), nullable=True)
    uninstall_string: Mapped[str] = mapped_column(String(500), nullable=True)
    size_mb: Mapped[int] = mapped_column(Integer, nullable=True)
    is_system: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_update: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    architecture: Mapped[str] = mapped_column(String(20), nullable=True)  # x86, x64, arm64

    # Relationships
    computer = relationship("Computer", back_populates="software")

    __table_args__ = (
        Index('ix_software_computer_name', 'computer_id', 'name'),
    )