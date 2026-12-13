import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { packagesApi } from '../services/api'
import { clsx } from 'clsx'
import { PackageType } from '../types'
import { Package, Plus, Search, Download, Loader2, Edit, Trash2, FileText, ChevronLeft, ChevronRight } from 'lucide-react'
import toast from 'react-hot-toast'

export default function Packages() {
  const queryClient = useQueryClient()
  const [page, setPage] = useState(1)
  const [pageSize] = useState(20)
  const [search, setSearch] = useState('')
  const [typeFilter, setTypeFilter] = useState<PackageType | ''>('')
  const [showCreateModal, setShowCreateModal] = useState(false)

  const { data, isLoading } = useQuery({
    queryKey: ['packages', { page, pageSize, search, type: typeFilter }],
    queryFn: () => packagesApi.list({ page, page_size: pageSize, search, package_type: typeFilter }),
    placeholderData: (previousData) => previousData,
  })

  const deleteMutation = useMutation({
    mutationFn: (id: string) => packagesApi.delete(id),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['packages'] }); toast.success('Package deleted') },
  })

  const packages = data?.items || []
  const total = data?.total || 0
  const totalPages = data?.total_pages || 1

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-dark-900">Software Packages</h1>
          <p className="text-dark-500">Manage software packages for deployment</p>
        </div>
        <button onClick={() => setShowCreateModal(true)} className="btn-primary"><Plus className="w-4 h-4" /> Add Package</button>
      </div>

      <div className="card">
        <div className="card-body">
          <div className="flex flex-wrap gap-4">
            <div className="relative flex-1 min-w-[250px]"><Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-400" /><input type="search" placeholder="Search packages..." value={search} onChange={e => setSearch(e.target.value)} className="input pl-10" /></div>
            <select value={typeFilter} onChange={e => { setTypeFilter(e.target.value as PackageType); setPage(1); }} className="input w-auto"><option value="">All Types</option><option value="msi">MSI</option><option value="exe">EXE</option><option value="powershell">PowerShell</option><option value="script">Script</option><option value="zip">ZIP</option></select>
          </div>
        </div>
      </div>

      <div className="card">
        {isLoading ? <div className="card-body flex items-center justify-center py-12"><Loader2 className="w-8 h-8 animate-spin text-primary-600" /></div> : (
          <>
            <div className="table-container">
              <table className="table">
                <thead><tr><th>Name</th><th>Version</th><th>Type</th><th>Category</th><th>Architecture</th><th>Size</th><th>Commands</th><th className="w-24">Actions</th></tr></thead>
                <tbody>
                  {packages.length === 0 ? <tr><td colSpan={8} className="text-center py-12 text-dark-400">No packages found</td></tr> : packages.map((p: any) => (
                    <tr key={p.id}>
                      <td className="font-medium">{p.name}</td><td>{p.version}</td>
                      <td><span className="badge-primary">{p.package_type.toUpperCase()}</span></td>
                      <td>{p.category || '—'}</td><td>{p.architecture || '—'}</td>
                      <td>{p.file_size_mb ? `${p.file_size_mb} MB` : '—'}</td>
                      <td className="text-sm text-dark-500">{p.install_command ? 'Custom' : 'Default'}</td>
                      <td><div className="flex items-center gap-1"><button className="p-1.5 rounded-lg text-dark-400 hover:bg-dark-100"><FileText className="w-4 h-4" /></button><button onClick={() => deleteMutation.mutate(p.id)} disabled={deleteMutation.isPending} className="p-1.5 rounded-lg text-red-600 hover:bg-red-100"><Trash2 className="w-4 h-4" /></button></div></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {totalPages > 1 && <div className="card-footer flex items-center justify-between"><div className="text-sm text-dark-500">Showing {(page - 1) * pageSize + 1} to {Math.min(page * pageSize, total)} of {total} packages</div><div className="flex items-center gap-2"><button onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1} className="btn-secondary btn-sm"><ChevronLeft className="w-4 h-4" /></button><span className="px-3 text-sm text-dark-600">Page {page} of {totalPages}</span><button onClick={() => setPage(p => Math.min(totalPages, p + 1))} disabled={page === totalPages} className="btn-secondary btn-sm"><ChevronRight className="w-4 h-4" /></button></div></div>}
          </>
        )}
      </div>
    </div>
  )
}