// User & Auth Types
export interface User {
  id: string
  username: string
  email: string
  full_name: string | null
  role: UserRole
  is_active: boolean
  is_superuser: boolean
  last_login: string | null
  avatar_url: string | null
  phone: string | null
  department: string | null
  site_id: string | null
}

export type UserRole = 'super_admin' | 'admin' | 'technician' | 'viewer'

export interface LoginRequest {
  username: string
  password: string
}

export interface TokenResponse {
  access_token: string
  refresh_token: string
  token_type: string
  expires_in: number
}

// Computer Types
export interface Computer {
  id: string
  hostname: string
  fqdn: string | null
  ip_address: string | null
  mac_address: string | null
  status: ComputerStatus
  os: OperatingSystem | null
  os_version: string | null
  os_build: string | null
  domain: string | null
  workgroup: string | null
  last_seen: string | null
  last_boot: string | null
  agent_version: string | null
  agent_status: string | null
  description: string | null
  site_id: string | null
  group_id: string | null
  warranty_start: string | null
  warranty_end: string | null
  warranty_vendor: string | null
  hardware?: HardwareInfo
  software?: SoftwareInfo[]
  group?: ComputerGroup
  site?: Site
}

export type ComputerStatus = 'online' | 'offline' | 'unknown' | 'maintenance'
export type OperatingSystem = 'windows_10' | 'windows_11' | 'windows_server_2016' | 'windows_server_2019' | 'windows_server_2022' | 'linux' | 'macos' | 'other'

export interface ComputerGroup {
  id: string
  name: string
  description: string | null
  is_dynamic: boolean
  dynamic_query: any | null
  parent_id: string | null
  site_id: string | null
  computers?: Computer[]
  children?: ComputerGroup[]
  site?: Site
}

export interface HardwareInfo {
  id: string
  computer_id: string
  cpu_name: string | null
  cpu_cores: number | null
  cpu_threads: number | null
  cpu_max_clock: number | null
  cpu_architecture: string | null
  total_ram_gb: number | null
  ram_slots: number | null
  ram_type: string | null
  ram_speed: number | null
  motherboard_manufacturer: string | null
  motherboard_model: string | null
  motherboard_serial: string | null
  bios_version: string | null
  bios_date: string | null
  bios_vendor: string | null
  tpm_version: string | null
  tpm_manufacturer: string | null
  disk_info: any | null
  gpu_info: any | null
  monitor_info: any | null
  printer_info: any | null
  usb_history: any | null
  battery_info: any | null
  chassis_type: string | null
  chassis_serial: string | null
  manufacturer: string | null
  model: string | null
}

export interface SoftwareInfo {
  id: string
  computer_id: string
  name: string
  version: string | null
  publisher: string | null
  install_date: string | null
  install_location: string | null
  uninstall_string: string | null
  size_mb: number | null
  is_system: boolean
  is_update: boolean
  architecture: string | null
}

// Site Types
export interface Site {
  id: string
  name: string
  description: string | null
  address: string | null
  ip_range: string | null
  is_active: boolean
}

// Monitoring Types
export interface MonitoringMetric {
  id: string
  computer_id: string
  metric_type: MetricType
  value: number
  unit: string | null
  timestamp: string
  metadata: any | null
}

export type MetricType = 'cpu_usage' | 'ram_usage' | 'disk_usage' | 'network_in' | 'network_out' | 'disk_read' | 'disk_write' | 'process_count' | 'temperature' | 'fan_speed' | 'uptime'

export interface Alert {
  id: string
  rule_id: string
  computer_id: string
  severity: AlertSeverity
  status: AlertStatus
  message: string
  current_value: number | null
  threshold_value: number | null
  acknowledged_by: string | null
  acknowledged_at: string | null
  resolved_at: string | null
  metadata: any | null
  computer?: Computer
  rule?: AlertRule
  acknowledged_by_user?: User
}

export type AlertSeverity = 'info' | 'warning' | 'critical'
export type AlertStatus = 'active' | 'acknowledged' | 'resolved' | 'suppressed'

export interface AlertRule {
  id: string
  name: string
  description: string | null
  metric_type: MetricType
  condition: string
  threshold: number
  duration_seconds: number
  severity: AlertSeverity
  is_enabled: boolean
  notification_channels: string[] | null
  group_ids: string[] | null
  site_ids: string[] | null
  cooldown_minutes: number
}

// Deployment Types
export interface Deployment {
  id: string
  name: string
  description: string | null
  package_id: string
  status: DeploymentStatus
  deployment_type: string
  target_type: string
  target_ids: string[]
  schedule_at: string | null
  started_at: string | null
  completed_at: string | null
  approved_by: string | null
  approved_at: string | null
  approval_required: boolean
  max_retries: number
  retry_interval_minutes: number
  rollback_on_failure: boolean
  pilot_count: number
  pilot_completed: boolean
  created_by: string | null
  package?: SoftwarePackage
  tasks?: DeploymentTask[]
}

export type DeploymentStatus = 'pending' | 'approved' | 'rejected' | 'in_progress' | 'success' | 'failed' | 'rolled_back' | 'cancelled'

export interface DeploymentTask {
  id: string
  deployment_id: string
  computer_id: string
  status: TaskStatus
  attempt: number
  max_attempts: number
  started_at: string | null
  completed_at: string | null
  error_message: string | null
  output_log: string | null
  exit_code: number | null
  is_pilot: boolean
  rolled_back: boolean
  rollback_reason: string | null
  computer?: Computer
}

export type TaskStatus = 'pending' | 'downloading' | 'installing' | 'verifying' | 'success' | 'failed' | 'rolling_back' | 'skipped'

export interface SoftwarePackage {
  id: string
  name: string
  version: string
  description: string | null
  package_type: PackageType
  file_path: string | null
  file_size_mb: number | null
  file_hash: string | null
  install_command: string | null
  uninstall_command: string | null
  silent_args: string | null
  requires_reboot: boolean
  architecture: string | null
  min_os_version: string | null
  max_os_version: string | null
  dependencies: string[] | null
  category: string | null
  tags: string[] | null
  is_active: boolean
  created_by: string | null
}

export type PackageType = 'msi' | 'exe' | 'powershell' | 'script' | 'zip'

// AD Types
export interface ADUser {
  id: string
  object_guid: string
  sam_account_name: string
  user_principal_name: string | null
  display_name: string | null
  given_name: string | null
  surname: string | null
  email: string | null
  department: string | null
  title: string | null
  company: string | null
  manager_dn: string | null
  distinguished_name: string
  ou_dn: string | null
  is_enabled: boolean
  is_locked: boolean
  password_last_set: string | null
  password_expires: string | null
  last_logon: string | null
  last_logon_timestamp: string | null
  account_expires: string | null
  bad_pwd_count: number
  logon_count: number
  member_of: string[] | null
}

export interface ADComputer {
  id: string
  object_guid: string
  sam_account_name: string
  dns_host_name: string | null
  distinguished_name: string
  ou_dn: string | null
  operating_system: string | null
  operating_system_version: string | null
  is_enabled: boolean
  last_logon: string | null
  password_last_set: string | null
  computer_id: string | null
}

export interface ADGroup {
  id: string
  object_guid: string
  sam_account_name: string
  name: string
  distinguished_name: string
  group_type: string | null
  group_scope: string | null
  description: string | null
  managed_by: string | null
  members: string[] | null
}

export interface ADOU {
  id: string
  object_guid: string
  name: string
  distinguished_name: string
  parent_dn: string | null
  description: string | null
  gpo_links: string[] | null
  blocked_inheritance: boolean
}

export interface GPO {
  id: string
  object_guid: string
  name: string
  display_name: string | null
  distinguished_name: string
  creation_time: string | null
  modification_time: string | null
  user_version: number
  computer_version: number
  gpo_status: string | null
  description: string | null
  linked_ous: string[] | null
}

export interface DomainController {
  id: string
  name: string
  dns_name: string
  ip_address: string
  site_name: string | null
  is_gc: boolean
  is_pdc: boolean
  is_rid: boolean
  is_infrastructure: boolean
  is_schema: boolean
  is_domain_naming: boolean
  os_version: string | null
  last_replication: string | null
  replication_status: string | null
  cpu_usage: number | null
  memory_usage: number | null
  disk_free_gb: number | null
  last_check: string
}

// Security Types
export interface Vulnerability {
  id: string
  computer_id: string
  cve_id: string | null
  title: string
  description: string | null
  severity: VulnerabilitySeverity
  cvss_score: number | null
  affected_software: string | null
  affected_version: string | null
  fixed_version: string | null
  published_date: string | null
  remediation: string | null
  is_patched: boolean
  patched_at: string | null
  computer?: Computer
}

export type VulnerabilitySeverity = 'critical' | 'high' | 'medium' | 'low' | 'info'

export interface ComplianceCheck {
  id: string
  computer_id: string
  check_name: string
  category: string
  status: ComplianceStatus
  expected_value: string | null
  actual_value: string | null
  remediation: string | null
  severity: VulnerabilitySeverity
  checked_at: string
  computer?: Computer
}

export type ComplianceStatus = 'compliant' | 'non_compliant' | 'unknown' | 'not_applicable'

export interface AntivirusInfo {
  id: string
  computer_id: string
  product: AntivirusProduct
  product_version: string | null
  engine_version: string | null
  definition_version: string | null
  definition_date: string | null
  status: AntivirusStatus
  real_time_protection: boolean
  last_scan: string | null
  last_full_scan: string | null
  quarantine_count: number
  computer?: Computer
}

export type AntivirusProduct = 'defender' | 'sophos' | 'symantec' | 'mcafee' | 'trend_micro' | 'kaspersky' | 'bitdefender' | 'other' | 'none'
export type AntivirusStatus = 'healthy' | 'outdated' | 'disabled' | 'expired' | 'error' | 'unknown'

// Patch Types
export interface WindowsUpdate {
  id: string
  update_id: string
  title: string
  description: string | null
  classification: UpdateClassification
  kb_numbers: string[] | null
  severity: string | null
  release_date: string | null
  size_mb: number | null
  requires_reboot: boolean
}

export type UpdateClassification = 'critical' | 'security' | 'definition' | 'driver' | 'feature_pack' | 'rollup' | 'service_pack' | 'tool' | 'update' | 'upgrade'

export interface PatchStatus {
  id: string
  computer_id: string
  update_id: string
  status: UpdateStatus
  approval_status: ApprovalStatus
  installed_at: string | null
  error_code: string | null
  error_message: string | null
  update?: WindowsUpdate
  computer?: Computer
}

export type UpdateStatus = 'not_installed' | 'installed' | 'failed' | 'pending_reboot' | 'downloading' | 'downloaded' | 'installing'
export type ApprovalStatus = 'unapproved' | 'approved' | 'declined' | 'manual'

export interface PatchDeployment {
  id: string
  name: string
  description: string | null
  status: DeploymentPhase
  target_type: string
  target_ids: string[]
  update_filters: any | null
  schedule_at: string | null
  started_at: string | null
  completed_at: string | null
  reboot_behavior: string
  approve_automatically: boolean
  created_by: string | null
}

export type DeploymentPhase = 'planning' | 'downloading' | 'staging' | 'installing' | 'rebooting' | 'verifying' | 'completed' | 'failed' | 'rolled_back'

// Ticket Types
export interface Ticket {
  id: string
  ticket_number: string
  title: string
  description: string | null
  status: TicketStatus
  priority: TicketPriority
  source: TicketSource
  category_id: string | null
  creator_id: string
  assignee_id: string | null
  computer_id: string | null
  site_id: string | null
  due_date: string | null
  resolved_at: string | null
  closed_at: string | null
  first_response_at: string | null
  sla_breach_at: string | null
  tags: string[] | null
  category?: TicketCategory
  creator?: User
  assignee?: User
  computer?: Computer
  comments?: TicketComment[]
}

export type TicketStatus = 'open' | 'in_progress' | 'pending_user' | 'pending_vendor' | 'resolved' | 'closed' | 'reopened'
export type TicketPriority = 'low' | 'medium' | 'high' | 'critical' | 'urgent'
export type TicketSource = 'email' | 'portal' | 'phone' | 'chat' | 'monitoring' | 'manual' | 'api'

export interface TicketCategory {
  id: string
  name: string
  description: string | null
  parent_id: string | null
  sla_hours: number
  default_priority: TicketPriority
  color: string | null
  children?: TicketCategory[]
}

export interface TicketComment {
  id: string
  ticket_id: string
  author_id: string
  content: string
  is_internal: boolean
  is_system: boolean
  author?: User
}

// Asset Types
export interface Asset {
  id: string
  asset_tag: string
  serial_number: string | null
  name: string
  description: string | null
  asset_type: AssetType
  status: AssetStatus
  lifecycle_stage: LifecycleStage
  manufacturer: string | null
  model: string | null
  part_number: string | null
  specifications: any | null
  assigned_to_user_id: string | null
  assigned_to_computer_id: string | null
  site_id: string | null
  location: string | null
  purchase_date: string | null
  purchase_cost: number | null
  purchase_order: string | null
  vendor: string | null
  warranty_start: string | null
  warranty_end: string | null
  warranty_vendor: string | null
  deployed_at: string | null
  retired_at: string | null
  disposed_at: string | null
  assigned_user?: User
  assigned_computer?: Computer
  site?: Site
}

export type AssetType = 'computer' | 'laptop' | 'server' | 'monitor' | 'printer' | 'network_device' | 'mobile' | 'tablet' | 'peripheral' | 'software' | 'license' | 'other'
export type AssetStatus = 'active' | 'in_storage' | 'deployed' | 'maintenance' | 'retired' | 'disposed' | 'lost' | 'stolen'
export type LifecycleStage = 'planning' | 'procurement' | 'receiving' | 'deployment' | 'operation' | 'maintenance' | 'retirement' | 'disposal'

export interface SoftwareLicense {
  id: string
  name: string
  version: string | null
  vendor: string | null
  license_type: string
  license_key: string | null
  total_seats: number
  used_seats: number
  available_seats: number
  purchase_date: string | null
  expiry_date: string | null
  renewal_date: string | null
  unit_cost: number | null
  total_cost: number | null
  is_compliant: boolean
  assigned_to_user_id: string | null
  assigned_to_computer_id: string | null
  asset_id: string | null
}

// Network Types
export interface NetworkDevice {
  id: string
  name: string
  ip_address: string
  device_type: DeviceType
  status: DeviceStatus
  manufacturer: string | null
  model: string | null
  serial_number: string | null
  firmware_version: string | null
  site_id: string | null
  location: string | null
  snmp_enabled: boolean
  snmp_version: SNMPVersion
  snmp_community: string | null
  site?: Site
  interfaces?: NetworkInterface[]
}

export type DeviceType = 'switch' | 'router' | 'firewall' | 'access_point' | 'printer' | 'server' | 'ups' | 'nas' | 'camera' | 'phone' | 'other'
export type DeviceStatus = 'up' | 'down' | 'degraded' | 'unknown' | 'maintenance'
export type SNMPVersion = '1' | '2c' | '3'

export interface NetworkInterface {
  id: string
  device_id: string
  name: string
  description: string | null
  alias: string | null
  if_index: number | null
  mac_address: string | null
  ip_address: string | null
  speed: number | null
  status: string | null
  vlan_id: number | null
  vlan_name: string | null
}

// API Response Types
export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

export interface DashboardOverview {
  computers: {
    total: number
    online: number
    offline: number
    unknown: number
    maintenance: number
  }
  windows_versions: Record<string, number>
  hardware: {
    avg_ram_gb: number
    avg_cpu_cores: number
  }
  software: {
    unique_applications: number
  }
  security: {
    score: number
    vulnerabilities: Record<string, number>
    compliance: Record<string, number>
  }
  patches: {
    compliance: number
    status: Record<string, number>
  }
  deployments: Record<string, number>
  ad_users: {
    active: number
    disabled: number
  }
  critical_alerts: number
}