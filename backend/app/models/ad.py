"""
Active Directory models
एक्टिव्ह डायरेक्टरी मॉडेल्स
"""
import enum
from uuid import uuid4
from datetime import datetime
from sqlalchemy import String, Boolean, Enum, ForeignKey, Text, Integer, DateTime, JSON, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base, TimestampMixin


class ADObjectType(str, enum.Enum):
    USER = "user"
    COMPUTER = "computer"
    GROUP = "group"
    OU = "ou"
    GPO = "gpo"


class ADUser(Base, TimestampMixin):
    __tablename__ = "ad_users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    object_guid: Mapped[str] = mapped_column(String(36), unique=True, index=True, nullable=False)
    sam_account_name: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    user_principal_name: Mapped[str] = mapped_column(String(200), index=True, nullable=True)
    display_name: Mapped[str] = mapped_column(String(200), nullable=True)
    given_name: Mapped[str] = mapped_column(String(100), nullable=True)
    surname: Mapped[str] = mapped_column(String(100), nullable=True)
    email: Mapped[str] = mapped_column(String(200), index=True, nullable=True)
    department: Mapped[str] = mapped_column(String(100), nullable=True)
    title: Mapped[str] = mapped_column(String(100), nullable=True)
    company: Mapped[str] = mapped_column(String(100), nullable=True)
    manager_dn: Mapped[str] = mapped_column(String(500), nullable=True)
    distinguished_name: Mapped[str] = mapped_column(String(500), index=True, nullable=False)
    ou_dn: Mapped[str] = mapped_column(String(500), index=True, nullable=True)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_locked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    password_last_set: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    password_expires: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    last_logon: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    last_logon_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    account_expires: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    bad_pwd_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    logon_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    member_of: Mapped[list] = mapped_column(JSON, nullable=True)  # List of group DNs
    description: Mapped[str] = mapped_column(Text, nullable=True)
    employee_id: Mapped[str] = mapped_column(String(50), nullable=True)
    employee_type: Mapped[str] = mapped_column(String(50), nullable=True)
    office: Mapped[str] = mapped_column(String(100), nullable=True)
    phone: Mapped[str] = mapped_column(String(50), nullable=True)
    mobile: Mapped[str] = mapped_column(String(50), nullable=True)
    street_address: Mapped[str] = mapped_column(String(200), nullable=True)
    city: Mapped[str] = mapped_column(String(100), nullable=True)
    state: Mapped[str] = mapped_column(String(100), nullable=True)
    postal_code: Mapped[str] = mapped_column(String(20), nullable=True)
    country: Mapped[str] = mapped_column(String(100), nullable=True)
    last_sync: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    __table_args__ = (
        Index('ix_ad_user_ou_enabled', 'ou_dn', 'is_enabled'),
    )


class ADComputer(Base, TimestampMixin):
    __tablename__ = "ad_computers"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    object_guid: Mapped[str] = mapped_column(String(36), unique=True, index=True, nullable=False)
    sam_account_name: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    dns_host_name: Mapped[str] = mapped_column(String(200), nullable=True)
    distinguished_name: Mapped[str] = mapped_column(String(500), index=True, nullable=False)
    ou_dn: Mapped[str] = mapped_column(String(500), index=True, nullable=True)
    operating_system: Mapped[str] = mapped_column(String(200), nullable=True)
    operating_system_version: Mapped[str] = mapped_column(String(100), nullable=True)
    operating_system_service_pack: Mapped[str] = mapped_column(String(100), nullable=True)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_logon: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    last_logon_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    password_last_set: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    managed_by: Mapped[str] = mapped_column(String(500), nullable=True)
    member_of: Mapped[list] = mapped_column(JSON, nullable=True)
    computer_id: Mapped[str] = mapped_column(String(36), ForeignKey("computers.id"), unique=True, nullable=True)
    last_sync: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    # Relationships
    computer = relationship("Computer", back_populates="ad_computer")


class ADGroup(Base, TimestampMixin):
    __tablename__ = "ad_groups"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    object_guid: Mapped[str] = mapped_column(String(36), unique=True, index=True, nullable=False)
    sam_account_name: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    distinguished_name: Mapped[str] = mapped_column(String(500), index=True, nullable=False)
    group_type: Mapped[str] = mapped_column(String(50), nullable=True)  # Security, Distribution
    group_scope: Mapped[str] = mapped_column(String(50), nullable=True)  # Global, Domain Local, Universal
    description: Mapped[str] = mapped_column(Text, nullable=True)
    managed_by: Mapped[str] = mapped_column(String(500), nullable=True)
    members: Mapped[list] = mapped_column(JSON, nullable=True)  # List of member DNs
    member_of: Mapped[list] = mapped_column(JSON, nullable=True)  # Nested groups
    last_sync: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class ADOU(Base, TimestampMixin):
    __tablename__ = "ad_ous"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    object_guid: Mapped[str] = mapped_column(String(36), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    distinguished_name: Mapped[str] = mapped_column(String(500), unique=True, index=True, nullable=False)
    parent_dn: Mapped[str] = mapped_column(String(500), index=True, nullable=True)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    gpo_links: Mapped[list] = mapped_column(JSON, nullable=True)  # Linked GPOs
    blocked_inheritance: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    last_sync: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class GPO(Base, TimestampMixin):
    __tablename__ = "gpos"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    object_guid: Mapped[str] = mapped_column(String(36), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    display_name: Mapped[str] = mapped_column(String(200), nullable=True)
    distinguished_name: Mapped[str] = mapped_column(String(500), index=True, nullable=False)
    creation_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    modification_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    user_version: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    computer_version: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    gpo_status: Mapped[str] = mapped_column(String(50), nullable=True)  # Enabled, Disabled, etc.
    description: Mapped[str] = mapped_column(Text, nullable=True)
    linked_ous: Mapped[list] = mapped_column(JSON, nullable=True)
    last_sync: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class DomainController(Base, TimestampMixin):
    __tablename__ = "domain_controllers"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    dns_name: Mapped[str] = mapped_column(String(200), nullable=False)
    ip_address: Mapped[str] = mapped_column(String(45), nullable=False)
    site_name: Mapped[str] = mapped_column(String(100), nullable=True)
    is_gc: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)  # Global Catalog
    is_pdc: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)  # PDC Emulator
    is_rid: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)  # RID Master
    is_infrastructure: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_schema: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)  # Schema Master
    is_domain_naming: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)  # Domain Naming Master
    os_version: Mapped[str] = mapped_column(String(100), nullable=True)
    last_replication: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    replication_status: Mapped[str] = mapped_column(String(50), nullable=True)
    cpu_usage: Mapped[float] = mapped_column(nullable=True)
    memory_usage: Mapped[float] = mapped_column(nullable=True)
    disk_free_gb: Mapped[float] = mapped_column(nullable=True)
    last_check: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class DNSZone(Base, TimestampMixin):
    __tablename__ = "dns_zones"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(200), unique=True, nullable=False)
    zone_type: Mapped[str] = mapped_column(String(50), nullable=True)  # Primary, Secondary, Stub, Forward
    is_ad_integrated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_reverse: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    master_servers: Mapped[list] = mapped_column(JSON, nullable=True)
    last_sync: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class DNSRecord(Base, TimestampMixin):
    __tablename__ = "dns_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    zone_id: Mapped[str] = mapped_column(String(36), ForeignKey("dns_zones.id"), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(200), index=True, nullable=False)
    record_type: Mapped[str] = mapped_column(String(10), nullable=False)  # A, AAAA, CNAME, MX, PTR, etc.
    value: Mapped[str] = mapped_column(String(500), nullable=False)
    ttl: Mapped[int] = mapped_column(Integer, default=3600, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    is_static: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    zone = relationship("DNSZone")