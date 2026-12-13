"""
Network Monitoring models
नेटवर्क मॉनिटरिंग मॉडेल्स
"""
import enum
from uuid import uuid4
from datetime import datetime
from sqlalchemy import String, Boolean, Enum, ForeignKey, Text, Integer, Float, DateTime, JSON, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base, TimestampMixin


class DeviceType(str, enum.Enum):
    SWITCH = "switch"
    ROUTER = "router"
    FIREWALL = "firewall"
    ACCESS_POINT = "access_point"
    PRINTER = "printer"
    SERVER = "server"
    UPS = "ups"
    NAS = "nas"
    CAMERA = "camera"
    PHONE = "phone"
    OTHER = "other"


class DeviceStatus(str, enum.Enum):
    UP = "up"
    DOWN = "down"
    DEGRADED = "degraded"
    UNKNOWN = "unknown"
    MAINTENANCE = "maintenance"


class SNMPVersion(str, enum.Enum):
    V1 = "1"
    V2C = "2c"
    V3 = "3"


class NetworkDevice(Base, TimestampMixin):
    __tablename__ = "network_devices"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    ip_address: Mapped[str] = mapped_column(String(45), unique=True, index=True, nullable=False)
    device_type: Mapped[DeviceType] = mapped_column(Enum(DeviceType), index=True, nullable=False)
    status: Mapped[DeviceStatus] = mapped_column(Enum(DeviceStatus), default=DeviceStatus.UNKNOWN, index=True, nullable=False)
    manufacturer: Mapped[str] = mapped_column(String(100), nullable=True)
    model: Mapped[str] = mapped_column(String(100), nullable=True)
    serial_number: Mapped[str] = mapped_column(String(100), nullable=True)
    firmware_version: Mapped[str] = mapped_column(String(50), nullable=True)
    os_version: Mapped[str] = mapped_column(String(100), nullable=True)
    site_id: Mapped[str] = mapped_column(String(36), ForeignKey("sites.id"), nullable=True)
    location: Mapped[str] = mapped_column(String(200), nullable=True)  # Rack, room, floor
    description: Mapped[str] = mapped_column(Text, nullable=True)

    # SNMP
    snmp_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    snmp_version: Mapped[SNMPVersion] = mapped_column(Enum(SNMPVersion), default=SNMPVersion.V2C, nullable=False)
    snmp_community: Mapped[str] = mapped_column(String(100), nullable=True)  # v1/v2c
    snmp_v3_username: Mapped[str] = mapped_column(String(100), nullable=True)  # v3
    snmp_v3_auth_protocol: Mapped[str] = mapped_column(String(20), nullable=True)  # MD5, SHA
    snmp_v3_auth_password: Mapped[str] = mapped_column(String(200), nullable=True)
    snmp_v3_priv_protocol: Mapped[str] = mapped_column(String(20), nullable=True)  # DES, AES
    snmp_v3_priv_password: Mapped[str] = mapped_column(String(200), nullable=True)
    snmp_port: Mapped[int] = mapped_column(Integer, default=161, nullable=False)

    # Monitoring
    ping_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    snmp_monitoring_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    check_interval: Mapped[int] = mapped_column(Integer, default=300, nullable=False)  # seconds
    last_ping: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    last_snmp_poll: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    uptime_seconds: Mapped[int] = mapped_column(Integer, nullable=True)

    # Relationships
    site = relationship("Site", back_populates="network_devices")
    interfaces = relationship("NetworkInterface", back_populates="device", cascade="all, delete-orphan")
    snmp_monitors = relationship("SNMPMonitor", back_populates="device", cascade="all, delete-orphan")
    topology_nodes = relationship("NetworkTopologyNode", back_populates="device", cascade="all, delete-orphan")


class NetworkInterface(Base, TimestampMixin):
    __tablename__ = "network_interfaces"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    device_id: Mapped[str] = mapped_column(String(36), ForeignKey("network_devices.id"), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)  # Interface name (e.g., GigabitEthernet0/1)
    description: Mapped[str] = mapped_column(String(200), nullable=True)
    alias: Mapped[str] = mapped_column(String(100), nullable=True)
    if_index: Mapped[int] = mapped_column(Integer, nullable=True)  # SNMP ifIndex
    mac_address: Mapped[str] = mapped_column(String(17), nullable=True)
    ip_address: Mapped[str] = mapped_column(String(45), nullable=True)
    subnet_mask: Mapped[str] = mapped_column(String(45), nullable=True)
    speed: Mapped[int] = mapped_column(Integer, nullable=True)  # bits per second
    mtu: Mapped[int] = mapped_column(Integer, nullable=True)
    type: Mapped[str] = mapped_column(String(50), nullable=True)  # ethernet, wireless, loopback, etc.
    status: Mapped[str] = mapped_column(String(20), nullable=True)  # up, down, admin_down
    admin_status: Mapped[str] = mapped_column(String(20), nullable=True)
    vlan_id: Mapped[int] = mapped_column(Integer, nullable=True)
    vlan_name: Mapped[str] = mapped_column(String(100), nullable=True)

    # Traffic stats
    in_octets: Mapped[int] = mapped_column(Integer, nullable=True)
    out_octets: Mapped[int] = mapped_column(Integer, nullable=True)
    in_errors: Mapped[int] = mapped_column(Integer, nullable=True)
    out_errors: Mapped[int] = mapped_column(Integer, nullable=True)
    in_discards: Mapped[int] = mapped_column(Integer, nullable=True)
    out_discards: Mapped[int] = mapped_column(Integer, nullable=True)
    last_poll: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    device = relationship("NetworkDevice", back_populates="interfaces")
    metrics = relationship("InterfaceMetric", back_populates="interface", cascade="all, delete-orphan")

    __table_args__ = (
        Index('ix_interface_device_name', 'device_id', 'name'),
    )


class InterfaceMetric(Base, TimestampMixin):
    __tablename__ = "interface_metrics"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    interface_id: Mapped[str] = mapped_column(String(36), ForeignKey("network_interfaces.id"), index=True, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
    in_octets: Mapped[int] = mapped_column(Integer, nullable=True)
    out_octets: Mapped[int] = mapped_column(Integer, nullable=True)
    in_packets: Mapped[int] = mapped_column(Integer, nullable=True)
    out_packets: Mapped[int] = mapped_column(Integer, nullable=True)
    in_errors: Mapped[int] = mapped_column(Integer, nullable=True)
    out_errors: Mapped[int] = mapped_column(Integer, nullable=True)
    in_discards: Mapped[int] = mapped_column(Integer, nullable=True)
    out_discards: Mapped[int] = mapped_column(Integer, nullable=True)
    in_broadcast: Mapped[int] = mapped_column(Integer, nullable=True)
    out_broadcast: Mapped[int] = mapped_column(Integer, nullable=True)
    utilization_in: Mapped[float] = mapped_column(Float, nullable=True)  # Percentage
    utilization_out: Mapped[float] = mapped_column(Float, nullable=True)

    interface = relationship("NetworkInterface", back_populates="metrics")

    __table_args__ = (
        Index('ix_interface_metric_interface_time', 'interface_id', 'timestamp'),
    )


class SNMPMonitor(Base, TimestampMixin):
    __tablename__ = "snmp_monitors"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    device_id: Mapped[str] = mapped_column(String(36), ForeignKey("network_devices.id"), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    oid: Mapped[str] = mapped_column(String(200), nullable=False)  # SNMP OID
    data_type: Mapped[str] = mapped_column(String(20), default="gauge", nullable=False)  # gauge, counter, counter64
    unit: Mapped[str] = mapped_column(String(20), nullable=True)
    warning_threshold: Mapped[float] = mapped_column(Float, nullable=True)
    critical_threshold: Mapped[float] = mapped_column(Float, nullable=True)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_value: Mapped[float] = mapped_column(Float, nullable=True)
    last_poll: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)

    device = relationship("NetworkDevice", back_populates="snmp_monitors")


class NetworkTopology(Base, TimestampMixin):
    __tablename__ = "network_topologies"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    site_id: Mapped[str] = mapped_column(String(36), ForeignKey("sites.id"), nullable=True)
    layout_data: Mapped[dict] = mapped_column(JSON, nullable=True)  # Node positions, connections
    auto_discovered: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    last_discovery: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)

    site = relationship("Site")
    nodes = relationship("NetworkTopologyNode", back_populates="topology", cascade="all, delete-orphan")
    links = relationship("NetworkTopologyLink", back_populates="topology", cascade="all, delete-orphan")


class NetworkTopologyNode(Base, TimestampMixin):
    __tablename__ = "network_topology_nodes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    topology_id: Mapped[str] = mapped_column(String(36), ForeignKey("network_topologies.id"), index=True, nullable=False)
    device_id: Mapped[str] = mapped_column(String(36), ForeignKey("network_devices.id"), nullable=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    node_type: Mapped[str] = mapped_column(String(50), nullable=False)  # device, cloud, subnet, group
    x_position: Mapped[float] = mapped_column(Float, default=0, nullable=False)
    y_position: Mapped[float] = mapped_column(Float, default=0, nullable=False)
    properties: Mapped[dict] = mapped_column(JSON, nullable=True)  # Custom properties

    topology = relationship("NetworkTopology", back_populates="nodes")
    device = relationship("NetworkDevice", back_populates="topology_nodes")


class NetworkTopologyLink(Base, TimestampMixin):
    __tablename__ = "network_topology_links"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    topology_id: Mapped[str] = mapped_column(String(36), ForeignKey("network_topologies.id"), index=True, nullable=False)
    source_node_id: Mapped[str] = mapped_column(String(36), ForeignKey("network_topology_nodes.id"), nullable=False)
    target_node_id: Mapped[str] = mapped_column(String(36), ForeignKey("network_topology_nodes.id"), nullable=False)
    source_interface: Mapped[str] = mapped_column(String(100), nullable=True)
    target_interface: Mapped[str] = mapped_column(String(100), nullable=True)
    link_type: Mapped[str] = mapped_column(String(20), default="ethernet", nullable=False)  # ethernet, fiber, wireless, vpn
    bandwidth: Mapped[int] = mapped_column(Integer, nullable=True)  # bps
    status: Mapped[str] = mapped_column(String(20), default="up", nullable=False)
    properties: Mapped[dict] = mapped_column(JSON, nullable=True)

    topology = relationship("NetworkTopology", back_populates="links")
    source_node = relationship("NetworkTopologyNode", foreign_keys=[source_node_id])
    target_node = relationship("NetworkTopologyNode", foreign_keys=[target_node_id])


class IPRange(Base, TimestampMixin):
    __tablename__ = "ip_ranges"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    network: Mapped[str] = mapped_column(String(50), nullable=False)  # CIDR notation
    start_ip: Mapped[str] = mapped_column(String(45), nullable=False)
    end_ip: Mapped[str] = mapped_column(String(45), nullable=False)
    vlan_id: Mapped[int] = mapped_column(Integer, nullable=True)
    site_id: Mapped[str] = mapped_column(String(36), ForeignKey("sites.id"), nullable=True)
    gateway: Mapped[str] = mapped_column(String(45), nullable=True)
    dns_servers: Mapped[list] = mapped_column(JSON, nullable=True)
    dhcp_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    is_discovered: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    site = relationship("Site")
    discovered_devices = relationship("DiscoveredDevice", back_populates="ip_range")


class DiscoveredDevice(Base, TimestampMixin):
    __tablename__ = "discovered_devices"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    ip_range_id: Mapped[str] = mapped_column(String(36), ForeignKey("ip_ranges.id"), index=True, nullable=False)
    ip_address: Mapped[str] = mapped_column(String(45), index=True, nullable=False)
    mac_address: Mapped[str] = mapped_column(String(17), index=True, nullable=True)
    hostname: Mapped[str] = mapped_column(String(200), nullable=True)
    vendor: Mapped[str] = mapped_column(String(100), nullable=True)  # From MAC OUI
    os_fingerprint: Mapped[str] = mapped_column(String(200), nullable=True)
    open_ports: Mapped[list] = mapped_column(JSON, nullable=True)
    services: Mapped[list] = mapped_column(JSON, nullable=True)
    snmp_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    http_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    https_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    ssh_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    rdp_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    last_scan: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    scan_duration_ms: Mapped[int] = mapped_column(Integer, nullable=True)
    matched_computer_id: Mapped[str] = mapped_column(String(36), ForeignKey("computers.id"), nullable=True)
    matched_network_device_id: Mapped[str] = mapped_column(String(36), ForeignKey("network_devices.id"), nullable=True)

    ip_range = relationship("IPRange", back_populates="discovered_devices")
    matched_computer = relationship("Computer")
    matched_network_device = relationship("NetworkDevice")