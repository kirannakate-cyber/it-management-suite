import axios from 'axios'
import { useAuthStore } from '../store/authStore'

const api = axios.create({
  baseURL: '/api/v1',
  headers: {
    'Content-Type': 'application/json',
  },
})

// Request interceptor to add auth token
api.interceptors.request.use((config) => {
  const token = useAuthStore.getState().accessToken
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// Response interceptor to handle token refresh
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config

    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true

      try {
        await useAuthStore.getState().refreshAccessToken()
        const token = useAuthStore.getState().accessToken
        if (token) {
          originalRequest.headers.Authorization = `Bearer ${token}`
          return api(originalRequest)
        }
      } catch (refreshError) {
        useAuthStore.getState().logout()
        window.location.href = '/login'
        return Promise.reject(refreshError)
      }
    }

    return Promise.reject(error)
  }
)

// Auth API
export const authApi = {
  login: (username: string, password: string) =>
    api.post('/auth/login', { username, password }),
  refresh: (refresh_token: string) =>
    api.post('/auth/refresh', { refresh_token }),
  me: () => api.get('/auth/me'),
  changePassword: (current_password: string, new_password: string) =>
    api.post('/auth/change-password', { current_password, new_password }),
  logout: () => api.post('/auth/logout'),
}

// Computers API
export const computersApi = {
  list: (params?: {
    page?: number
    page_size?: number
    search?: string
    status?: string
    os?: string
    group_id?: string
    site_id?: string
  }) => api.get('/computers', { params }),
  get: (id: string) => api.get(`/computers/${id}`),
  create: (data: any) => api.post('/computers', data),
  update: (id: string, data: any) => api.put(`/computers/${id}`, data),
  delete: (id: string) => api.delete(`/computers/${id}`),
  wol: (id: string) => api.post(`/computers/${id}/wol`),
  summary: () => api.get('/computers/stats/summary'),
  hardware: {
    get: (computerId: string) => api.get(`/hardware/${computerId}`),
    update: (computerId: string, data: any) => api.put(`/hardware/${computerId}`, data),
  },
  software: {
    list: (computerId: string, params?: { page?: number; page_size?: number; search?: string }) =>
      api.get(`/software/${computerId}`, { params }),
    scan: (computerId: string) => api.post(`/software/${computerId}/scan`),
    report: (params?: { software_name?: string; min_computers?: number }) =>
      api.get('/software/report/installed', { params }),
  },
}

// Groups API
export const groupsApi = {
  list: (params?: { page?: number; page_size?: number; search?: string; is_dynamic?: boolean; site_id?: string }) =>
    api.get('/groups', { params }),
  tree: (site_id?: string) => api.get('/groups/tree', { params: { site_id } }),
  get: (id: string) => api.get(`/groups/${id}`),
  create: (data: any) => api.post('/groups', data),
  update: (id: string, data: any) => api.put(`/groups/${id}`, data),
  delete: (id: string) => api.delete(`/groups/${id}`),
  addComputers: (id: string, computer_ids: string[]) => api.post(`/groups/${id}/computers`, { computer_ids }),
  removeComputer: (id: string, computer_id: string) => api.delete(`/groups/${id}/computers/${computer_id}`),
  evaluateDynamic: (id: string) => api.post(`/groups/${id}/evaluate-dynamic`),
}

// Monitoring API
export const monitoringApi = {
  metrics: (computerId: string, params?: { metric_type?: string; hours?: number; interval?: string }) =>
    api.get(`/monitoring/metrics/${computerId}`, { params }),
  realtime: (computerId: string) => api.get(`/monitoring/realtime/${computerId}`),
  summary: (params?: { site_id?: string; group_id?: string }) =>
    api.get('/monitoring/summary', { params }),
  collect: (computerId: string) => api.post(`/monitoring/collect/${computerId}`),
}

// Alerts API
export const alertsApi = {
  list: (params?: {
    page?: number
    page_size?: number
    status?: string
    severity?: string
    computer_id?: string
    rule_id?: string
    site_id?: string
    hours?: number
  }) => api.get('/alerts', { params }),
  summary: (site_id?: string) => api.get('/alerts/summary', { params: { site_id } }),
  acknowledge: (id: string) => api.post(`/alerts/${id}/acknowledge`),
  resolve: (id: string) => api.post(`/alerts/${id}/resolve`),
  bulkAcknowledge: (alert_ids: string[]) => api.post('/alerts/bulk-acknowledge', { alert_ids }),
  rules: {
    list: (params?: { page?: number; page_size?: number; is_enabled?: boolean; metric_type?: string }) =>
      api.get('/alert-rules', { params }),
    get: (id: string) => api.get(`/alert-rules/${id}`),
    create: (data: any) => api.post('/alert-rules', data),
    update: (id: string, data: any) => api.put(`/alert-rules/${id}`, data),
    delete: (id: string) => api.delete(`/alert-rules/${id}`),
    test: (id: string) => api.post(`/alert-rules/${id}/test`),
  },
}

// Deployments API
export const deploymentsApi = {
  list: (params?: { page?: number; page_size?: number; status?: string; package_id?: string }) =>
    api.get('/deployments', { params }),
  get: (id: string) => api.get(`/deployments/${id}`),
  create: (data: any) => api.post('/deployments', data),
  start: (id: string) => api.post(`/deployments/${id}/start`),
  approve: (id: string) => api.post(`/deployments/${id}/approve`),
  reject: (id: string, reason: string) => api.post(`/deployments/${id}/reject`, { reason }),
  cancel: (id: string) => api.post(`/deployments/${id}/cancel`),
  retryFailed: (id: string) => api.post(`/deployments/${id}/retry-failed`),
  tasks: (id: string, params?: { status?: string; page?: number; page_size?: number }) =>
    api.get(`/deployments/${id}/tasks`, { params }),
  rollback: (id: string, computer_ids: string[]) => api.post(`/deployments/${id}/rollback`, { computer_ids }),
}

// Packages API
export const packagesApi = {
  list: (params?: { page?: number; page_size?: number; search?: string; package_type?: string; category?: string; is_active?: boolean }) =>
    api.get('/packages', { params }),
  get: (id: string) => api.get(`/packages/${id}`),
  create: (data: FormData) => api.post('/packages', data, { headers: { 'Content-Type': 'multipart/form-data' } }),
  update: (id: string, data: any) => api.put(`/packages/${id}`, data),
  delete: (id: string) => api.delete(`/packages/${id}`),
  upload: (id: string, file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    return api.post(`/packages/${id}/upload`, formData, { headers: { 'Content-Type': 'multipart/form-data' } })
  },
  categories: () => api.get('/packages/categories/list'),
  build: (data: any) => api.post('/packages/builder', data),
}

// AD Users API
export const adUsersApi = {
  list: (params?: { page?: number; page_size?: number; search?: string; is_enabled?: boolean; ou_dn?: string }) =>
    api.get('/ad/users', { params }),
  get: (id: string) => api.get(`/ad/users/${id}`),
  create: (data: any) => api.post('/ad/users', data),
  bulkCreate: (file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    return api.post('/ad/users/bulk', formData, { headers: { 'Content-Type': 'multipart/form-data' } })
  },
  resetPassword: (id: string, new_password: string, unlock: boolean = true) =>
    api.post(`/ad/users/${id}/reset-password`, { new_password, unlock }),
  unlock: (id: string) => api.post(`/ad/users/${id}/unlock`),
  disable: (id: string) => api.post(`/ad/users/${id}/disable`),
  enable: (id: string) => api.post(`/ad/users/${id}/enable`),
  inactive: (days?: number) => api.get('/ad/users/reports/inactive', { params: { days } }),
  lastLogon: () => api.get('/ad/users/reports/last-logon'),
}

// AD Computers API
export const adComputersApi = {
  list: (params?: { page?: number; page_size?: number; search?: string; is_enabled?: boolean; ou_dn?: string }) =>
    api.get('/ad/computers', { params }),
  stale: (days?: number) => api.get('/ad/computers/stale', { params: { days } }),
}

// AD Groups API
export const adGroupsApi = {
  list: (params?: { page?: number; page_size?: number; search?: string; group_type?: string }) =>
    api.get('/ad/groups', { params }),
  get: (id: string) => api.get(`/ad/groups/${id}`),
  members: (id: string) => api.get(`/ad/groups/${id}/members`),
  addMember: (id: string, member_dn: string) => api.post(`/ad/groups/${id}/members`, { member_dn }),
  removeMember: (id: string, member_dn: string) => api.delete(`/ad/groups/${id}/members/${member_dn}`),
}

// AD OUs API
export const adOUsApi = {
  list: (params?: { page?: number; page_size?: number; parent_dn?: string }) =>
    api.get('/ad/ous', { params }),
  tree: () => api.get('/ad/ous/tree'),
}

// GPOs API
export const gposApi = {
  list: (params?: { page?: number; page_size?: number; search?: string }) =>
    api.get('/ad/gpos', { params }),
  report: (id: string) => api.get(`/ad/gpos/${id}/report`),
}

// Domain Controllers API
export const dcsApi = {
  list: () => api.get('/ad/dcs'),
  health: () => api.get('/ad/dcs/health'),
}

// Security API
export const securityApi = {
  scans: {
    list: (params?: { page?: number; page_size?: number; status?: string; computer_id?: string }) =>
      api.get('/security/scans', { params }),
    start: (computerId: string, scan_type: string = 'full') =>
      api.post(`/security/scans/${computerId}/start`, { scan_type }),
  },
  antivirus: {
    get: (computerId: string) => api.get(`/security/antivirus/${computerId}`),
    list: (params?: { page?: number; page_size?: number; product?: string; status?: string }) =>
      api.get('/security/antivirus', { params }),
    dashboard: () => api.get('/security/antivirus/summary/dashboard'),
  },
  vulnerabilities: {
    list: (params?: { page?: number; page_size?: number; severity?: string; computer_id?: string; is_patched?: boolean; cve_id?: string }) =>
      api.get('/security/vulnerabilities', { params }),
    summary: () => api.get('/security/vulnerabilities/summary'),
    markPatched: (id: string) => api.post(`/security/vulnerabilities/${id}/mark-patched`),
  },
  compliance: {
    get: (computerId: string, category?: string) => api.get(`/security/compliance/${computerId}`, { params: { category } }),
    dashboard: () => api.get('/security/compliance/summary/dashboard'),
    run: (computerId: string, categories?: string[]) => api.post(`/security/compliance/${computerId}/run`, { categories }),
  },
  firewall: {
    list: (computerId: string, enabled_only?: boolean) => api.get(`/security/firewall/${computerId}`, { params: { enabled_only } }),
  },
  bitlocker: {
    get: (computerId: string) => api.get(`/security/bitlocker/${computerId}`),
    dashboard: () => api.get('/security/bitlocker/summary/dashboard'),
  },
  usb: {
    list: (computerId: string, authorized_only?: boolean) => api.get(`/security/usb/${computerId}`, { params: { authorized_only } }),
    authorize: (computerId: string, device_id: string) => api.post(`/security/usb/${computerId}/authorize`, { device_id }),
  },
  admins: {
    list: (computerId: string) => api.get(`/security/local-admins/${computerId}`),
    unauthorized: () => api.get('/security/local-admins/report/unauthorized'),
  },
  processes: {
    list: (params?: { page?: number; page_size?: number; severity?: string; is_resolved?: boolean; computer_id?: string }) =>
      api.get('/security/processes', { params }),
    resolve: (id: string) => api.post(`/security/processes/${id}/resolve`),
  },
  logins: {
    list: (params?: { page?: number; page_size?: number; computer_id?: string; username?: string; hours?: number }) =>
      api.get('/security/failed-logins', { params }),
    bruteForce: (threshold?: number, hours?: number) => api.get('/security/failed-logins/summary/brute-force', { params: { threshold, hours } }),
  },
}

// Patches API
export const patchesApi = {
  updates: {
    list: (params?: { page?: number; page_size?: number; classification?: string; search?: string; severity?: string }) =>
      api.get('/patches/updates', { params }),
    get: (id: string) => api.get(`/patches/updates/${id}`),
    sync: (source?: string) => api.post('/patches/updates/sync', { source }),
    status: (computerId: string, params?: { status?: string; approval?: string }) =>
      api.get(`/patches/updates/status/${computerId}`, { params }),
    compliance: (params?: { site_id?: string; group_id?: string }) =>
      api.get('/patches/updates/compliance/dashboard', { params }),
  },
  deployments: {
    list: (params?: { page?: number; page_size?: number; status?: string }) =>
      api.get('/patches/deployments', { params }),
    get: (id: string) => api.get(`/patches/deployments/${id}`),
    create: (data: any) => api.post('/patches/deployments', data),
    start: (id: string) => api.post(`/patches/deployments/${id}/start`),
    approveUpdates: (id: string, update_ids: string[]) => api.post(`/patches/deployments/${id}/approve-updates`, { update_ids }),
  },
  wsus: {
    list: () => api.get('/patches/wsus'),
    create: (data: any) => api.post('/patches/wsus', data),
    sync: (id: string) => api.post(`/patches/wsus/${id}/sync`),
  },
  builds: {
    list: () => api.get('/patches/builds'),
    compliance: () => api.get('/patches/builds/compliance'),
  },
  upgrades: {
    list: (params?: { page?: number; page_size?: number; status?: string }) =>
      api.get('/patches/upgrades', { params }),
    checkCompatibility: (computerId: string) => api.post(`/patches/upgrades/${computerId}/check-compatibility`),
    startUpgrade: (computerId: string) => api.post(`/patches/upgrades/${computerId}/start-upgrade`),
  },
}

// Tickets API
export const ticketsApi = {
  list: (params?: {
    page?: number
    page_size?: number
    status?: string
    priority?: string
    category_id?: string
    assignee_id?: string
    computer_id?: string
    site_id?: string
    search?: string
    my_tickets?: boolean
  }) => api.get('/tickets', { params }),
  get: (id: string) => api.get(`/tickets/${id}`),
  create: (data: any) => api.post('/tickets', data),
  update: (id: string, data: any) => api.put(`/tickets/${id}`, data),
  addComment: (id: string, content: string, is_internal?: boolean) =>
    api.post(`/tickets/${id}/comments`, { content, is_internal }),
  assign: (id: string, assignee_id: string) => api.post(`/tickets/${id}/assign`, { assignee_id }),
  stats: (site_id?: string) => api.get('/tickets/stats/summary', { params: { site_id } }),
  categories: {
    list: () => api.get('/tickets/categories'),
    create: (data: any) => api.post('/tickets/categories', data),
  },
  sla: {
    list: () => api.get('/tickets/sla'),
    create: (data: any) => api.post('/tickets/sla', data),
  },
  kb: {
    list: (params?: { page?: number; page_size?: number; category_id?: string; search?: string; published_only?: boolean }) =>
      api.get('/tickets/kb', { params }),
    create: (data: any) => api.post('/tickets/kb', data),
  },
}

// Assets API
export const assetsApi = {
  list: (params?: {
    page?: number
    page_size?: number
    search?: string
    asset_type?: string
    status?: string
    lifecycle_stage?: string
    site_id?: string
    assigned_user_id?: string
  }) => api.get('/assets', { params }),
  get: (id: string) => api.get(`/assets/${id}`),
  create: (data: any) => api.post('/assets', data),
  update: (id: string, data: any) => api.put(`/assets/${id}`, data),
  delete: (id: string) => api.delete(`/assets/${id}`),
  stats: (site_id?: string) => api.get('/assets/stats/summary', { params: { site_id } }),
  lifecycle: {
    list: (assetId: string) => api.get(`/assets/lifecycle/${assetId}`),
    add: (assetId: string, data: any) => api.post(`/assets/lifecycle/${assetId}`, data),
  },
  maintenance: {
    list: (assetId: string) => api.get(`/assets/maintenance/${assetId}`),
    create: (assetId: string, data: any) => api.post(`/assets/maintenance/${assetId}`, data),
    upcoming: (days?: number) => api.get('/assets/maintenance/schedule/upcoming', { params: { days } }),
  },
}

// Licenses API
export const licensesApi = {
  list: (params?: {
    page?: number
    page_size?: number
    search?: string
    vendor?: string
    license_type?: string
    is_compliant?: boolean
    expiring_days?: number
  }) => api.get('/licenses', { params }),
  get: (id: string) => api.get(`/licenses/${id}`),
  create: (data: any) => api.post('/licenses', data),
  update: (id: string, data: any) => api.put(`/licenses/${id}`, data),
  delete: (id: string) => api.delete(`/licenses/${id}`),
  dashboard: () => api.get('/licenses/dashboard/summary'),
  compliance: () => api.get('/licenses/compliance/report'),
}

// Network API
export const networkApi = {
  devices: {
    list: (params?: { page?: number; page_size?: number; search?: string; device_type?: string; status?: string; site_id?: string }) =>
      api.get('/network/devices', { params }),
    get: (id: string) => api.get(`/network/devices/${id}`),
    create: (data: any) => api.post('/network/devices', data),
    update: (id: string, data: any) => api.put(`/network/devices/${id}`, data),
    ping: (id: string) => api.post(`/network/devices/${id}/ping`),
    dashboard: (site_id?: string) => api.get('/network/devices/dashboard/summary', { params: { site_id } }),
  },
  interfaces: {
    list: (deviceId: string) => api.get(`/network/interfaces/device/${deviceId}`),
    metrics: (interfaceId: string, hours?: number) => api.get(`/network/interfaces/${interfaceId}/metrics`, { params: { hours } }),
  },
  snmp: {
    list: (deviceId: string) => api.get(`/network/snmp/device/${deviceId}`),
    create: (deviceId: string, data: any) => api.post(`/network/snmp/device/${deviceId}`, data),
  },
  topology: {
    list: (site_id?: string) => api.get('/network/topology', { params: { site_id } }),
    get: (id: string) => api.get(`/network/topology/${id}`),
    create: (data: any) => api.post('/network/topology', data),
    discover: (id: string) => api.post(`/network/topology/${id}/discover`),
  },
  discovery: {
    scan: (ip_range_id: string, scan_type?: string) => api.post('/network/discovery/scan', { ip_range_id, scan_type }),
    results: (ip_range_id: string) => api.get(`/network/discovery/results/${ip_range_id}`),
    import: (discovered_id: string, device_type: string) => api.post(`/network/discovery/import/${discovered_id}`, { device_type }),
  },
  ipRanges: {
    list: (site_id?: string) => api.get('/network/ip-ranges', { params: { site_id } }),
    create: (data: any) => api.post('/network/ip-ranges', data),
  },
}

// Dashboard API
export const dashboardApi = {
  overview: (site_id?: string) => api.get('/dashboard/overview', { params: { site_id } }),
  widget: (widget_name: string, site_id?: string) => api.get(`/dashboard/widgets/${widget_name}`, { params: { site_id } }),
  trends: (metric: string, hours?: number, site_id?: string) =>
    api.get(`/dashboard/trends/${metric}`, { params: { hours, site_id } }),
}

// Reports API
export const reportsApi = {
  computers: (params?: { format?: 'json' | 'csv'; site_id?: string; group_id?: string; status?: string }) =>
    api.get('/reports/inventory/computers', { params, responseType: params?.format === 'csv' ? 'blob' : 'json' }),
  software: (params?: { format?: 'json' | 'csv'; computer_id?: string; publisher?: string }) =>
    api.get('/reports/inventory/software', { params, responseType: params?.format === 'csv' ? 'blob' : 'json' }),
  vulnerabilities: (params?: { format?: 'json' | 'csv'; severity?: string; is_patched?: boolean; days?: number }) =>
    api.get('/reports/security/vulnerabilities', { params, responseType: params?.format === 'csv' ? 'blob' : 'json' }),
  compliance: (params?: { format?: 'json' | 'csv'; category?: string }) =>
    api.get('/reports/security/compliance', { params, responseType: params?.format === 'csv' ? 'blob' : 'json' }),
  patches: (params?: { format?: 'json' | 'csv'; site_id?: string; group_id?: string }) =>
    api.get('/reports/patches/compliance', { params, responseType: params?.format === 'csv' ? 'blob' : 'json' }),
  deployments: (params?: { format?: 'json' | 'csv'; days?: number }) =>
    api.get('/reports/deployments/history', { params, responseType: params?.format === 'csv' ? 'blob' : 'json' }),
  adUsers: (params?: { format?: 'json' | 'csv'; is_enabled?: boolean }) =>
    api.get('/reports/ad/users', { params, responseType: params?.format === 'csv' ? 'blob' : 'json' }),
  assets: (params?: { format?: 'json' | 'csv' }) =>
    api.get('/reports/assets/summary', { params, responseType: params?.format === 'csv' ? 'blob' : 'json' }),
}

// Audit API
export const auditApi = {
  logs: {
    list: (params?: { page?: number; page_size?: number; user_id?: string; action?: string; resource_type?: string; resource_id?: string; success?: boolean; hours?: number }) =>
      api.get('/audit/logs', { params }),
    summary: (hours?: number) => api.get('/audit/logs/summary', { params: { hours } }),
  },
  changes: {
    list: (params?: { page?: number; page_size?: number; computer_id?: string; change_type?: string; category?: string; source?: string; hours?: number }) =>
      api.get('/audit/changes', { params }),
    computer: (computerId: string, hours?: number) => api.get(`/audit/changes/computer/${computerId}`, { params: { hours } }),
    summary: (hours?: number) => api.get('/audit/changes/summary', { params: { hours } }),
  },
  sessions: {
    list: (params?: { page?: number; page_size?: number; user_id?: string; is_active?: boolean }) =>
      api.get('/audit/sessions', { params }),
    terminate: (session_id: string) => api.post(`/audit/sessions/${session_id}/terminate`),
  },
  apiKeys: {
    list: () => api.get('/audit/api-keys'),
    create: (data: { name: string; permissions?: string[]; rate_limit?: number; expires_days?: number }) =>
      api.post('/audit/api-keys', data),
    revoke: (id: string) => api.delete(`/audit/api-keys/${id}`),
    usage: (hours?: number) => api.get('/audit/api-keys/usage', { params: { hours } }),
  },
}

// Settings API
export const settingsApi = {
  get: (category?: string) => api.get('/settings', { params: { category } }),
  categories: () => api.get('/settings/categories'),
  update: (category: string, key: string, value: any) => api.put(`/settings/${category}/${key}`, { value }),
  bulkUpdate: (settings: Record<string, Record<string, any>>) => api.post('/settings/bulk', settings),
  systemInfo: () => api.get('/settings/system/info'),
  backup: () => api.post('/settings/backup'),
  restore: (backup_id: string) => api.post('/settings/restore', { backup_id }),
  health: () => api.get('/settings/health/checks'),
}

export default api