import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { adGroupsApi } from '../services/api'
import { clsx } from 'clsx'
import { Users, Search, Loader2, ChevronLeft, ChevronRight, UserPlus, UserMinus } from 'lucide-react'
import { ADGroup } from '../types'
import toast from 'react-hot-toast'

export default function ADGroups() {
  const [page, setPage] = useState(1)
  const [pageSize] = useState(50)
  const [search, setSearch] = useState('')
  const [typeFilter, setTypeFilter] = useState('')

  const { data, isLoading } = useQuery({
    queryKey: ['adGroups', { page, pageSize, search, type: typeFilter }],
    queryFn: () => adGroupsApi.list({ page, page_size: pageSize, search, group_type: typeFilter }),
    placeholderData: (previousData) => previousData,
  })

  const groups = data?.items || []
  const total = data?.total || 0
  const totalPages = data?.total_pages || 1

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-dark-900">Active Directory Groups</h1>
          <p className="text-dark-500">Manage AD security and distribution groups</p>
        </div>
      </div>

      <div className="card">
        <div className="card-body">
          <div className="flex flex-wrap gap-4">
            <div className="relative flex-1 min-w-[250px]"><Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-400" /><input type="search" placeholder="Search groups..." value={search} onChange={e => setSearch(e.target.value)} className="input pl-10" /></div>
            <select value={typeFilter} onChange={e => { setTypeFilter(e.target.value); setPage(1); }} className="input w-auto"><option value="">All Types</option><option value="Security">Security</option><option value="Distribution">Distribution</option></select>
          </div>
        </div>
      </div>

      <div className="card">
        {isLoading ? <div className="card-body flex items-center justify-center py-12"><Loader2 className="w-8 h-8 animate-spin text-primary-600" /></div> : (
          <>
            <div className="table-container">
              <table className="table">
                <thead><tr><th>Name</th><th>SAM Account</th><th>Type</th><th>Scope</th><th>Members</th><th>Description</th><th className="w-24">Actions</th></tr></thead>
                <tbody>
                  {groups.length === 0 ? <tr><td colSpan={7} className="text-center py-12 text-dark-400">No groups found</td></tr> : groups.map((g: ADGroup) => (
                    <tr key={g.id}>
                      <td className="font-medium">{g.name}</td>
                      <td className="font-mono">{g.sam_account_name}</td>
                      <td><span className="badge-primary">{g.group_type || '—'}</span></td>
                      <td><span className="badge-info">{g.group_scope || '—'}</span></td>
                      <td className="text-sm text-dark-500">{(g.members || []).length} members</td>
                      <td className="text-sm text-dark-500 truncate max-w-[200px]">{g.description || '—'}</td>
                      <td><div className="flex items-center gap-1"><button className="p-1.5 rounded-lg text-primary-600 hover:bg-primary-100" title="Manage Members"><UserPlus className="w-4 h-4" /></button><button className="p-1.5 rounded-lg text-red-600 hover:bg-red-100" title="Remove Member"><UserMinus className="w-4 h-4" /></button></div></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {totalPages > 1 && <div className="card-footer flex items-center justify-between"><div className="text-sm text-dark-500">Showing {(page - 1) * pageSize + 1} to {Math.min(page * pageSize, total)} of {total} groups</div><div className="flex items-center gap-2"><button onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1} className="btn-secondary btn-sm"><ChevronLeft className="w-4 h-4" /></button><span className="px-3 text-sm text-dark-600">Page {page} of {totalPages}</span><button onClick={() => setPage(p => Math.min(totalPages, p + 1))} disabled={page === totalPages} className="btn-secondary btn-sm"><ChevronRight className="w-4 h-4" /></button></div></div>}
          </>
        )}
      </div>
    </div>
  )
}