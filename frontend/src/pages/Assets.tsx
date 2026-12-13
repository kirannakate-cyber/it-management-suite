import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { assetsApi } from '../services/api'
import { clsx } from 'clsx'
import { Database, Search, Loader2, ChevronLeft, ChevronRight, Plus, Laptop, Monitor, Server, HardDrive, Printer, Smartphone, Package } from 'lucide-react'
import { AssetType, AssetStatus } from '../types'

const typeIcons: Record<AssetType, any> = {
  computer: Monitor,
  laptop: Laptop,
  server: Server,
  monitor: Monitor,
  printer: Printer,
  network_device: Database,
  mobile: Smartphone,
  tablet: Smartphone,
  peripheral: Package,
  software: Package,
  license: Package,
  other: Package,
}

export default function Assets() {
  const [page, setPage] = useState(1)
  const [pageSize] = useState(20)
  const [search, setSearch] = useState('')
  const [typeFilter, setTypeFilter] = useState<AssetType | ''>('')
  const [statusFilter, setStatusFilter] = useState<AssetStatus | ''>('')

  const { data } = useQuery({
    queryKey: ['assets', { page, pageSize, search, type: typeFilter, status: statusFilter }],
    queryFn: () => assetsApi.list({ page, page_size: pageSize, search, asset_type: typeFilter, status: statusFilter }),
    placeholderData: (previousData) => previousData,
  })

  const { data: stats } = useQuery({
    queryKey: ['assets', 'stats'],
    queryFn: () => assetsApi.stats(),
    refetchInterval: 60000,
  })

  const assets = data?.items || []
  const total = data?.total || 0
  const totalPages = data?.total_pages || 1

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-dark-900">Asset Management</h1>
          <p className="text-dark-500">Track and manage IT assets throughout their lifecycle</p>
        </div>
        <button className="btn-primary"><Plus className="w-4 h-4" /> Add Asset</button>
      </div>

      {stats && (
        <div className="grid grid-cols-1 sm:grid-cols-4 gap-4 mb-6">
          <StatCard label="Total Assets" value={stats.total} color="primary" />
          <StatCard label="Active" value={stats.by_status?.active || 0} color="success" />
          <StatCard label="In Storage" value={stats.by_status?.in_storage || 0} color="info" />
          <StatCard label="Warranty Expiring" value={stats.warranty_expiring_30_days || 0} color={stats.warranty_expiring_30_days > 0 ? 'warning' : 'success'} />
        </div>
      )}

      <div className="card">
        <div className="card-body">
          <div className="flex flex-wrap gap-4">
            <div className="relative flex-1 min-w-[250px]"><Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-400" /><input type="search" placeholder="Search assets..." value={search} onChange={e => { setSearch(e.target.value); setPage(1); }} className="input pl-10" /></div>
            <select value={typeFilter} onChange={e => { setTypeFilter(e.target.value as any); setPage(1); }} className="input w-auto"><option value="">All Types</option><option value="computer">Computer</option><option value="laptop">Laptop</option><option value="server">Server</option><option value="monitor">Monitor</option><option value="printer">Printer</option></select>
            <select value={statusFilter} onChange={e => { setStatusFilter(e.target.value as any); setPage(1); }} className="input w-auto"><option value="">All Status</option><option value="active">Active</option><option value="in_storage">In Storage</option><option value="deployed">Deployed</option><option value="maintenance">Maintenance</option></select>
          </div>
        </div>
      </div>

      <div className="card">
        <div className="table-container">
          <table className="table"><thead><tr><th>Asset Tag</th><th>Name</th><th>Type</th><th>Status</th><th>Assigned To</th><th>Site</th><th>Warranty</th></tr></thead>
          <tbody>
            {assets.length === 0 ? <tr><td colSpan={7} className="text-center py-12 text-dark-400">No assets found</td></tr> : assets.map((a: any) => {
              const TypeIcon = typeIcons[a.asset_type] || Package
              return (
                <tr key={a.id}>
                  <td className="font-mono font-medium">{a.asset_tag}</td>
                  <td className="flex items-center gap-2"><TypeIcon className="w-4 h-4 text-primary-600" /><span className="font-medium">{a.name}</span></td>
                  <td><span className="badge-primary">{a.asset_type}</span></td>
                  <td><span className={clsx('badge', a.status === 'active' ? 'bg-green-100 text-green-700' : a.status === 'in_storage' ? 'bg-blue-100 text-blue-700' : 'bg-yellow-100 text-yellow-700')}>{a.status}</span></td>
                  <td>{a.assigned_user?.full_name || a.assigned_user?.username || '—'}</td>
                  <td>{a.site?.name || '—'}</td>
                  <td className="text-sm">{a.warranty_end ? new Date(a.warranty_end).toLocaleDateString() : '—'}</td>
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

import { Package } from 'lucide-react'