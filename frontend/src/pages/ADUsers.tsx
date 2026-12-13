import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { adUsersApi } from '../services/api'
import { clsx } from 'clsx'
import { formatDistanceToNow, format } from 'date-fns'
import { Users, Search, Loader2, ChevronLeft, ChevronRight, Key, Lock, UserCheck, UserX, AlertCircle, Download, Upload } from 'lucide-react'
import { ADUser } from '../types'
import toast from 'react-hot-toast'

export default function ADUsers() {
  const queryClient = useQueryClient()
  const [page, setPage] = useState(1)
  const [pageSize] = useState(50)
  const [search, setSearch] = useState('')
  const [enabledFilter, setEnabledFilter] = useState<'true' | 'false' | ''>('')

  const { data, isLoading } = useQuery({
    queryKey: ['adUsers', { page, pageSize, search, enabled: enabledFilter }],
    queryFn: () => adUsersApi.list({ page, page_size: pageSize, search, is_enabled: enabledFilter === 'true' ? true : enabledFilter === 'false' ? false : undefined }),
    placeholderData: (previousData) => previousData,
  })

  const resetPasswordMutation = useMutation({
    mutationFn: ({ id, password }: { id: string; password: string }) => adUsersApi.resetPassword(id, password),
    onSuccess: () => toast.success('Password reset initiated'),
    onError: () => toast.error('Failed to reset password'),
  })

  const unlockMutation = useMutation({
    mutationFn: (id: string) => adUsersApi.unlock(id),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['adUsers'] }); toast.success('Account unlocked') },
  })

  const disableMutation = useMutation({
    mutationFn: (id: string) => adUsersApi.disable(id),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['adUsers'] }); toast.success('Account disabled') },
  })

  const enableMutation = useMutation({
    mutationFn: (id: string) => adUsersApi.enable(id),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['adUsers'] }); toast.success('Account enabled') },
  })

  const users = data?.items || []
  const total = data?.total || 0
  const totalPages = data?.total_pages || 1

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-dark-900">Active Directory Users</h1>
          <p className="text-dark-500">Manage AD user accounts</p>
        </div>
        <div className="flex gap-2">
          <button className="btn-secondary"><Download className="w-4 h-4" /> Export</button>
          <button className="btn-primary"><Upload className="w-4 h-4" /> Bulk Import</button>
        </div>
      </div>

      <div className="card">
        <div className="card-body">
          <div className="flex flex-wrap gap-4">
            <div className="relative flex-1 min-w-[250px]"><Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-400" /><input type="search" placeholder="Search name, username, email..." value={search} onChange={e => setSearch(e.target.value)} className="input pl-10" /></div>
            <select value={enabledFilter} onChange={e => { setEnabledFilter(e.target.value as any); setPage(1); }} className="input w-auto"><option value="">All</option><option value="true">Enabled</option><option value="false">Disabled</option></select>
          </div>
        </div>
      </div>

      <div className="card">
        {isLoading ? <div className="card-body flex items-center justify-center py-12"><Loader2 className="w-8 h-8 animate-spin text-primary-600" /></div> : (
          <>
            <div className="table-container">
              <table className="table">
                <thead><tr><th>Display Name</th><th>Username</th><th>Email</th><th>Department</th><th>Status</th><th>Locked</th><th>Last Logon</th><th className="w-32">Actions</th></tr></thead>
                <tbody>
                  {users.length === 0 ? <tr><td colSpan={8} className="text-center py-12 text-dark-400">No users found</td></tr> : users.map((u: ADUser) => (
                    <tr key={u.id}>
                      <td className="font-medium">{u.display_name || '—'}</td>
                      <td className="font-mono">{u.sam_account_name}</td>
                      <td>{u.email || '—'}</td>
                      <td>{u.department || '—'}</td>
                      <td><span className={clsx('inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium', u.is_enabled ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700')}>{u.is_enabled ? <UserCheck className="w-3 h-3" /> : <UserX className="w-3 h-3" />} {u.is_enabled ? 'Enabled' : 'Disabled'}</span></td>
                      <td>{u.is_locked ? <span className="badge-danger flex items-center gap-1"><AlertCircle className="w-3 h-3" /> Locked</span> : <span className="badge-success"><UserCheck className="w-3 h-3" /> OK</span>}</td>
                      <td className="text-sm text-dark-500">{u.last_logon_timestamp ? formatDistanceToNow(new Date(u.last_logon_timestamp), { addSuffix: true }) : 'Never'}</td>
                      <td>
                        <div className="flex items-center gap-1">
                          {!u.is_enabled && <button onClick={() => enableMutation.mutate(u.id)} disabled={enableMutation.isPending} className="p-1.5 rounded-lg text-green-600 hover:bg-green-100" title="Enable"><UserCheck className="w-4 h-4" /></button>}
                          {u.is_enabled && <button onClick={() => disableMutation.mutate(u.id)} disabled={disableMutation.isPending} className="p-1.5 rounded-lg text-red-600 hover:bg-red-100" title="Disable"><UserX className="w-4 h-4" /></button>}
                          {u.is_locked && <button onClick={() => unlockMutation.mutate(u.id)} disabled={unlockMutation.isPending} className="p-1.5 rounded-lg text-blue-600 hover:bg-blue-100" title="Unlock"><Lock className="w-4 h-4" /></button>}
                          <button onClick={() => { const pwd = prompt('New password:'); if (pwd) resetPasswordMutation.mutate({ id: u.id, password: pwd }) }} disabled={resetPasswordMutation.isPending} className="p-1.5 rounded-lg text-primary-600 hover:bg-primary-100" title="Reset Password"><Key className="w-4 h-4" /></button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {totalPages > 1 && <div className="card-footer flex items-center justify-between"><div className="text-sm text-dark-500">Showing {(page - 1) * pageSize + 1} to {Math.min(page * pageSize, total)} of {total} users</div><div className="flex items-center gap-2"><button onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1} className="btn-secondary btn-sm"><ChevronLeft className="w-4 h-4" /></button><span className="px-3 text-sm text-dark-600">Page {page} of {totalPages}</span><button onClick={() => setPage(p => Math.min(totalPages, p + 1))} disabled={page === totalPages} className="btn-secondary btn-sm"><ChevronRight className="w-4 h-4" /></button></div></div>}
          </>
        )}
      </div>
    </div>
  )
}