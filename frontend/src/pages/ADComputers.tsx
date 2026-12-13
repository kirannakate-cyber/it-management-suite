import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { adComputersApi } from '../services/api'
import { clsx } from 'clsx'
import { formatDistanceToNow } from 'date-fns'
import { Monitor, Search, Loader2, ChevronLeft, ChevronRight, AlertTriangle, Wifi, WifiOff } from 'lucide-react'
import { ADComputer } from '../types'
import toast from 'react-hot-toast'

export default function ADComputers() {
  const queryClient = useQueryClient()
  const [page, setPage] = useState(1)
  const [pageSize] = useState(50)
  const [search, setSearch] = useState('')
  const [enabledFilter, setEnabledFilter] = useState<'true' | 'false' | ''>('')

  const { data, isLoading } = useQuery({
    queryKey: ['adComputers', { page, pageSize, search, enabled: enabledFilter }],
    queryFn: () => adComputersApi.list({ page, page_size: pageSize, search, is_enabled: enabledFilter === 'true' ? true : enabledFilter === 'false' ? false : undefined }),
    placeholderData: (previousData) => previousData,
  })

  const computers = data?.items || []
  const total = data?.total || 0
  const totalPages = data?.total_pages || 1

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-dark-900">Active Directory Computers</h1>
          <p className="text-dark-500">Manage AD computer accounts</p>
        </div>
        <button className="btn-secondary"><AlertTriangle className="w-4 h-4" /> Stale Computers</button>
      </div>

      <div className="card">
        <div className="card-body">
          <div className="flex flex-wrap gap-4">
            <div className="relative flex-1 min-w-[250px]"><Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-400" /><input type="search" placeholder="Search name..." value={search} onChange={e => setSearch(e.target.value)} className="input pl-10" /></div>
            <select value={enabledFilter} onChange={e => { setEnabledFilter(e.target.value as any); setPage(1); }} className="input w-auto"><option value="">All</option><option value="true">Enabled</option><option value="false">Disabled</option></select>
          </div>
        </div>
      </div>

      <div className="card">
        {isLoading ? <div className="card-body flex items-center justify-center py-12"><Loader2 className="w-8 h-8 animate-spin text-primary-600" /></div> : (
          <>
            <div className="table-container">
              <table className="table">
                <thead><tr><th>Name</th><th>DNS Host</th><th>OS</th><th>OS Version</th><th>Status</th><th>Last Logon</th><th>OU</th></tr></thead>
                <tbody>
                  {computers.length === 0 ? <tr><td colSpan={7} className="text-center py-12 text-dark-400">No computers found</td></tr> : computers.map((c: ADComputer) => (
                    <tr key={c.id}>
                      <td className="font-medium">{c.sam_account_name.replace('$', '')}</td>
                      <td>{c.dns_host_name || '—'}</td>
                      <td>{c.operating_system || '—'}</td>
                      <td>{c.operating_system_version || '—'}</td>
                      <td><span className={clsx('inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium', c.is_enabled ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700')}>{c.is_enabled ? <Wifi className="w-3 h-3" /> : <WifiOff className="w-3 h-3" />} {c.is_enabled ? 'Enabled' : 'Disabled'}</span></td>
                      <td className="text-sm text-dark-500">{c.last_logon_timestamp ? formatDistanceToNow(new Date(c.last_logon_timestamp), { addSuffix: true }) : 'Never'}</td>
                      <td className="text-sm text-dark-500 truncate max-w-[200px]">{c.ou_dn || '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {totalPages > 1 && <div className="card-footer flex items-center justify-between"><div className="text-sm text-dark-500">Showing {(page - 1) * pageSize + 1} to {Math.min(page * pageSize, total)} of {total} computers</div><div className="flex items-center gap-2"><button onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1} className="btn-secondary btn-sm"><ChevronLeft className="w-4 h-4" /></button><span className="px-3 text-sm text-dark-600">Page {page} of {totalPages}</span><button onClick={() => setPage(p => Math.min(totalPages, p + 1))} disabled={page === totalPages} className="btn-secondary btn-sm"><ChevronRight className="w-4 h-4" /></button></div></div>}
          </>
        )}
      </div>
    </div>
  )
}