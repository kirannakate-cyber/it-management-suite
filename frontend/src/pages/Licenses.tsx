import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { licensesApi } from '../services/api'
import { clsx } from 'clsx'
import { Key, Search, Loader2, ChevronLeft, ChevronRight, AlertTriangle, CheckCircle, AlertCircle } from 'lucide-react'

export default function Licenses() {
  const [page, setPage] = useState(1)
  const [pageSize] = useState(20)
  const [search, setSearch] = useState('')

  const { data } = useQuery({
    queryKey: ['licenses', { page, pageSize, search }],
    queryFn: () => licensesApi.list({ page, page_size: pageSize, search }),
    placeholderData: (previousData) => previousData,
  })

  const { data: dashboard } = useQuery({
    queryKey: ['licenses', 'dashboard'],
    queryFn: () => licensesApi.dashboard(),
    refetchInterval: 60000,
  })

  const licenses = data?.items || []
  const total = data?.total || 0
  const totalPages = data?.total_pages || 1

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-dark-900">Software Licenses</h1>
        <p className="text-dark-500">Track software license compliance and usage</p>
      </div>

      {dashboard && (
        <div className="grid grid-cols-1 sm:grid-cols-4 gap-4 mb-6">
          <StatCard label="Total Licenses" value={dashboard.total_licenses} color="primary" />
          <StatCard label="Utilization" value={`${dashboard.utilization}%`} color={dashboard.utilization > 90 ? 'danger' : dashboard.utilization > 70 ? 'warning' : 'success'} />
          <StatCard label="Expiring (30d)" value={dashboard.expiring_30_days} color={dashboard.expiring_30_days > 0 ? 'warning' : 'success'} />
          <StatCard label="Non-Compliant" value={dashboard.non_compliant} color={dashboard.non_compliant > 0 ? 'danger' : 'success'} />
        </div>
      )}

      <div className="card">
        <div className="card-body">
          <div className="relative max-w-md"><Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-400" /><input type="search" placeholder="Search licenses..." value={search} onChange={e => { setSearch(e.target.value); setPage(1); }} className="input pl-10" /></div>
        </div>
      </div>

      <div className="card">
        <div className="table-container">
          <table className="table"><thead><tr><th>Name</th><th>Vendor</th><th>Type</th><th>Seats</th><th>Used</th><th>Available</th><th>Expiry</th><th>Status</th></tr></thead>
          <tbody>
            {licenses.length === 0 ? <tr><td colSpan={8} className="text-center py-12 text-dark-400">No licenses found</td></tr> : licenses.map((l: any) => (
              <tr key={l.id}>
                <td className="font-medium">{l.name} {l.version && <span className="text-dark-500 ml-1">v{l.version}</span>}</td>
                <td>{l.vendor || '—'}</td>
                <td><span className="badge-primary">{l.license_type}</span></td>
                <td>{l.total_seats}</td>
                <td>{l.used_seats}</td>
                <td>{l.available_seats}</td>
                <td>{l.expiry_date ? new Date(l.expiry_date).toLocaleDateString() : 'Perpetual'}</td>
                <td><span className={clsx('badge', l.is_compliant ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700')}>{l.is_compliant ? <CheckCircle className="w-3 h-3" /> Compliant : <AlertCircle className="w-3 h-3" /> Non-Compliant}</span></td>
              </tr>
            ))}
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