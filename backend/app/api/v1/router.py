"""
API v1 Router - aggregates all API endpoints
API v1 राऊटर - सर्व API एंडपॉइंट्स एकत्रित करते
"""
from fastapi import APIRouter

from app.api.v1.endpoints import (
    auth,
    users,
    computers,
    groups,
    monitoring,
    alerts,
    deployments,
    packages,
    ad,
    security,
    patches,
    tickets,
    assets,
    licenses,
    network,
    dashboard,
    reports,
    audit,
    settings,
)

api_router = APIRouter()

# Authentication
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])

# Users & Roles
api_router.include_router(users.router, prefix="/users", tags=["Users"])
api_router.include_router(users.roles_router, prefix="/roles", tags=["Roles"])

# Sites
api_router.include_router(users.sites_router, prefix="/sites", tags=["Sites"])

# Computers & Inventory
api_router.include_router(computers.router, prefix="/computers", tags=["Computers"])
api_router.include_router(computers.hardware_router, prefix="/hardware", tags=["Hardware"])
api_router.include_router(computers.software_router, prefix="/software", tags=["Software"])

# Computer Groups
api_router.include_router(groups.router, prefix="/groups", tags=["Computer Groups"])

# Monitoring & Alerts
api_router.include_router(monitoring.router, prefix="/monitoring", tags=["Monitoring"])
api_router.include_router(alerts.router, prefix="/alerts", tags=["Alerts"])
api_router.include_router(alerts.rules_router, prefix="/alert-rules", tags=["Alert Rules"])

# Software Deployment
api_router.include_router(packages.router, prefix="/packages", tags=["Software Packages"])
api_router.include_router(deployments.router, prefix="/deployments", tags=["Deployments"])

# Active Directory
api_router.include_router(ad.users_router, prefix="/ad/users", tags=["AD Users"])
api_router.include_router(ad.computers_router, prefix="/ad/computers", tags=["AD Computers"])
api_router.include_router(ad.groups_router, prefix="/ad/groups", tags=["AD Groups"])
api_router.include_router(ad.ous_router, prefix="/ad/ous", tags=["AD OUs"])
api_router.include_router(ad.gpos_router, prefix="/ad/gpos", tags=["GPOs"])
api_router.include_router(ad.dcs_router, prefix="/ad/dcs", tags=["Domain Controllers"])
api_router.include_router(ad.dns_router, prefix="/ad/dns", tags=["DNS"])

# Security
api_router.include_router(security.scans_router, prefix="/security/scans", tags=["Security Scans"])
api_router.include_router(security.av_router, prefix="/security/antivirus", tags=["Antivirus"])
api_router.include_router(security.vulns_router, prefix="/security/vulnerabilities", tags=["Vulnerabilities"])
api_router.include_router(security.compliance_router, prefix="/security/compliance", tags=["Compliance"])
api_router.include_router(security.firewall_router, prefix="/security/firewall", tags=["Firewall"])
api_router.include_router(security.bitlocker_router, prefix="/security/bitlocker", tags=["BitLocker"])
api_router.include_router(security.usb_router, prefix="/security/usb", tags=["USB Devices"])
api_router.include_router(security.admins_router, prefix="/security/local-admins", tags=["Local Admins"])
api_router.include_router(security.processes_router, prefix="/security/processes", tags=["Suspicious Processes"])
api_router.include_router(security.logins_router, prefix="/security/failed-logins", tags=["Failed Logins"])

# Patch Management
api_router.include_router(patches.updates_router, prefix="/patches/updates", tags=["Windows Updates"])
api_router.include_router(patches.deployments_router, prefix="/patches/deployments", tags=["Patch Deployments"])
api_router.include_router(patches.wsus_router, prefix="/patches/wsus", tags=["WSUS"])
api_router.include_router(patches.builds_router, prefix="/patches/builds", tags=["Windows Builds"])
api_router.include_router(patches.upgrades_router, prefix="/patches/upgrades", tags=["Windows 11 Upgrades"])

# Ticket Management
api_router.include_router(tickets.router, prefix="/tickets", tags=["Tickets"])
api_router.include_router(tickets.categories_router, prefix="/tickets/categories", tags=["Ticket Categories"])
api_router.include_router(tickets.sla_router, prefix="/tickets/sla", tags=["SLA Config"])
api_router.include_router(tickets.kb_router, prefix="/tickets/kb", tags=["Knowledge Base"])

# Asset Management
api_router.include_router(assets.router, prefix="/assets", tags=["Assets"])
api_router.include_router(assets.lifecycle_router, prefix="/assets/lifecycle", tags=["Asset Lifecycle"])
api_router.include_router(assets.maintenance_router, prefix="/assets/maintenance", tags=["Maintenance"])

# License Management
api_router.include_router(licenses.router, prefix="/licenses", tags=["Software Licenses"])

# Network Monitoring
api_router.include_router(network.devices_router, prefix="/network/devices", tags=["Network Devices"])
api_router.include_router(network.interfaces_router, prefix="/network/interfaces", tags=["Network Interfaces"])
api_router.include_router(network.snmp_router, prefix="/network/snmp", tags=["SNMP Monitors"])
api_router.include_router(network.topology_router, prefix="/network/topology", tags=["Network Topology"])
api_router.include_router(network.discovery_router, prefix="/network/discovery", tags=["Network Discovery"])
api_router.include_router(network.ip_ranges_router, prefix="/network/ip-ranges", tags=["IP Ranges"])

# Dashboard & Reports
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["Dashboard"])
api_router.include_router(reports.router, prefix="/reports", tags=["Reports"])

# Audit & Compliance
api_router.include_router(audit.logs_router, prefix="/audit/logs", tags=["Audit Logs"])
api_router.include_router(audit.changes_router, prefix="/audit/changes", tags=["Change Logs"])
api_router.include_router(audit.sessions_router, prefix="/audit/sessions", tags=["Session Logs"])
api_router.include_router(audit.api_router, prefix="/audit/api-keys", tags=["API Keys"])

# Settings
api_router.include_router(settings.router, prefix="/settings", tags=["Settings"])