import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { computersApi } from '../services/api'
import { useNavigate } from 'react-router-dom'
import {
  Search,
  Filter,
  Plus,
  Download,
  RefreshCw,
  Wifi,
  WifiOff,
  HelpCircle,
  Loader2,
  ChevronLeft,
  ChevronRight,
  MoreVertical,
  Eye,
  Edit,
  Trash2,
  Cpu,
  HardDrive,
  MemoryStick,
  AlertTriangle,
} from 'lucide-react'
import { clsx } from 'clsx'
import { formatDistanceToNow } from 'date-fns'
import { Computer, ComputerStatus, OperatingSystem, PaginatedResponse } from '../types'

const statusConfig: Record<ComputerStatus, { label: string; color: string; icon: any }> = {
  online: { label: 'Online', color: 'success', icon: Wifi },
  offline: { label: 'Offline', color: 'danger', icon: WifiOff },
  unknown: { label: 'Unknown', color: 'warning', icon: HelpCircle },
  maintenance: { label: 'Maintenance', color: 'info', icon: Cpu },
}

export default function Computers() {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [page, setPage] = useState(1)
  const [pageSize, setPageSize] = useState(50)
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState<ComputerStatus | ''>('')
  const [osFilter, setOsFilter] = useState<OperatingSystem | ''>('')

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['computers', { page, pageSize, search, status: statusFilter, os: osFilter }],
    queryFn: () => computersApi.list({ page, page_size: pageSize, search, status: statusFilter, os: osFilter }),
    placeholderData: (previousData) => previousData,
  })

  const deleteMutation = useMutation({
    mutationFn: (id: string) => computersApi.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['computers'] })
      toast.success('Computer deleted')
    },
    onError: () => toast.error('Failed to delete computer'),
  })

  const wolMutation = useMutation({
    mutationFn: (id: string) => computersApi.wol(id),
    onSuccess: () => toast.success('Wake-on-LAN sent'),
    onError: () => toast.error('Failed to send Wake-on-LAN'),
  })

  const computers = data?.items || []
  const total = data?.total || 0
  const totalPages = data?.total_pages || 1

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault()
    setPage(1)
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-dark-900">Computers</h1>
          <p className="text-dark-500">Manage and monitor all computers in your infrastructure</p>
        </div>
        <div className="flex items-center gap-3">
          <button className="btn-secondary" onClick={() => refetch()}>
            <RefreshCw className="w-4 h-4" />
            Refresh
          </button>
          <button className="btn-primary">
            <Plus className="w-4 h-4" />
            Add Computer
          </button>
        </div>
      </div>

      {/* Filters */}
      <div className="card">
        <div className="card-body">
          <form onSubmit={handleSearch} className="flex flex-wrap gap-4">
            <div className="relative flex-1 min-w-[250px]">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-400" />
              <input
                type="search"
                placeholder="Search hostname, IP, MAC..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="input pl-10"
              />
            </div>
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value as ComputerStatus)}
              className="input w-auto min-w-[150px]"
            >
              <option value="">All Status</option>
              <option value="online">Online</option>
              <option value="offline">Offline</option>
              <option value="unknown">Unknown</option>
              <option value="maintenance">Maintenance</option>
            </select>
            <select
              value={osFilter}
              onChange={(e) => setOsFilter(e.target.value as OperatingSystem)}
              className="input w-auto min-w-[180px]"
            >
              <option value="">All OS</option>
              <option value="windows_10">Windows 10</option>
              <option value="windows_11">Windows 11</option>
              <option value="windows_server_2016">Windows Server 2016</option>
              <option value="windows_server_2019">Windows Server 2019</option>
              <option value="windows_server_2022">Windows Server 2022</option>
              <option value="linux">Linux</option>
              <option value="macos">macOS</option>
            </select>
          </form>
        </div>
      </div>

      {/* Table */}
      <div className="card">
        {isLoading ? (
          <div className="card-body">
            <div className="flex items-center justify-center py-12">
              <Loader2 className="w-8 h-8 animate-spin text-primary-600" />
            </div>
          </div>
        ) : error ? (
          <div className="card-body text-center py-12 text-red-500">
            Failed to load computers
          </div>
        ) : (
          <>
            <div className="table-container">
              <table className="table">
                <thead>
                  <tr>
                    <th className="w-12"></th>
                    <th>Hostname</th>
                    <th>IP Address</th>
                    <th>Status</th>
                    <th>OS</th>
                    <th>CPU</th>
                    <th>RAM</th>
                    <th>Last Seen</th>
                    <th className="w-12"></th>
                  </tr>
                </thead>
                <tbody>
                  {computers.length === 0 ? (
                    <tr>
                      <td colSpan={9} className="text-center py-12 text-dark-400">
                        No computers found
                      </td>
                    </tr>
                  ) : (
                    computers.map((computer: Computer) => {
                      const status = computer.status || 'unknown'
                      const config = statusConfig[status]
                      const StatusIcon = config.icon
                      const hw = computer.hardware

                      return (
                        <tr key={computer.id}>
                          <td>
                            <input type="checkbox" className="w-4 h-4 rounded border-dark-300" />
                          </td>
                          <td>
                            <div>
                              <p className="font-medium text-dark-900">{computer.hostname}</p>
                              {computer.fqdn && (
                                <p className="text-xs text-dark-500">{computer.fqdn}</p>
                              )}
                            </div>
                          </td>
                          <td className="font-mono text-sm">{computer.ip_address || '—'}</td>
                          <td>
                            <span className={clsx('inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-medium', getColorClass(config.color))}>
                              <StatusIcon className="w-3 h-3" />
                              {config.label}
                            </span>
                          </td>
                          <td>
                            {computer.os ? (
                              <span className="badge-primary">{computer.os.replace('_', ' ').toUpperCase()}</span>
                            ) : (
                              <span className="badge-gray">Unknown</span>
                            )}
                            {computer.os_version && <span className="ml-1 text-xs text-dark-500">{computer.os_version}</span>}
                          </td>
                          <td>
                            {hw?.cpu_name ? (
                              <div>
                                <p className="text-sm text-dark-900 truncate max-w-[150px]">{hw.cpu_name}</p>
                                {hw.cpu_cores && <p className="text-xs text-dark-500">{hw.cpu_cores} cores</p>}
                              </div>
                            ) : (
                              <span className="text-dark-400">—</span>
                            )}
                          </td>
                          <td>
                            {hw?.total_ram_gb ? (
                              <span className="text-sm text-dark-900">{hw.total_ram_gb} GB</span>
                            ) : (
                              <span className="text-dark-400">—</span>
                            )}
                          </td>
                          <td className="text-sm text-dark-500">
                            {computer.last_seen ? formatDistanceToNow(new Date(computer.last_seen), { addSuffix: true }) : 'Never'}
                          </td>
                          <td>
                            <div className="flex items-center justify-end">
                              <button
                                onClick={() => navigate(`/computers/${computer.id}`)}
                                className="p-1.5 rounded-lg text-dark-400 hover:bg-dark-100 hover:text-dark-600 transition-colors"
                                title="View Details"
                              >
                                <Eye className="w-4 h-4" />
                              </button>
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
                  Showing {(page - 1) * pageSize + 1} to {Math.min(page * pageSize, total)} of {total} computers
                </div>
                <div className="flex items-center gap-2">
                  <select
                    value={pageSize}
                    onChange={(e) => { setPageSize(Number(e.target.value)); setPage(1); }}
                    className="input input-sm w-auto"
                  >
                    <option value={25}>25</option>
                    <option value={50}>50</option>
                    <option value={100}>100</option>
                  </select>
                  <button
                    onClick={() => setPage(p => Math.max(1, p - 1))}
                    disabled={page === 1}
                    className="btn-secondary btn-sm"
                  >
                    <ChevronLeft className="w-4 h-4" />
                  </button>
                  <span className="px-3 text-sm text-dark-600">
                    Page {page} of {totalPages}
                  </span>
                  <button
                    onClick={() => setPage(p => Math.min(totalPages, p + 1))}
                    disabled={page === totalPages}
                    className="btn-secondary btn-sm"
                  >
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

// Need to import toast
import toast from 'react-hot-toast'