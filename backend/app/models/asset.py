"""
Asset and License Management models
एसेट आणि लायसन्स मॅनेजमेंट मॉडेल्स
"""
import enum
from uuid import uuid4
from datetime import datetime
from sqlalchemy import String, Boolean, Enum, ForeignKey, Text, Integer, Float, DateTime, JSON, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base, TimestampMixin


class AssetType(str, enum.Enum):
    COMPUTER = "computer"
    LAPTOP = "laptop"
    SERVER = "server"
    MONITOR = "monitor"
    PRINTER = "printer"
    NETWORK_DEVICE = "network_device"
    MOBILE = "mobile"
    TABLET = "tablet"
    PERIPHERAL = "peripheral"
    SOFTWARE = "software"
    LICENSE = "license"
    OTHER = "other"


class AssetStatus(str, enum.Enum):
    ACTIVE = "active"
    IN_STORAGE = "in_storage"
    DEPLOYED = "deployed"
    MAINTENANCE = "maintenance"
    RETIRED = "retired"
    DISPOSED = "disposed"
    LOST = "lost"
    STOLEN = "stolen"


class LifecycleStage(str, enum.Enum):
    PLANNING = "planning"
    PROCUREMENT = "procurement"
    RECEIVING = "receiving"
    DEPLOYMENT = "deployment"
    OPERATION = "operation"
    MAINTENANCE = "maintenance"
    RETIREMENT = "retirement"
    DISPOSAL = "disposal"


class Asset(Base, TimestampMixin):
    __tablename__ = "assets"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    asset_tag: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    serial_number: Mapped[str] = mapped_column(String(100), index=True, nullable=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    asset_type: Mapped[AssetType] = mapped_column(Enum(AssetType), index=True, nullable=False)
    status: Mapped[AssetStatus] = mapped_column(Enum(AssetStatus), default=AssetStatus.IN_STORAGE, index=True, nullable=False)
    lifecycle_stage: Mapped[LifecycleStage] = mapped_column(Enum(LifecycleStage), default=LifecycleStage.PROCUREMENT, nullable=False)

    # Hardware details
    manufacturer: Mapped[str] = mapped_column(String(100), nullable=True)
    model: Mapped[str] = mapped_column(String(100), nullable=True)
    part_number: Mapped[str] = mapped_column(String(100), nullable=True)
    specifications: Mapped[dict] = mapped_column(JSON, nullable=True)

    # Assignment
    assigned_to_user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    assigned_to_computer_id: Mapped[str] = mapped_column(String(36), ForeignKey("computers.id"), nullable=True)
    site_id: Mapped[str] = mapped_column(String(36), ForeignKey("sites.id"), nullable=True)
    location: Mapped[str] = mapped_column(String(200), nullable=True)  # Room, rack, desk, etc.

    # Financial
    purchase_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    purchase_cost: Mapped[float] = mapped_column(Float, nullable=True)
    purchase_order: Mapped[str] = mapped_column(String(100), nullable=True)
    vendor: Mapped[str] = mapped_column(String(200), nullable=True)
    warranty_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    warranty_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    warranty_vendor: Mapped[str] = mapped_column(String(200), nullable=True)
    depreciation_method: Mapped[str] = mapped_column(String(50), nullable=True)  # straight_line, declining_balance
    useful_life_years: Mapped[int] = mapped_column(Integer, nullable=True)
    current_value: Mapped[float] = mapped_column(Float, nullable=True)

    # Dates
    deployed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    retired_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    disposed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    disposal_method: Mapped[str] = mapped_column(String(100), nullable=True)  # recycle, donate, sell, destroy
    disposal_certificate: Mapped[str] = mapped_column(String(500), nullable=True)

    # Relationships
    assigned_user = relationship("User", foreign_keys=[assigned_to_user_id])
    assigned_computer = relationship("Computer", foreign_keys=[assigned_to_computer_id], back_populates="assets")
    site = relationship("Site")
    lifecycles = relationship("AssetLifecycle", back_populates="asset", cascade="all, delete-orphan")
    licenses = relationship("SoftwareLicense", back_populates="asset", cascade="all, delete-orphan")
    maintenance_records = relationship("MaintenanceRecord", back_populates="asset", cascade="all, delete-orphan")


class AssetLifecycle(Base, TimestampMixin):
    __tablename__ = "asset_lifecycles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    asset_id: Mapped[str] = mapped_column(String(36), ForeignKey("assets.id"), index=True, nullable=False)
    stage: Mapped[LifecycleStage] = mapped_column(Enum(LifecycleStage), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    performed_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    cost: Mapped[float] = mapped_column(Float, nullable=True)
    notes: Mapped[str] = mapped_column(Text, nullable=True)
    documents: Mapped[list] = mapped_column(JSON, nullable=True)  # Receipts, certificates, etc.

    # Relationships
    asset = relationship("Asset", back_populates="lifecycles")
    performer = relationship("User", foreign_keys=[performed_by])


class SoftwareLicense(Base, TimestampMixin):
    __tablename__ = "software_licenses"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(200), index=True, nullable=False)
    version: Mapped[str] = mapped_column(String(50), nullable=True)
    vendor: Mapped[str] = mapped_column(String(200), nullable=True)
    license_type: Mapped[str] = mapped_column(String(50), nullable=False)  # perpetual, subscription, volume, oem, saas
    license_key: Mapped[str] = mapped_column(String(500), nullable=True)
    total_seats: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    used_seats: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    available_seats: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    # Dates
    purchase_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    expiry_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    renewal_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    auto_renew: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Financial
    unit_cost: Mapped[float] = mapped_column(Float, nullable=True)
    total_cost: Mapped[float] = mapped_column(Float, nullable=True)
    currency: Mapped[str] = mapped_column(String(3), default="USD", nullable=False)

    # Assignment
    assigned_to_user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    assigned_to_computer_id: Mapped[str] = mapped_column(String(36), ForeignKey("computers.id"), nullable=True)
    asset_id: Mapped[str] = mapped_column(String(36), ForeignKey("assets.id"), nullable=True)

    # Compliance
    is_compliant: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_audit: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    audit_notes: Mapped[str] = mapped_column(Text, nullable=True)

    # Relationships
    assigned_user = relationship("User", foreign_keys=[assigned_to_user_id])
    assigned_computer = relationship("Computer", foreign_keys=[assigned_to_computer_id])
    asset = relationship("Asset", back_populates="licenses")


class MaintenanceRecord(Base, TimestampMixin):
    __tablename__ = "maintenance_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    asset_id: Mapped[str] = mapped_column(String(36), ForeignKey("assets.id"), index=True, nullable=False)
    maintenance_type: Mapped[str] = mapped_column(String(50), nullable=False)  # preventive, corrective, upgrade, inspection
    description: Mapped[str] = mapped_column(Text, nullable=False)
    performed_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    vendor: Mapped[str] = mapped_column(String(200), nullable=True)
    cost: Mapped[float] = mapped_column(Float, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    next_maintenance_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    parts_replaced: Mapped[list] = mapped_column(JSON, nullable=True)
    documents: Mapped[list] = mapped_column(JSON, nullable=True)
    notes: Mapped[str] = mapped_column(Text, nullable=True)

    # Relationships
    asset = relationship("Asset", back_populates="maintenance_records")
    performer = relationship("User", foreign_keys=[performed_by])