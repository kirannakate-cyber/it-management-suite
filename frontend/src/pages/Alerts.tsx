import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { alertsApi } from '../services/api'
import { clsx } from 'clsx'
import { formatDistanceToNow } from 'date-fns'
import {
  AlertTriangle,
  Bell,
  CheckCircle,
  XCircle,
  Clock,
  Filter,
  Loader2,
  ChevronLeft,
  ChevronRight,
  AlertCircle,
  Info,
} from 'lucide-react'
import { Alert, AlertStatus, AlertSeverity } from '../types'
import toast from 'react-hot-toast'

const statusConfig: Record<AlertStatus, { label: string; color: string; icon: any }> = {
  active: { label: 'Active', color: 'danger', icon: AlertCircle },
  acknowledged: { label: 'Acknowledged', color: 'warning', icon: Clock },
  resolved: { label: 'Resolved', color: 'success', icon: CheckCircle },
  suppressed: { label: 'Suppressed', color: 'info', icon: Info },
}

const severityConfig: Record<AlertSeverity, { label: string; color: string }> = {
  critical: { label: 'Critical', color: 'danger' },
  warning: { label: 'Warning', color: 'warning' },
  info: { label: 'Info', color: 'info' },
}

export default function Alerts() {
  const queryClient = useQueryClient()
  const [page, setPage] = useState(1)
  const [pageSize] = useState(50)
  const [statusFilter, setStatusFilter] = useState<AlertStatus | ''>('')
  const [severityFilter, setSeverityFilter] = useState<AlertSeverity | ''>('')
  const [hours, setHours] = useState(24)

  const { data, isLoading } = useQuery({
    queryKey: ['alerts', { page, pageSize, status: statusFilter, severity: severityFilter, hours }],
    queryFn: () => alertsApi.list({ page, page_size: pageSize, status: statusFilter, severity: severityFilter, hours }),
    placeholderData: (previousData) => previousData,
  })

  const acknowledgeMutation = useMutation({
    mutationFn: (id: string) => alertsApi.acknowledge(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['alerts'] })
      toast.success('Alert acknowledged')
    },
  })

  const resolveMutation = useMutation({
    mutationFn: (id: string) => alertsApi.resolve(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['alerts'] })
      toast.success('Alert resolved')
    },
  })

  const bulkAcknowledgeMutation = useMutation({
    mutationFn: (ids: string[]) => alertsApi.bulkAcknowledge(ids),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['alerts'] })
      toast.success('Alerts acknowledged')
    },
  })

  const alerts = data?.items || []
  const total = data?.total || 0
  const totalPages = data?.total_pages || 1
  const selectedAlerts = useState<string[]>([])

  const handleBulkAcknowledge = () => {
    if (selectedAlerts[0].length === 0) return
    bulkAcknowledgeMutation.mutate(selectedAlerts[0])
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-dark-900">Alerts</h1>
          <p className="text-dark-500">Monitor and manage system alerts</p>
        </div>
        <div className="flex items-center gap-2">
          {selectedAlerts[0].length > 0 && (
            <button
              onClick={handleBulkAcknowledge}
              disabled={bulkAcknowledgeMutation.isPending}
              className="btn-secondary btn-sm"
            >
              <CheckCircle className="w-4 h-4" />
              Acknowledge Selected ({selectedAlerts[0].length})
            </button>
          )}
        </div>
      </div>

      {/* Filters */}
      <div className="card">
        <div className="card-body">
          <form className="flex flex-wrap gap-4">
            <select
              value={statusFilter}
              onChange={(e) => { setStatusFilter(e.target.value as AlertStatus); setPage(1); }}
              className="input w-auto min-w-[150px]"
            >
              <option value="">All Status</option>
              <option value="active">Active</option>
              <option value="acknowledged">Acknowledged</option>
              <option value="resolved">Resolved</option>
              <option value="suppressed">Suppressed</option>
            </select>
            <select
              value={severityFilter}
              onChange={(e) => { setSeverityFilter(e.target.value as AlertSeverity); setPage(1); }}
              className="input w-auto min-w-[150px]"
            >
              <option value="">All Severity</option>
              <option value="critical">Critical</option>
              <option value="warning">Warning</option>
              <option value="info">Info</option>
            </select>
            <select
              value={hours}
              onChange={(e) => { setHours(Number(e.target.value)); setPage(1); }}
              className="input w-auto"
            >
              <option value={1}>Last Hour</option>
              <option value={6}>Last 6 Hours</option>
              <option value={24}>Last 24 Hours</option>
              <option value={168}>Last Week</option>
            </select>
          </form>
        </div>
      </div>

      {/* Table */}
      <div className="card">
        {isLoading ? (
          <div className="card-body flex items-center justify-center py-12">
            <Loader2 className="w-8 h-8 animate-spin text-primary-600" />
          </div>
        ) : (
          <>
            <div className="table-container">
              <table className="table">
                <thead>
                  <tr>
                    <th className="w-12"><input type="checkbox" onChange={(e) => {
                      if (e.target.checked) {
                        selectedAlerts[1](alerts.map(a => a.id))
                      } else {
                        selectedAlerts[1]([])
                      }
                    }} /></th>
                    <th>Severity</th>
                    <th>Status</th>
                    <th>Message</th>
                    <th>Computer</th>
                    <th>Value</th>
                    <th>Threshold</th>
                    <th>Created</th>
                    <th className="w-24">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {alerts.length === 0 ? (
                    <tr>
                      <td colSpan={9} className="text-center py-12 text-dark-400">No alerts found</td>
                    </tr>
                  ) : (
                    alerts.map((alert: Alert) => {
                      const status = statusConfig[alert.status]
                      const severity = severityConfig[alert.severity]
                      const StatusIcon = status.icon

                      return (
                        <tr key={alert.id}>
                          <td>
                            <input
                              type="checkbox"
                              checked={selectedAlerts[0].includes(alert.id)}
                              onChange={(e) => {
                                if (e.target.checked) {
                                  selectedAlerts[1]([...selectedAlerts[0], alert.id])
                                } else {
                                  selectedAlerts[1](selectedAlerts[0].filter(id => id !== alert.id))
                                }
                              }}
                              className="w-4 h-4 rounded border-dark-300"
                            />
                          </td>
                          <td>
                            <span className={clsx('badge', getColorClass(severity.color))}>
                              {severity.label}
                            </span>
                          </td>
                          <td>
                            <span className={clsx('inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium', getColorClass(status.color))}>
                              <StatusIcon className="w-3 h-3" />
                              {status.label}
                            </span>
                          </td>
                          <td className="max-w-xs truncate font-medium">{alert.message}</td>
                          <td>{alert.computer?.hostname || '—'}</td>
                          <td className="font-mono">{alert.current_value !== null ? alert.current_value.toFixed(1) : '—'}</td>
                          <td className="font-mono">{alert.threshold_value !== null ? alert.threshold_value.toFixed(1) : '—'}</td>
                          <td className="text-sm text-dark-500">{formatDistanceToNow(new Date(alert.created_at), { addSuffix: true })}</td>
                          <td>
                            <div className="flex items-center gap-1">
                              {alert.status === 'active' && (
                                <>
                                  <button
                                    onClick={() => acknowledgeMutation.mutate(alert.id)}
                                    disabled={acknowledgeMutation.isPending}
                                    className="p-1.5 rounded-lg text-yellow-600 hover:bg-yellow-100 transition-colors"
                                    title="Acknowledge"
                                  >
                                    <Clock className="w-4 h-4" />
                                  </button>
                                  <button
                                    onClick={() => resolveMutation.mutate(alert.id)}
                                    disabled={resolveMutation.isPending}
                                    className="p-1.5 rounded-lg text-green-600 hover:bg-green-100 transition-colors"
                                    title="Resolve"
                                  >
                                    <CheckCircle className="w-4 h-4" />
                                  </button>
                                </>
                              )}
                              {alert.status === 'acknowledged' && (
                                <button
                                  onClick={() => resolveMutation.mutate(alert.id)}
                                  disabled={resolveMutation.isPending}
                                  className="p-1.5 rounded-lg text-green-600 hover:bg-green-100 transition-colors"
                                  title="Resolve"
                                >
                                  <CheckCircle className="w-4 h-4" />
                                </button>
                              )}
                            </div>
                          </td>
                        </tr>
                      )
                    })
                  )}
                </tbody>
              </table>
            </div>

            {/* Pagination */}
            {totalPages > 1 && (
              <div className="card-footer flex items-center justify-between">
                <div className="text-sm text-dark-500">
                  Showing {(page - 1) * pageSize + 1} to {Math.min(page * pageSize, total)} of {total} alerts
                </div>
                <div className="flex items-center gap-2">
                  <button onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1} className="btn-secondary btn-sm">
                    <ChevronLeft className="w-4 h-4" />
                  </button>
                  <span className="px-3 text-sm text-dark-600">Page {page} of {totalPages}</span>
                  <button onClick={() => setPage(p => Math.min(totalPages, p + 1))} disabled={page === totalPages} className="btn-secondary btn-sm">
                    <ChevronRight className="w-4 h-4" />
                  </button>
                </div>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  )
}

function getColorClass(color: string) {
  const colors = {
    primary: 'bg-primary-100 text-primary-700',
    success: 'bg-green-100 text-green-700',
    warning: 'bg-yellow-100 text-yellow-700',
    danger: 'bg-red-100 text-red-700',
    info: 'bg-blue-100 text-blue-700',
  }
  return colors[color as keyof typeof colors] || colors.primary
}