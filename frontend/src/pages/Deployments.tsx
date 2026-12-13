import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { deploymentsApi, packagesApi } from '../services/api'
import { clsx } from 'clsx'
import { formatDistanceToNow } from 'date-fns'
import {
  Box,
  Plus,
  Play,
  CheckCircle,
  XCircle,
  RotateCcw,
  Loader2,
  ChevronLeft,
  ChevronRight,
  Eye,
  AlertTriangle,
  Clock,
} from 'lucide-react'
import { Deployment, DeploymentStatus, PaginatedResponse } from '../types'
import toast from 'react-hot-toast'

const statusConfig: Record<DeploymentStatus, { label: string; color: string; icon: any }> = {
  pending: { label: 'Pending', color: 'warning', icon: Clock },
  approved: { label: 'Approved', color: 'info', icon: CheckCircle },
  rejected: { label: 'Rejected', color: 'danger', icon: XCircle },
  in_progress: { label: 'In Progress', color: 'primary', icon: Loader2 },
  success: { label: 'Success', color: 'success', icon: CheckCircle },
  failed: { label: 'Failed', color: 'danger', icon: AlertTriangle },
  rolled_back: { label: 'Rolled Back', color: 'warning', icon: RotateCcw },
  cancelled: { label: 'Cancelled', color: 'info', icon: XCircle },
}

export default function Deployments() {
  const queryClient = useQueryClient()
  const [page, setPage] = useState(1)
  const [pageSize] = useState(20)
  const [statusFilter, setStatusFilter] = useState<DeploymentStatus | ''>('')
  const [showCreateModal, setShowCreateModal] = useState(false)
  const [formData, setFormData] = useState({ name: '', package_id: '', target_type: 'computers', target_ids: [] })

  const { data, isLoading } = useQuery({
    queryKey: ['deployments', { page, pageSize, status: statusFilter }],
    queryFn: () => deploymentsApi.list({ page, page_size: pageSize, status: statusFilter }),
    placeholderData: (previousData) => previousData,
  })

  const { data: packages } = useQuery({
    queryKey: ['packages', 'list', { page_size: 100 }],
    queryFn: () => packagesApi.list({ page_size: 100, is_active: true }),
  })

  const createMutation = useMutation({
    mutationFn: (data: any) => deploymentsApi.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['deployments'] })
      setShowCreateModal(false)
      setFormData({ name: '', package_id: '', target_type: 'computers', target_ids: [] })
      toast.success('Deployment created')
    },
    onError: () => toast.error('Failed to create deployment'),
  })

  const startMutation = useMutation({
    mutationFn: (id: string) => deploymentsApi.start(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['deployments'] })
      toast.success('Deployment started')
    },
    onError: () => toast.error('Failed to start deployment'),
  })

  const approveMutation = useMutation({
    mutationFn: (id: string) => deploymentsApi.approve(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['deployments'] })
      toast.success('Deployment approved')
    },
  })

  const cancelMutation = useMutation({
    mutationFn: (id: string) => deploymentsApi.cancel(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['deployments'] })
      toast.success('Deployment cancelled')
    },
  })

  const deployments = data?.items || []
  const total = data?.total || 0
  const totalPages = data?.total_pages || 1

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-dark-900">Deployments</h1>
          <p className="text-dark-500">Manage software deployments across your infrastructure</p>
        </div>
        <button onClick={() => setShowCreateModal(true)} className="btn-primary">
          <Plus className="w-4 h-4" />
          New Deployment
        </button>
      </div>

      {/* Filters */}
      <div className="card">
        <div className="card-body">
          <div className="flex flex-wrap gap-4">
            <select
              value={statusFilter}
              onChange={(e) => { setStatusFilter(e.target.value as DeploymentStatus); setPage(1); }}
              className="input w-auto min-w-[150px]"
            >
              <option value="">All Status</option>
              <option value="pending">Pending</option>
              <option value="approved">Approved</option>
              <option value="in_progress">In Progress</option>
              <option value="success">Success</option>
              <option value="failed">Failed</option>
              <option value="cancelled">Cancelled</option>
            </select>
          </div>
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
                    <th>Name</th>
                    <th>Package</th>
                    <th>Status</th>
                    <th>Type</th>
                    <th>Targets</th>
                    <th>Progress</th>
                    <th>Started</th>
                    <th>Completed</th>
                    <th className="w-32">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {deployments.length === 0 ? (
                    <tr>
                      <td colSpan={9} className="text-center py-12 text-dark-400">No deployments found</td>
                    </tr>
                  ) : (
                    deployments.map((deployment: Deployment) => {
                      const status = statusConfig[deployment.status]
                      const StatusIcon = status.icon
                      const taskSummary = deployment.task_summary || {}
                      const totalTasks = Object.values(taskSummary).reduce((a: number, b: number) => a + b, 0)
                      const successCount = taskSummary.success || 0
                      const progress = totalTasks > 0 ? Math.round((successCount / totalTasks) * 100) : 0

                      return (
                        <tr key={deployment.id}>
                          <td className="font-medium">{deployment.name}</td>
                          <td>{deployment.package?.name} v{deployment.package?.version}</td>
                          <td>
                            <span className={clsx('inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium', getColorClass(status.color))}>
                              <StatusIcon className="w-3 h-3" />
                              {status.label}
                            </span>
                          </td>
                          <td>{deployment.deployment_type}</td>
                          <td>{totalTasks} computers</td>
                          <td>
                            <div className="flex items-center gap-2">
                              <div className="flex-1 h-2 bg-dark-100 rounded-full overflow-hidden max-w-[100px]">
                                <div
                                  className={clsx('h-full rounded-full transition-all', getColorClass(status.color).replace('bg-', 'bg-').replace('text-', ''))}
                                  style={{ width: `${progress}%` }}
                                />
                              </div>
                              <span className="text-sm text-dark-500">{progress}%</span>
                            </div>
                          </td>
                          <td className="text-sm text-dark-500">
                            {deployment.started_at ? formatDistanceToNow(new Date(deployment.started_at), { addSuffix: true }) : '—'}
                          </td>
                          <td className="text-sm text-dark-500">
                            {deployment.completed_at ? formatDistanceToNow(new Date(deployment.completed_at), { addSuffix: true }) : '—'}
                          </td>
                          <td>
                            <div className="flex items-center gap-1">
                              <button onClick={() => navigate(`/deployments/${deployment.id}`)} className="p-1.5 rounded-lg text-dark-400 hover:bg-dark-100" title="View">
                                <Eye className="w-4 h-4" />
                              </button>
                              {deployment.status === 'pending' && !deployment.approval_required && (
                                <button onClick={() => startMutation.mutate(deployment.id)} disabled={startMutation.isPending} className="p-1.5 rounded-lg text-primary-600 hover:bg-primary-100" title="Start">
                                  <Play className="w-4 h-4" />
                                </button>
                              )}
                              {deployment.status === 'pending' && deployment.approval_required && (
                                <button onClick={() => approveMutation.mutate(deployment.id)} disabled={approveMutation.isPending} className="p-1.5 rounded-lg text-green-600 hover:bg-green-100" title="Approve">
                                  <CheckCircle className="w-4 h-4" />
                                </button>
                              )}
                              {['in_progress', 'pending', 'approved'].includes(deployment.status) && (
                                <button onClick={() => cancelMutation.mutate(deployment.id)} disabled={cancelMutation.isPending} className="p-1.5 rounded-lg text-red-600 hover:bg-red-100" title="Cancel">
                                  <XCircle className="w-4 h-4" />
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

            {totalPages > 1 && (
              <div className="card-footer flex items-center justify-between">
                <div className="text-sm text-dark-500">Showing {(page - 1) * pageSize + 1} to {Math.min(page * pageSize, total)} of {total} deployments</div>
                <div className="flex items-center gap-2">
                  <button onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1} className="btn-secondary btn-sm"><ChevronLeft className="w-4 h-4" /></button>
                  <span className="px-3 text-sm text-dark-600">Page {page} of {totalPages}</span>
                  <button onClick={() => setPage(p => Math.min(totalPages, p + 1))} disabled={page === totalPages} className="btn-secondary btn-sm"><ChevronRight className="w-4 h-4" /></button>
                </div>
              </div>
            )}
          </>
        )}
      </div>

      {/* Create Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50">
          <div className="bg-white rounded-xl shadow-xl w-full max-w-2xl animate-slide-in max-h-[90vh] overflow-y-auto">
            <div className="p-4 border-b border-dark-200 flex items-center justify-between">
              <h3 className="text-lg font-semibold text-dark-900">Create Deployment</h3>
              <button onClick={() => setShowCreateModal(false)} className="text-dark-400 hover:text-dark-600">✕</button>
            </div>
            <form onSubmit={(e) => { e.preventDefault(); createMutation.mutate(formData); }} className="p-4 space-y-4">
              <div>
                <label className="label">Deployment Name</label>
                <input value={formData.name} onChange={e => setFormData({...formData, name: e.target.value})} required className="input" placeholder="Enter deployment name" />
              </div>
              <div>
                <label className="label">Software Package</label>
                <select value={formData.package_id} onChange={e => setFormData({...formData, package_id: e.target.value})} required className="input">
                  <option value="">Select a package</option>
                  {packages?.items?.map((p: any) => <option key={p.id} value={p.id}>{p.name} v{p.version}</option>)}
                </select>
              </div>
              <div>
                <label className="label">Target Type</label>
                <select value={formData.target_type} onChange={e => setFormData({...formData, target_type: e.target.value})} className="input">
                  <option value="computers">Specific Computers</option>
                  <option value="group">Computer Group</option>
                </select>
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setShowCreateModal(false)} className="btn-secondary">Cancel</button>
                <button type="submit" disabled={createMutation.isPending} className="btn-primary">{createMutation.isPending ? 'Creating...' : 'Create Deployment'}</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}

function getColorClass(color: string) {
  const colors = { primary: 'bg-primary-100 text-primary-700', success: 'bg-green-100 text-green-700', warning: 'bg-yellow-100 text-yellow-700', danger: 'bg-red-100 text-red-700', info: 'bg-blue-100 text-blue-700' }
  return colors[color as keyof typeof colors] || colors.primary
}

import { useNavigate } from 'react-router-dom'
const navigate = useNavigate()