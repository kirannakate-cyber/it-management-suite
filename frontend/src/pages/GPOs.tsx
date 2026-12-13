import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { gposApi } from '../services/api'
import { clsx } from 'clsx'
import { formatDistanceToNow } from 'date-fns'
import { FileText, Search, Loader2, ChevronLeft, ChevronRight, AlertCircle, CheckCircle } from 'lucide-react'
import { GPO } from '../types'

export default function GPOs() {
  const [page, setPage] = useState(1)
  const [pageSize] = useState(20)
  const [search, setSearch] = useState('')

  const { data, isLoading } = useQuery({
    queryKey: ['gpos', { page, pageSize, search }],
    queryFn: () => gposApi.list({ page, page_size: pageSize, search }),
    placeholderData: (previousData) => previousData,
  })

  const gpos = data?.items || []
  const total = data?.total || 0
  const totalPages = data?.total_pages || 1

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-dark-900">Group Policy Objects</h1>
        <p className="text-dark-500">Manage and monitor GPOs</p>
      </div>

      <div className="card">
        <div className="card-body">
          <div className="relative max-w-md"><Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-400" /><input type="search" placeholder="Search GPOs..." value={search} onChange={e => setSearch(e.target.value)} className="input pl-10" /></div>
        </div>
      </div>

      <div className="card">
        {isLoading ? <div className="card-body flex items-center justify-center py-12"><Loader2 className="w-8 h-8 animate-spin text-primary-600" /></div> : (
          <>
            <div className="table-container">
              <table className="table">
                <thead><tr><th>Name</th><th>Display Name</th><th>Status</th><th>User Version</th><th>Computer Version</th><th>Created</th><th>Modified</th><th className="w-16">Actions</th></tr></thead>
                <tbody>
                  {gpos.length === 0 ? <tr><td colSpan={8} className="text-center py-12 text-dark-400">No GPOs found</td></tr> : gpos.map((g: GPO) => (
                    <tr key={g.id}>
                      <td className="font-medium">{g.name}</td>
                      <td>{g.display_name || '—'}</td>
                      <td><span className={clsx('badge', g.gpo_status?.includes('Enabled') ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700')}>{g.gpo_status || '—'}</span></td>
                      <td>{g.user_version}</td><td>{g.computer_version}</td>
                      <td className="text-sm text-dark-500">{g.creation_time ? formatDistanceToNow(new Date(g.creation_time), { addSuffix: true }) : '—'}</td>
                      <td className="text-sm text-dark-500">{g.modification_time ? formatDistanceToNow(new Date(g.modification_time), { addSuffix: true }) : '—'}</td>
                      <td><button className="p-1.5 rounded-lg text-primary-600 hover:bg-primary-100" title="View Report"><FileText className="w-4 h-4" /></button></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {totalPages > 1 && <div className="card-footer flex items-center justify-between"><div className="text-sm text-dark-500">Showing {(page - 1) * pageSize + 1} to {Math.min(page * pageSize, total)} of {total} GPOs</div><div className="flex items-center gap-2"><button onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1} className="btn-secondary btn-sm"><ChevronLeft className="w-4 h-4" /></button><span className="px-3 text-sm text-dark-600">Page {page} of {totalPages}</span><button onClick={() => setPage(p => Math.min(totalPages, p + 1))} disabled={page === totalPages} className="btn-secondary btn-sm"><ChevronRight className="w-4 h-4" /></button></div></div>}
          </>
        )}
      </div>
    </div>
  )
}