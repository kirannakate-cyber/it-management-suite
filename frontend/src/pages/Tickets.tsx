import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { ticketsApi } from '../services/api'
import { clsx } from 'clsx'
import { formatDistanceToNow } from 'date-fns'
import { Ticket, Plus, Search, Loader2, ChevronLeft, ChevronRight, MessageSquare, User, Clock, AlertTriangle, Flag } from 'lucide-react'
import { TicketStatus, TicketPriority } from '../types'
import toast from 'react-hot-toast'

const statusConfig: Record<TicketStatus, { label: string; color: string; icon: any }> = {
  open: { label: 'Open', color: 'primary', icon: MessageSquare },
  in_progress: { label: 'In Progress', color: 'warning', icon: Clock },
  pending_user: { label: 'Pending User', color: 'info', icon: User },
  pending_vendor: { label: 'Pending Vendor', color: 'purple', icon: AlertTriangle },
  resolved: { label: 'Resolved', color: 'success', icon: Flag },
  closed: { label: 'Closed', color: 'gray', icon: Flag },
  reopened: { label: 'Reopened', color: 'warning', icon: AlertTriangle },
}

const priorityConfig: Record<TicketPriority, { label: string; color: string }> = {
  low: { label: 'Low', color: 'info' },
  medium: { label: 'Medium', color: 'warning' },
  high: { label: 'High', color: 'danger' },
  critical: { label: 'Critical', color: 'danger' },
  urgent: { label: 'Urgent', color: 'danger' },
}

export default function Tickets() {
  const queryClient = useQueryClient()
  const [page, setPage] = useState(1)
  const [pageSize] = useState(20)
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState<TicketStatus | ''>('')
  const [priorityFilter, setPriorityFilter] = useState<TicketPriority | ''>('')
  const [myTickets, setMyTickets] = useState(false)

  const { data: ticketsData } = useQuery({
    queryKey: ['tickets', { page, pageSize, search, status: statusFilter, priority: priorityFilter, my_tickets: myTickets }],
    queryFn: () => ticketsApi.list({ page, page_size: pageSize, search, status: statusFilter, priority: priorityFilter, my_tickets: myTickets }),
    placeholderData: (previousData) => previousData,
  })

  const { data: stats } = useQuery({
    queryKey: ['tickets', 'stats'],
    queryFn: () => ticketsApi.stats(),
    refetchInterval: 60000,
  })

  const tickets = ticketsData?.items || []
  const total = ticketsData?.total || 0
  const totalPages = ticketsData?.total_pages || 1

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-dark-900">Tickets</h1>
          <p className="text-dark-500">IT support ticket management</p>
        </div>
        <button className="btn-primary"><Plus className="w-4 h-4" /> New Ticket</button>
      </div>

      {stats && (
        <div className="grid grid-cols-1 sm:grid-cols-5 gap-4 mb-6">
          <StatCard label="Open" value={stats.by_status?.open || 0} color="primary" />
          <StatCard label="In Progress" value={stats.by_status?.in_progress || 0} color="warning" />
          <StatCard label="Resolved" value={stats.by_status?.resolved || 0} color="success" />
          <StatCard label="SLA Breaches" value={stats.sla_breaches || 0} color={stats.sla_breaches > 0 ? 'danger' : 'success'} />
          <StatCard label="Total" value={stats.total || 0} color="info" />
        </div>
      )}

      <div className="card">
        <div className="card-body">
          <div className="flex flex-wrap gap-4">
            <div className="relative flex-1 min-w-[250px]"><Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-400" /><input type="search" placeholder="Search tickets..." value={search} onChange={e => { setSearch(e.target.value); setPage(1); }} className="input pl-10" /></div>
            <select value={statusFilter} onChange={e => { setStatusFilter(e.target.value as any); setPage(1); }} className="input w-auto"><option value="">All Status</option><option value="open">Open</option><option value="in_progress">In Progress</option><option value="resolved">Resolved</option><option value="closed">Closed</option></select>
            <select value={priorityFilter} onChange={e => { setPriorityFilter(e.target.value as any); setPage(1); }} className="input w-auto"><option value="">All Priority</option><option value="low">Low</option><option value="medium">Medium</option><option value="high">High</option><option value="critical">Critical</option></select>
            <label className="flex items-center gap-2 cursor-pointer"><input type="checkbox" checked={myTickets} onChange={e => { setMyTickets(e.target.checked); setPage(1); }} className="w-4 h-4 rounded border-dark-300 text-primary-600 focus:ring-primary-500" /><span className="text-sm text-dark-700">My Tickets</span></label>
          </div>
        </div>
      </div>

      <div className="card">
        <div className="table-container">
          <table className="table"><thead><tr><th>#</th><th>Title</th><th>Status</th><th>Priority</th><th>Assignee</th><th>Created</th><th>Due Date</th><th className="w-16">Actions</th></tr></thead>
          <tbody>
            {tickets.length === 0 ? <tr><td colSpan={8} className="text-center py-12 text-dark-400">No tickets found</td></tr> : tickets.map((t: Ticket) => (
              <tr key={t.id}>
                <td className="font-mono text-dark-500">{t.ticket_number}</td>
                <td className="font-medium max-w-[300px] truncate">{t.title}</td>
                <td><span className={clsx('inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium', getColorClass(statusConfig[t.status]?.color || 'gray'))}>{statusConfig[t.status]?.icon && <statusConfig[t.status].icon className="w-3 h-3" />} {statusConfig[t.status]?.label || t.status}</span></td>
                <td><span className={clsx('badge', getColorClass(priorityConfig[t.priority]?.color || 'gray'))}>{priorityConfig[t.priority]?.label || t.priority}</span></td>
                <td>{t.assignee?.full_name || t.assignee?.username || 'Unassigned'}</td>
                <td className="text-sm text-dark-500">{formatDistanceToNow(new Date(t.created_at), { addSuffix: true })}</td>
                <td className="text-sm text-dark-500">{t.due_date ? formatDistanceToNow(new Date(t.due_date), { addSuffix: true }) : '—'}</td>
                <td><button className="p-1.5 rounded-lg text-dark-400 hover:bg-dark-100"><MessageSquare className="w-4 h-4" /></button></td>
              </tr>
            ))}
          </tbody>
        </table></div>
        {totalPages > 1 && <div className="card-footer flex items-center justify-between"><div className="text-sm text-dark-500">Showing {(page - 1) * pageSize + 1} to {Math.min(page * pageSize, total)} of {total} tickets</div><div className="flex items-center gap-2"><button onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1} className="btn-secondary btn-sm"><ChevronLeft className="w-4 h-4" /></button><span className="px-3 text-sm text-dark-600">Page {page} of {totalPages}</span><button onClick={() => setPage(p => Math.min(totalPages, p + 1))} disabled={page === totalPages} className="btn-secondary btn-sm"><ChevronRight className="w-4 h-4" /></button></div></div>}
      </div>
    </div>
  )
}

function StatCard({ label, value, color }: any) {
  return (
    <div className="card"><div className="card-body text-center"><p className="text-sm font-medium text-dark-500">{label}</p><p className={clsx('text-3xl font-bold mt-1', getColorClass(color).replace('bg-', 'text-'))}>{value}</p></div></div>
  )
}

function getColorClass(color: string) {
  const colors = { primary: 'bg-primary-100 text-primary-700', success: 'bg-green-100 text-green-700', warning: 'bg-yellow-100 text-yellow-700', danger: 'bg-red-100 text-red-700', info: 'bg-blue-100 text-blue-700', gray: 'bg-dark-100 text-dark-600', purple: 'bg-purple-100 text-purple-700' }
  return colors[color as keyof typeof colors] || colors.primary
}