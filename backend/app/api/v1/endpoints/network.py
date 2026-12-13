"""
Network Monitoring endpoints
नेटवर्क मॉनिटरिंग एंडपॉइंट्स
"""
from typing import Optional, List
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import get_current_active_user, require_role
from app.models.user import User, UserRole
from app.models.site import Site
from app.models.network import (
    NetworkDevice, NetworkInterface, SNMPMonitor,
    NetworkTopology, NetworkTopologyNode, NetworkTopologyLink,
    IPRange, DiscoveredDevice,
    DeviceType, DeviceStatus, SNMPVersion
)

# Separate routers
devices_router = APIRouter()
interfaces_router = APIRouter()
snmp_router = APIRouter()
topology_router = APIRouter()
discovery_router = APIRouter()
ip_ranges_router = APIRouter()


# ==================== Network Devices ====================

@devices_router.get("", response_model=dict)
async def list_network_devices(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    search: Optional[str] = None,
    device_type: Optional[DeviceType] = None,
    status: Optional[DeviceStatus] = None,
    site_id: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List network devices"""
    query = select(NetworkDevice).options(selectinload(NetworkDevice.site))

    if search:
        query = query.where(
            or_(
                NetworkDevice.name.ilike(f"%{search}%"),
                NetworkDevice.ip_address.ilike(f"%{search}%"),
            )
        )
    if device_type:
        query = query.where(NetworkDevice.device_type == device_type)
    if status:
        query = query.where(NetworkDevice.status == status)
    if site_id:
        query = query.where(NetworkDevice.site_id == site_id)

    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        query = query.where(NetworkDevice.site_id == current_user.site_id)

    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)

    query = query.order_by(NetworkDevice.name).offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    devices = result.scalars().all()

    return {"items": devices, "total": total, "page": page, "page_size": page_size}


@devices_router.get("/{device_id}", response_model=dict)
async def get_network_device(
    device_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get network device details"""
    result = await db.execute(
        select(NetworkDevice)
        .options(
            selectinload(NetworkDevice.interfaces),
            selectinload(NetworkDevice.snmp_monitors),
            selectinload(NetworkDevice.site),
        )
        .where(NetworkDevice.id == device_id)
    )
    device = result.scalar_one_or_none()
    if not device:
        raise HTTPException(status_code=404, detail="Network device not found")
    return device


@devices_router.post("", response_model=dict, status_code=201)
async def create_network_device(
    data: dict,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.TECHNICIAN])),
    db: AsyncSession = Depends(get_db),
):
    """Create network device"""
    device = NetworkDevice(**data)
    db.add(device)
    await db.commit()
    await db.refresh(device)
    return {"device": device, "message": "Network device created"}


@devices_router.put("/{device_id}", response_model=dict)
async def update_network_device(
    device_id: str,
    data: dict,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.TECHNICIAN])),
    db: AsyncSession = Depends(get_db),
):
    """Update network device"""
    result = await db.execute(select(NetworkDevice).where(NetworkDevice.id == device_id))
    device = result.scalar_one_or_none()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    for key, value in data.items():
        if hasattr(device, key):
            setattr(device, key, value)

    await db.commit()
    await db.refresh(device)
    return {"device": device, "message": "Device updated"}


@devices_router.post("/{device_id}/ping", response_model=dict)
async def ping_device(
    device_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Ping network device"""
    # TODO: Actual ping
    return {"message": "Ping initiated", "device_id": device_id}


@devices_router.get("/dashboard/summary", response_model=dict)
async def get_network_dashboard(
    site_id: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get network dashboard summary"""
    query = select(
        NetworkDevice.status,
        func.count(NetworkDevice.id),
    ).group_by(NetworkDevice.status)

    if site_id:
        query = query.where(NetworkDevice.site_id == site_id)
    elif current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        query = query.where(NetworkDevice.site_id == current_user.site_id)

    result = await db.execute(query)
    rows = result.all()

    status_counts = {s.value: 0 for s in DeviceStatus}
    for status, count in rows:
        status_counts[status.value] = count

    # By type
    type_query = select(
        NetworkDevice.device_type,
        func.count(NetworkDevice.id),
    ).group_by(NetworkDevice.device_type)

    if site_id:
        type_query = type_query.where(NetworkDevice.site_id == site_id)
    elif current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        type_query = type_query.where(NetworkDevice.site_id == current_user.site_id)

    type_result = await db.execute(type_query)
    type_rows = type_result.all()

    return {
        "by_status": status_counts,
        "by_type": {r[0].value: r[1] for r in type_rows},
        "total": sum(status_counts.values()),
    }


# ==================== Network Interfaces ====================

@interfaces_router.get("/device/{device_id}", response_model=dict)
async def get_device_interfaces(
    device_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get interfaces for a device"""
    result = await db.execute(
        select(NetworkInterface)
        .where(NetworkInterface.device_id == device_id)
        .order_by(NetworkInterface.name)
    )
    interfaces = result.scalars().all()
    return {"device_id": device_id, "interfaces": interfaces}


@interfaces_router.get("/{interface_id}/metrics", response_model=dict)
async def get_interface_metrics(
    interface_id: str,
    hours: int = Query(24, ge=1, le=168),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get interface traffic metrics"""
    from app.models.network import InterfaceMetric
    since = datetime.utcnow() - timedelta(hours=hours)

    result = await db.execute(
        select(InterfaceMetric)
        .where(
            InterfaceMetric.interface_id == interface_id,
            InterfaceMetric.timestamp >= since,
        )
        .order_by(InterfaceMetric.timestamp)
    )
    metrics = result.scalars().all()

    return {
        "interface_id": interface_id,
        "hours": hours,
        "metrics": [
            {
                "timestamp": m.timestamp.isoformat(),
                "in_octets": m.in_octets,
                "out_octets": m.out_octets,
                "utilization_in": m.utilization_in,
                "utilization_out": m.utilization_out,
            }
            for m in metrics
        ],
    }


# ==================== SNMP Monitors ====================

@snmp_router.get("/device/{device_id}", response_model=dict)
async def get_snmp_monitors(
    device_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get SNMP monitors for a device"""
    result = await db.execute(
        select(SNMPMonitor).where(SNMPMonitor.device_id == device_id)
    )
    monitors = result.scalars().all()
    return {"device_id": device_id, "monitors": monitors}


@snmp_router.post("/device/{device_id}", response_model=dict)
async def create_snmp_monitor(
    device_id: str,
    data: dict,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Create SNMP monitor"""
    monitor = SNMPMonitor(device_id=device_id, **data)
    db.add(monitor)
    await db.commit()
    await db.refresh(monitor)
    return {"monitor": monitor, "message": "SNMP monitor created"}


# ==================== Network Topology ====================

@topology_router.get("", response_model=dict)
async def list_topologies(
    site_id: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List network topologies"""
    query = select(NetworkTopology)
    if site_id:
        query = query.where(NetworkTopology.site_id == site_id)
    elif current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        query = query.where(NetworkTopology.site_id == current_user.site_id)

    result = await db.execute(query)
    topologies = result.scalars().all()
    return {"items": topologies}


@topology_router.get("/{topology_id}", response_model=dict)
async def get_topology(
    topology_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get topology with nodes and links"""
    result = await db.execute(
        select(NetworkTopology)
        .options(
            selectinload(NetworkTopology.nodes).selectinload(NetworkTopologyNode.device),
            selectinload(NetworkTopology.links),
        )
        .where(NetworkTopology.id == topology_id)
    )
    topology = result.scalar_one_or_none()
    if not topology:
        raise HTTPException(status_code=404, detail="Topology not found")
    return topology


@topology_router.post("", response_model=dict, status_code=201)
async def create_topology(
    data: dict,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Create network topology"""
    topology = NetworkTopology(**data)
    db.add(topology)
    await db.commit()
    await db.refresh(topology)
    return {"topology": topology, "message": "Topology created"}


@topology_router.post("/{topology_id}/discover", response_model=dict)
async def discover_topology(
    topology_id: str,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Auto-discover network topology"""
    # TODO: Implement network discovery via SNMP/CDP/LLDP
    return {"message": "Topology discovery started", "topology_id": topology_id}


# ==================== Network Discovery ====================

@discovery_router.post("/scan", response_model=dict)
async def start_network_scan(
    ip_range_id: str,
    scan_type: str = "ping",  # ping, snmp, port
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN, UserRole.TECHNICIAN])),
    db: AsyncSession = Depends(get_db),
):
    """Start network discovery scan"""
    result = await db.execute(select(IPRange).where(IPRange.id == ip_range_id))
    ip_range = result.scalar_one_or_none()
    if not ip_range:
        raise HTTPException(status_code=404, detail="IP range not found")

    # TODO: Implement actual network scan
    return {"message": "Network scan started", "ip_range": ip_range.network}


@discovery_router.get("/results/{ip_range_id}", response_model=dict)
async def get_discovery_results(
    ip_range_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """Get discovered devices"""
    result = await db.execute(
        select(DiscoveredDevice)
        .where(DiscoveredDevice.ip_range_id == ip_range_id)
        .order_by(DiscoveredDevice.last_scan.desc())
    )
    devices = result.scalars().all()
    return {"ip_range_id": ip_range_id, "devices": devices}


@discovery_router.post("/import/{discovered_id}", response_model=dict)
async def import_discovered_device(
    discovered_id: str,
    device_type: DeviceType,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Import discovered device as managed device"""
    result = await db.execute(select(DiscoveredDevice).where(DiscoveredDevice.id == discovered_id))
    discovered = result.scalar_one_or_none()
    if not discovered:
        raise HTTPException(status_code=404, detail="Discovered device not found")

    device = NetworkDevice(
        name=discovered.hostname or discovered.ip_address,
        ip_address=discovered.ip_address,
        device_type=device_type,
        manufacturer=discovered.vendor,
        snmp_enabled=discovered.snmp_enabled,
    )
    db.add(device)
    discovered.matched_network_device_id = device.id
    await db.commit()

    return {"device": device, "message": "Device imported"}


# ==================== IP Ranges ====================

@ip_ranges_router.get("", response_model=dict)
async def list_ip_ranges(
    site_id: Optional[str] = None,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
):
    """List IP ranges"""
    query = select(IPRange)
    if site_id:
        query = query.where(IPRange.site_id == site_id)
    elif current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN] and current_user.site_id:
        query = query.where(IPRange.site_id == current_user.site_id)

    result = await db.execute(query)
    ranges = result.scalars().all()
    return {"items": ranges}


@ip_ranges_router.post("", response_model=dict, status_code=201)
async def create_ip_range(
    data: dict,
    current_user: User = Depends(require_role([UserRole.SUPER_ADMIN, UserRole.ADMIN])),
    db: AsyncSession = Depends(get_db),
):
    """Create IP range"""
    ip_range = IPRange(**data)
    db.add(ip_range)
    await db.commit()
    await db.refresh(ip_range)
    return {"ip_range": ip_range, "message": "IP range created"}