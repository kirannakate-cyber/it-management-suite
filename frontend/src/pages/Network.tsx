import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { networkApi } from '../services/api'
import { clsx } from 'clsx'
import { Wifi, Loader2, Search, ChevronLeft, ChevronRight, Server, AlertTriangle, CheckCircle, XCircle, Globe, Printer, Cpu, Zap } from 'lucide-react'
import { DeviceType, DeviceStatus } from '../types'

const typeIcons: Record<DeviceType, any> = {
  switch: Cpu,
  router: Globe,
  firewall: AlertTriangle,
  access_point: Wifi,
  printer: Printer,
  server: Server,
  ups: Zap,
  nas: Server,
  camera: Cpu,
  phone: Smartphone,
  other: Cpu,
}

const statusConfig: Record<DeviceStatus, { label: string; color: string }> = {
  up: { label: 'Up', color: 'success' },
  down: { label: 'Down', color: 'danger' },
  degraded: { label: 'Degraded', color: 'warning' },
  unknown: { label: 'Unknown', color: 'info' },
  maintenance: { label: 'Maintenance', color: 'primary' },
}

import { Smartphone } from 'lucide-react'

export default function Network() {
  const [page, setPage] = useState(1)
  const [pageSize] = useState(20)
  const [search, setSearch] = useState('')
  const [typeFilter, setTypeFilter] = useState<DeviceType | ''>('')
  const [statusFilter, setStatusFilter] = useState<DeviceStatus | ''>('')

  const { data } = useQuery({
    queryKey: ['networkDevices', { page, pageSize, search, type: typeFilter, status: statusFilter }],
    queryFn: () => networkApi.devices.list({ page, page_size: pageSize, search, device_type: typeFilter, status: statusFilter }),
    placeholderData: (previousData) => previousData,
  })

  const { data: dashboard } = useQuery({
    queryKey: ['network', 'dashboard'],
    queryFn: () => networkApi.devices.dashboard(),
    refetchInterval: 60000,
  })

  const devices = data?.items || []
  const total = data?.total || 0
  const totalPages = data?.total_pages || 1

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-dark-900">Network Monitoring</h1>
          <p className="text-dark-500">Monitor network devices and infrastructure</p>
        </div>
        <button className="btn-primary"><Plus className="w-4 h-4" /> Add Device</button>
      </div>

      {dashboard && (
        <div className="grid grid-cols-1 sm:grid-cols-4 gap-4 mb-6">
          <StatCard label="Total Devices" value={dashboard.total} color="primary" />
          <StatCard label="Up" value={dashboard.by_status?.up || 0} color="success" />
          <StatCard label="Down" value={dashboard.by_status?.down || 0} color="danger" />
          <StatCard label="Degraded" value={dashboard.by_status?.degraded || 0} color="warning" />
        </div>
      )}

      <div className="card">
        <div className="card-body">
          <div className="flex flex-wrap gap-4">
            <div className="relative flex-1 min-w-[250px]"><Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-400" /><input type="search" placeholder="Search devices..." value={search} onChange={e => { setSearch(e.target.value); setPage(1); }} className="input pl-10" /></div>
            <select value={typeFilter} onChange={e => { setTypeFilter(e.target.value as any); setPage(1); }} className="input w-auto"><option value="">All Types</option><option value="switch">Switch</option><option value="router">Router</option><option value="firewall">Firewall</option><option value="access_point">Access Point</option><option value="server">Server</option></select>
            <select value={statusFilter} onChange={e => { setStatusFilter(e.target.value as any); setPage(1); }} className="input w-auto"><option value="">All Status</option><option value="up">Up</option><option value="down">Down</option><option value="degraded">Degraded</option></select>
          </div>
        </div>
      </div>

      <div className="card">
        <div className="table-container">
          <table className="table"><thead><tr><th>Name</th><th>IP</th><th>Type</th><th>Status</th><th>Manufacturer</th><th>Model</th><th>Site</th></tr></thead>
          <tbody>
            {devices.length === 0 ? <tr><td colSpan={7} className="text-center py-12 text-dark-400">No devices found</td></tr> : devices.map((d: any) => {
              const TypeIcon = typeIcons[d.device_type] || Cpu
              const status = statusConfig[d.status] || { label: d.status, color: 'info' }
              return (
                <tr key={d.id}>
                  <td className="flex items-center gap-2"><TypeIcon className="w-4 h-4 text-primary-600" /><span className="font-medium">{d.name}</span></td>
                  <td className="font-mono">{d.ip_address}</td>
                  <td><span className="badge-primary">{d.device_type}</span></td>
                  <td><span className={clsx('badge', getColorClass(status.color))}>{status.label}</span></td>
                  <td>{d.manufacturer || '—'}</td>
                  <td>{d.model || '—'}</td>
                  <td>{d.site?.name || '—'}</td>
                </tr>
              )
            })}
          </tbody>
        </table></div>
        {totalPages > 1 && <div className="card-footer flex items-center justify-between"><div className="text-sm text-dark-500">Page {page} of {totalPages}</div><div className="flex items-center gap-2"><button onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1} className="btn-secondary btn-sm"><ChevronLeft className="w-4 h-4" /></button><span className="px-3 text-sm text-dark-600">Page {page} of {totalPages}</span><button onClick={() => setPage(p => Math.min(totalPages, p + 1))} disabled={page === totalPages} className="btn-secondary btn-sm"><ChevronRight className="w-4 h-4" /></button></div></div>}
      </div>
    </div>
  )
}

function StatCard({ label, value, color }: any) {
  return <div className="card"><div className="card-body text-center"><p className="text-sm font-medium text-dark-500">{label}</p><p className={clsx('text-3xl font-bold mt-1', getColorClass(color).replace('bg-', 'text-'))}>{value}</p></div></div>
}

function getColorClass(color: string) {
  const colors = { primary: 'bg-primary-100 text-primary-700', success: 'bg-green-100 text-green-700', warning: 'bg-yellow-100 text-yellow-700', danger: 'bg-red-100 text-red-700', info: 'bg-blue-100 text-blue-700' }
  return colors[color as keyof typeof colors] || colors.primary
}