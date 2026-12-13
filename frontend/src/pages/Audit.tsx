import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { auditApi } from '../services/api'
import { clsx } from 'clsx'
import { formatDistanceToNow } from 'date-fns'
import { Terminal, Loader2, Search, ChevronLeft, ChevronRight, Clock, User, Database, Key, Download } from 'lucide-react'
import { AuditAction } from '../types'

const tabs = [
  { id: 'logs', label: 'Audit Logs', icon: Terminal },
  { id: 'changes', label: 'Change Logs', icon: Database },
  { id: 'sessions', label: 'Sessions', icon: Clock },
  { id: 'apiKeys', label: 'API Keys', icon: Key },
]

export default function Audit() {
  const [activeTab, setActiveTab] = useState('logs')
  const [page, setPage] = useState(1)
  const [pageSize] = useState(50)
  const [hours, setHours] = useState(24)

  const { data: logsData } = useQuery({
    queryKey: ['audit', 'logs', { page, pageSize, hours }],
    queryFn: () => auditApi.logs.list({ page, page_size: pageSize, hours }),
    placeholderData: (previousData) => previousData,
    enabled: activeTab === 'logs',
  })

  const { data: changesData } = useQuery({
    queryKey: ['audit', 'changes', { page, pageSize, hours }],
    queryFn: () => auditApi.changes.list({ page, page_size: pageSize, hours }),
    placeholderData: (previousData) => previousData,
    enabled: activeTab === 'changes',
  })

  const { data: sessionsData } = useQuery({
    queryKey: ['audit', 'sessions', { page, pageSize }],
    queryFn: () => auditApi.sessions.list({ page, page_size: pageSize }),
    placeholderData: (previousData) => previousData,
    enabled: activeTab === 'sessions',
  })

  const { data: apiKeysData } = useQuery({
    queryKey: ['audit', 'apiKeys'],
    queryFn: () => auditApi.apiKeys.list(),
    enabled: activeTab === 'apiKeys',
  })

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-dark-900">Audit & Compliance</h1>
          <p className="text-dark-500">Track system activity and changes</p>
        </div>
        {activeTab === 'apiKeys' && (
          <button className="btn-primary"><Plus className="w-4 h-4" /> Create API Key</button>
        )}
      </div>

      {/* Tabs */}
      <div className="card">
        <div className="border-b border-dark-200">
          <nav className="flex gap-1 px-4 overflow-x-auto" aria-label="Audit tabs">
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
          {activeTab === 'logs' && <AuditLogsTab logsData={logsData} page={page} setPage={setPage} pageSize={pageSize} hours={hours} setHours={setHours} />}
          {activeTab === 'changes' && <ChangesTab changesData={changesData} page={page} setPage={setPage} pageSize={pageSize} hours={hours} setHours={setHours} />}
          {activeTab === 'sessions' && <SessionsTab sessionsData={sessionsData} page={page} setPage={setPage} pageSize={pageSize} />}
          {activeTab === 'apiKeys' && <APIKeysTab apiKeysData={apiKeysData} />}
        </div>
      </div>
    </div>
  )
}

function AuditLogsTab({ logsData, page, setPage, pageSize, hours, setHours }: any) {
  const logs = logsData?.items || []
  const total = logsData?.total || 0
  const totalPages = logsData?.total_pages || 1

  return (
    <>
      <div className="flex flex-wrap gap-4 mb-4">
        <select value={hours} onChange={e => { setHours(Number(e.target.value)); setPage(1); }} className="input w-auto">
          <option value={1}>Last Hour</option>
          <option value={6}>Last 6 Hours</option>
          <option value={24}>Last 24 Hours</option>
          <option value={168}>Last Week</option>
        </select>
      </div>
      <div className="table-container">
        <table className="table"><thead><tr><th>Time</th><th>User</th><th>Action</th><th>Resource</th><th>Details</th><th>IP</th><th>Status</th></tr></thead>
        <tbody>
          {logs.length === 0 ? <tr><td colSpan={7} className="text-center py-12 text-dark-400">No audit logs</td></tr> : logs.map((log: any) => (
            <tr key={log.id}>
              <td className="text-sm text-dark-500">{formatDistanceToNow(new Date(log.timestamp), { addSuffix: true })}</td>
              <td>{log.user?.username || 'System'}</td>
              <td><span className="badge-primary">{log.action}</span></td>
              <td>{log.resource_type || '—'} {log.resource_id ? <span className="text-dark-400 ml-1">({log.resource_id.slice(0,8)})</span> : null}</td>
              <td className="max-w-[300px] truncate">{log.description || '—'}</td>
              <td className="font-mono text-sm">{log.ip_address || '—'}</td>
              <td><span className={clsx('badge', log.success ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700')}>{log.success ? 'Success' : 'Failed'}</span></td>
            </tr>
          ))}
        </tbody>
      </table></div>
      {totalPages > 1 && <div className="card-footer flex items-center justify-between"><div className="text-sm text-dark-500">Page {page} of {totalPages}</div><div className="flex items-center gap-2"><button onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1} className="btn-secondary btn-sm"><ChevronLeft className="w-4 h-4" /></button><span className="px-3 text-sm text-dark-600">Page {page} of {totalPages}</span><button onClick={() => setPage(p => Math.min(totalPages, p + 1))} disabled={page === totalPages} className="btn-secondary btn-sm"><ChevronRight className="w-4 h-4" /></button></div></div>}
    </>
  )
}

function ChangesTab({ changesData, page, setPage, pageSize, hours, setHours }: any) {
  const changes = changesData?.items || []
  const total = changesData?.total || 0
  const totalPages = changesData?.total_pages || 1

  return (
    <>
      <div className="flex flex-wrap gap-4 mb-4">
        <select value={hours} onChange={e => { setHours(Number(e.target.value)); setPage(1); }} className="input w-auto">
          <option value={1}>Last Hour</option>
          <option value={6}>Last 6 Hours</option>
          <option value={24}>Last 24 Hours</option>
          <option value={168}>Last Week</option>
        </select>
      </div>
      <div className="table-container">
        <table className="table"><thead><tr><th>Time</th><th>Computer</th><th>Type</th><th>Category</th><th>Field</th><th>Old Value</th><th>New Value</th><th>Source</th></tr></thead>
        <tbody>
          {changes.length === 0 ? <tr><td colSpan={8} className="text-center py-12 text-dark-400">No changes</td></tr> : changes.map((c: any) => (
            <tr key={c.id}>
              <td className="text-sm text-dark-500">{formatDistanceToNow(new Date(c.timestamp), { addSuffix: true })}</td>
              <td>{c.computer?.hostname || '—'}</td>
              <td><span className="badge-primary">{c.change_type}</span></td>
              <td>{c.category}</td>
              <td className="font-mono text-sm">{c.field_name || '—'}</td>
              <td className="max-w-[150px] truncate font-mono text-sm">{c.old_value || '—'}</td>
              <td className="max-w-[150px] truncate font-mono text-sm">{c.new_value || '—'}</td>
              <td><span className="badge-info">{c.source}</span></td>
            </tr>
          ))}
        </tbody>
      </table></div>
      {totalPages > 1 && <div className="card-footer flex items-center justify-between"><div className="text-sm text-dark-500">Page {page} of {totalPages}</div><div className="flex items-center gap-2"><button onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1} className="btn-secondary btn-sm"><ChevronLeft className="w-4 h-4" /></button><span className="px-3 text-sm text-dark-600">Page {page} of {totalPages}</span><button onClick={() => setPage(p => Math.min(totalPages, p + 1))} disabled={page === totalPages} className="btn-secondary btn-sm"><ChevronRight className="w-4 h-4" /></button></div></div>}
    </>
  )
}

function SessionsTab({ sessionsData, page, setPage, pageSize }: any) {
  const sessions = sessionsData?.items || []
  const total = sessionsData?.total || 0
  const totalPages = sessionsData?.total_pages || 1

  return (
    <div className="table-container">
      <table className="table"><thead><tr><th>User</th><th>IP</th><th>Location</th><th>Started</th><th>Duration</th><th>Status</th><th className="w-16">Actions</th></tr></thead>
      <tbody>
        {sessions.length === 0 ? <tr><td colSpan={7} className="text-center py-12 text-dark-400">No sessions</td></tr> : sessions.map((s: any) => (
          <tr key={s.id}>
            <td>{s.user?.username || '—'}</td>
            <td className="font-mono">{s.ip_address || '—'}</td>
            <td>{s.location || '—'}</td>
            <td className="text-sm text-dark-500">{formatDistanceToNow(new Date(s.started_at), { addSuffix: true })}</td>
            <td>{s.duration_seconds ? `${Math.floor(s.duration_seconds / 60)}m` : 'Active'}</td>
            <td><span className={clsx('badge', s.is_active ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-700')}>{s.is_active ? 'Active' : 'Ended'}</span></td>
            <td>{s.is_active && <button className="p-1.5 rounded-lg text-red-600 hover:bg-red-100" title="Terminate"><XCircle className="w-4 h-4" /></button>}</td>
          </tr>
        ))}
      </tbody>
    </table>
    {totalPages > 1 && <div className="card-footer flex items-center justify-between"><div className="text-sm text-dark-500">Page {page} of {totalPages}</div><div className="flex items-center gap-2"><button onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1} className="btn-secondary btn-sm"><ChevronLeft className="w-4 h-4" /></button><span className="px-3 text-sm text-dark-600">Page {page} of {totalPages}</span><button onClick={() => setPage(p => Math.min(totalPages, p + 1))} disabled={page === totalPages} className="btn-secondary btn-sm"><ChevronRight className="w-4 h-4" /></button></div></div>}
    </div>
  )
}

function APIKeysTab({ apiKeysData }: any) {
  const keys = apiKeysData?.items || []

  return (
    <div>
      <div className="table-container">
        <table className="table"><thead><tr><th>Name</th><th>Prefix</th><th>User</th><th>Permissions</th><th>Rate Limit</th><th>Expires</th><th>Status</th><th className="w-16">Actions</th></tr></thead>
        <tbody>
          {keys.length === 0 ? <tr><td colSpan={8} className="text-center py-12 text-dark-400">No API keys</td></tr> : keys.map((k: any) => (
            <tr key={k.id}>
              <td className="font-medium">{k.name}</td>
              <td className="font-mono">{k.key_prefix}...</td>
              <td>{k.user?.username || '—'}</td>
              <td>{(k.permissions || []).length} permissions</td>
              <td>{k.rate_limit}/hr</td>
              <td>{k.expires_at ? new Date(k.expires_at).toLocaleDateString() : 'Never'}</td>
              <td><span className={clsx('badge', k.is_active ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-700')}>{k.is_active ? 'Active' : 'Revoked'}</span></td>
              <td><button className="p-1.5 rounded-lg text-red-600 hover:bg-red-100" title="Revoke"><Trash2 className="w-4 h-4" /></button></td>
            </tr>
          ))}
        </tbody>
      </table></div>
    </div>
  )
}

import { XCircle, Trash2, Plus } from 'lucide-react'