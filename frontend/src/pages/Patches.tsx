import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { patchesApi } from '../services/api'
import { clsx } from 'clsx'
import { RefreshCw, AlertTriangle, CheckCircle, Loader2, Search, ChevronLeft, ChevronRight } from 'lucide-react'
import { UpdateClassification, UpdateStatus } from '../types'

const tabs = [
  { id: 'updates', label: 'Windows Updates', icon: RefreshCw },
  { id: 'deployments', label: 'Patch Deployments', icon: AlertTriangle },
  { id: 'wsus', label: 'WSUS', icon: Database },
  { id: 'builds', label: 'Windows Builds', icon: CheckCircle },
  { id: 'upgrades', label: 'Win 11 Upgrades', icon: Loader2 },
]

export default function Patches() {
  const [activeTab, setActiveTab] = useState('updates')
  const [page, setPage] = useState(1)
  const [pageSize] = useState(20)
  const [search, setSearch] = useState('')
  const [classificationFilter, setClassificationFilter] = useState<UpdateClassification | ''>('')

  const { data: compliance } = useQuery({
    queryKey: ['patches', 'compliance'],
    queryFn: () => patchesApi.updates.compliance(),
    refetchInterval: 60000,
  })

  const { data: updates } = useQuery({
    queryKey: ['patches', 'updates', { page, pageSize, search, classification: classificationFilter }],
    queryFn: () => patchesApi.updates.list({ page, page_size: pageSize, search, classification: classificationFilter }),
    placeholderData: (previousData) => previousData,
    enabled: activeTab === 'updates',
  })

  const { data: deployments } = useQuery({
    queryKey: ['patches', 'deployments', { page, pageSize }],
    queryFn: () => patchesApi.deployments.list({ page, page_size: pageSize }),
    placeholderData: (previousData) => previousData,
    enabled: activeTab === 'deployments',
  })

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-dark-900">Windows Patch Management</h1>
          <p className="text-dark-500">Manage Windows updates and patch deployments</p>
        </div>
        <div className="flex gap-2">
          <button className="btn-secondary"><RefreshCw className="w-4 h-4" /> Sync Updates</button>
          <button className="btn-primary"><AlertTriangle className="w-4 h-4" /> New Deployment</button>
        </div>
      </div>

      {compliance && (
        <div className="grid grid-cols-1 sm:grid-cols-4 gap-4 mb-6">
          <StatCard label="Computers" value={compliance.computers} color="primary" />
          <StatCard label="Compliance" value={`${compliance.compliance_percentage}%`} color={compliance.compliance_percentage >= 90 ? 'success' : compliance.compliance_percentage >= 70 ? 'warning' : 'danger'} />
          <StatCard label="Total Patches" value={compliance.total_patches} color="info" />
          <StatCard label="Missing Critical" value={compliance.missing_critical} color={compliance.missing_critical > 0 ? 'danger' : 'success'} />
        </div>
      )}

      {/* Tabs */}
      <div className="card">
        <div className="border-b border-dark-200">
          <nav className="flex gap-1 px-4 overflow-x-auto" aria-label="Patch tabs">
            {tabs.map(tab => (
              <button
                key={tab.id}
                onClick={() => { setActiveTab(tab.id); setPage(1); }}
                className={clsx(
                  'flex items-center gap-2 px-4 py-3 text-sm font-medium border-b-2 -mb-px whitespace-nowrap transition-colors',
                  activeTab === tab.id
                    ? 'border-primary-600 text-primary-600'
                    : 'border-transparent text-dark-500 hover:text-dark-700 hover:bg-dark-50'
                )}
              >
                <tab.icon className="w-4 h-4" />
                {tab.label}
              </button>
            ))}
          </nav>
        </div>

        <div className="card-body">
          {activeTab === 'updates' && <UpdatesTab updates={updates} search={search} setSearch={setSearch} classificationFilter={classificationFilter} setClassificationFilter={setClassificationFilter} page={page} setPage={setPage} pageSize={pageSize} />}
          {activeTab === 'deployments' && <DeploymentsTab deployments={deployments} page={page} setPage={setPage} pageSize={pageSize} />}
          {activeTab === 'wsus' && <WSUSTab />}
          {activeTab === 'builds' && <BuildsTab />}
          {activeTab === 'upgrades' && <UpgradesTab />}
        </div>
      </div>
    </div>
  )
}

function UpdatesTab({ updates, search, setSearch, classificationFilter, setClassificationFilter, page, setPage, pageSize }: any) {
  const items = updates?.items || []
  const total = updates?.total || 0
  const totalPages = updates?.total_pages || 1

  return (
    <>
      <div className="flex flex-wrap gap-4 mb-4">
        <div className="relative flex-1 min-w-[250px]"><Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-400" /><input type="search" placeholder="Search updates..." value={search} onChange={e => { setSearch(e.target.value); setPage(1); }} className="input pl-10" /></div>
        <select value={classificationFilter} onChange={e => { setClassificationFilter(e.target.value as any); setPage(1); }} className="input w-auto"><option value="">All Classifications</option><option value="critical">Critical</option><option value="security">Security</option><option value="definition">Definition</option><option value="driver">Driver</option><option value="update">Update</option></select>
      </div>
      <div className="table-container">
        <table className="table"><thead><tr><th>Title</th><th>ID</th><th>Classification</th><th>Severity</th><th>Size</th><th>Released</th><th>Reboot</th></tr></thead>
        <tbody>
          {items.length === 0 ? <tr><td colSpan={7} className="text-center py-12 text-dark-400">No updates found</td></tr> : items.map((u: any) => (
            <tr key={u.id}>
              <td className="font-medium max-w-[300px] truncate">{u.title}</td>
              <td className="font-mono">{u.update_id}</td>
              <td><span className="badge-primary">{u.classification}</span></td>
              <td><span className={clsx('badge', u.severity === 'Critical' ? 'bg-red-100 text-red-700' : u.severity === 'Important' ? 'bg-orange-100 text-orange-700' : 'bg-blue-100 text-blue-700')}>{u.severity || '—'}</span></td>
              <td>{u.size_mb ? `${u.size_mb} MB` : '—'}</td>
              <td>{u.release_date ? new Date(u.release_date).toLocaleDateString() : '—'}</td>
              <td>{u.requires_reboot ? 'Yes' : 'No'}</td>
            </tr>
          ))}
        </tbody>
      </table></div>
      {totalPages > 1 && <div className="card-footer flex items-center justify-between"><div className="text-sm text-dark-500">Showing {(page - 1) * pageSize + 1} to {Math.min(page * pageSize, total)} of {total} updates</div><div className="flex items-center gap-2"><button onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1} className="btn-secondary btn-sm"><ChevronLeft className="w-4 h-4" /></button><span className="px-3 text-sm text-dark-600">Page {page} of {totalPages}</span><button onClick={() => setPage(p => Math.min(totalPages, p + 1))} disabled={page === totalPages} className="btn-secondary btn-sm"><ChevronRight className="w-4 h-4" /></button></div></div>}
    </>
  )
}

function DeploymentsTab({ deployments, page, setPage, pageSize }: any) {
  const items = deployments?.items || []
  const total = deployments?.total || 0
  const totalPages = deployments?.total_pages || 1

  return (
    <>
      <div className="table-container">
        <table className="table"><thead><tr><th>Name</th><th>Status</th><th>Targets</th><th>Schedule</th><th>Started</th><th>Completed</th></tr></thead>
        <tbody>
          {items.length === 0 ? <tr><td colSpan={6} className="text-center py-12 text-dark-400">No deployments</td></tr> : items.map((d: any) => (
            <tr key={d.id}>
              <td className="font-medium">{d.name}</td>
              <td><span className={clsx('badge', d.status === 'completed' ? 'bg-green-100 text-green-700' : d.status === 'failed' ? 'bg-red-100 text-red-700' : 'bg-yellow-100 text-yellow-700')}>{d.status}</span></td>
              <td>{d.target_ids?.length || 0} computers</td>
              <td>{d.schedule_at ? new Date(d.schedule_at).toLocaleString() : 'Manual'}</td>
              <td>{d.started_at ? new Date(d.started_at).toLocaleString() : '—'}</td>
              <td>{d.completed_at ? new Date(d.completed_at).toLocaleString() : '—'}</td>
            </tr>
          ))}
        </tbody>
      </table></div>
      {totalPages > 1 && <div className="card-footer flex items-center justify-between"><div className="text-sm text-dark-500">Page {page} of {totalPages}</div><div className="flex items-center gap-2"><button onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1} className="btn-secondary btn-sm"><ChevronLeft className="w-4 h-4" /></button><span className="px-3 text-sm text-dark-600">Page {page} of {totalPages}</span><button onClick={() => setPage(p => Math.min(totalPages, p + 1))} disabled={page === totalPages} className="btn-secondary btn-sm"><ChevronRight className="w-4 h-4" /></button></div></div>}
    </>
  )
}

function WSUSTab() {
  return <div className="card"><div className="card-body text-center py-12"><p className="text-dark-500">WSUS configuration - connect to WSUS API</p></div></div>
}

function BuildsTab() {
  return <div className="card"><div className="card-body text-center py-12"><p className="text-dark-500">Windows build compliance - connect to builds API</p></div></div>
}

function UpgradesTab() {
  return <div className="card"><div className="card-body text-center py-12"><p className="text-dark-500">Windows 11 upgrade management - connect to upgrades API</p></div></div>
}

function StatCard({ label, value, color }: any) {
  return (
    <div className="card">
      <div className="card-body text-center">
        <p className="text-sm font-medium text-dark-500">{label}</p>
        <p className={clsx('text-3xl font-bold mt-1', getColorClass(color).replace('bg-', 'text-'))}>{value}</p>
      </div>
    </div>
  )
}

function getColorClass(color: string) {
  const colors = { primary: 'bg-primary-100 text-primary-700', success: 'bg-green-100 text-green-700', warning: 'bg-yellow-100 text-yellow-700', danger: 'bg-red-100 text-red-700', info: 'bg-blue-100 text-blue-700' }
  return colors[color as keyof typeof colors] || colors.primary
}

import { Database } from 'lucide-react'