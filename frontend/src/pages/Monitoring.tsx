import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { computersApi, monitoringApi } from '../services/api'
import {
  Activity,
  Cpu,
  MemoryStick,
  HardDrive,
  Wifi,
  Thermometer,
  Loader2,
  RefreshCw,
  TrendingUp,
  TrendingDown,
} from 'lucide-react'
import { clsx } from 'clsx'
import { formatDistanceToNow } from 'date-fns'

const metricConfigs = [
  { key: 'cpu_usage', label: 'CPU Usage', icon: Cpu, unit: '%', color: 'primary', threshold: 90 },
  { key: 'ram_usage', label: 'RAM Usage', icon: MemoryStick, unit: '%', color: 'success', threshold: 90 },
  { key: 'disk_usage', label: 'Disk Usage', icon: HardDrive, unit: '%', color: 'warning', threshold: 90 },
  { key: 'network_in', label: 'Network In', icon: Wifi, unit: 'MB/s', color: 'info', threshold: null },
  { key: 'network_out', label: 'Network Out', icon: Wifi, unit: 'MB/s', color: 'primary', threshold: null },
  { key: 'temperature', label: 'Temperature', icon: Thermometer, unit: '°C', color: 'danger', threshold: 80 },
]

export default function Monitoring() {
  const [selectedComputerId, setSelectedComputerId] = useState<string | null>(null)
  const [timeRange, setTimeRange] = useState(24)

  const { data: computers } = useQuery({
    queryKey: ['computers', 'list', { page_size: 500 }],
    queryFn: () => computersApi.list({ page_size: 500 }),
  })

  const { data: summary } = useQuery({
    queryKey: ['monitoring', 'summary'],
    queryFn: () => monitoringApi.summary(),
    refetchInterval: 30000,
  })

  const { data: metrics } = useQuery({
    queryKey: ['monitoring', 'metrics', selectedComputerId, timeRange],
    queryFn: () => selectedComputerId ? monitoringApi.metrics(selectedComputerId, { hours: timeRange }) : null,
    enabled: !!selectedComputerId,
    refetchInterval: 10000,
  })

  const { data: realtime } = useQuery({
    queryKey: ['monitoring', 'realtime', selectedComputerId],
    queryFn: () => selectedComputerId ? monitoringApi.realtime(selectedComputerId) : null,
    enabled: !!selectedComputerId,
    refetchInterval: 5000,
  })

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-dark-900">Monitoring</h1>
          <p className="text-dark-500">Real-time system performance monitoring</p>
        </div>
        <div className="flex items-center gap-3">
          <select
            value={timeRange}
            onChange={(e) => setTimeRange(Number(e.target.value))}
            className="input w-auto"
          >
            <option value={1}>Last Hour</option>
            <option value={6}>Last 6 Hours</option>
            <option value={24}>Last 24 Hours</option>
            <option value={168}>Last Week</option>
          </select>
        </div>
      </div>

      {/* Computer Selector */}
      <div className="card">
        <div className="card-body">
          <div className="flex flex-wrap items-center gap-4">
            <label className="text-sm font-medium text-dark-700">Select Computer:</label>
            <select
              value={selectedComputerId || ''}
              onChange={(e) => setSelectedComputerId(e.target.value || null)}
              className="input w-64"
            >
              <option value="">-- Select a computer --</option>
              {computers?.items?.map((c: any) => (
                <option key={c.id} value={c.id}>
                  {c.hostname} ({c.ip_address || 'no IP'})
                </option>
              ))}
            </select>
            {selectedComputerId && (
              <span className="badge-success">Monitoring {computers?.items?.find((c: any) => c.id === selectedComputerId)?.hostname}</span>
            )}
          </div>
        </div>
      </div>

      {/* Summary Cards */}
      {summary && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <SummaryCard
            label="Computers Monitored"
            value={summary.computers_monitored}
            icon={Activity}
            color="primary"
          />
          <SummaryCard
            label="CPU Critical"
            value={summary.cpu?.critical_count || 0}
            icon={Cpu}
            color={summary.cpu?.critical_count > 0 ? 'danger' : 'success'}
          />
          <SummaryCard
            label="RAM Critical"
            value={summary.ram?.critical_count || 0}
            icon={MemoryStick}
            color={summary.ram?.critical_count > 0 ? 'danger' : 'success'}
          />
          <SummaryCard
            label="Disk Critical"
            value={summary.disk?.critical_count || 0}
            icon={HardDrive}
            color={summary.disk?.critical_count > 0 ? 'danger' : 'success'}
          />
        </div>
      )}

      {/* Real-time Metrics */}
      {selectedComputerId && realtime && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {metricConfigs.map(config => {
            const data = realtime.metrics[config.key]
            const value = data?.value ?? 0
            const isCritical = config.threshold && value >= config.threshold

            return (
              <div key={config.key} className="card">
                <div className="card-body">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-sm font-medium text-dark-500">{config.label}</p>
                      <p className="text-3xl font-bold text-dark-900 mt-1">
                        {value.toFixed(1)}
                        <span className="text-sm font-normal text-dark-500 ml-1">{config.unit}</span>
                      </p>
                      <div className="mt-2 h-2 bg-dark-100 rounded-full overflow-hidden">
                        <div
                          className={clsx('h-full rounded-full transition-all', getColorClass(config.color).replace('bg-', 'bg-').replace('text-', ''))}
                          style={{ width: `${Math.min(value, 100)}%` }}
                        />
                      </div>
                      {isCritical && (
                        <p className="mt-1 text-xs text-red-600 flex items-center gap-1">
                          <TrendingUp className="w-3 h-3" />
                          Above threshold ({config.threshold}{config.unit})
                        </p>
                      )}
                    </div>
                    <div className={clsx('p-3 rounded-xl', getColorClass(config.color).replace('bg-', 'bg-').replace('text-', ''))}>
                      <config.icon className="w-6 h-6 text-white" />
                    </div>
                  </div>
                </div>
              </div>
            )
          })}
        </div>
      )}

      {/* Historical Charts */}
      {selectedComputerId && metrics && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {metricConfigs.slice(0, 4).map(config => {
            const data = metrics.metrics[config.key] || []
            return (
              <div key={config.key} className="card">
                <div className="card-header">
                  <h3 className="flex items-center gap-2">
                    <config.icon className={clsx('w-5 h-5', getColorClass(config.color).replace('bg-', 'text-').replace('border-', ''))} />
                    {config.label} History
                  </h3>
                </div>
                <div className="card-body h-64">
                  <SimpleChart data={data} color={config.color} />
                </div>
              </div>
            )
          })}
        </div>
      )}

      {!selectedComputerId && (
        <div className="card">
          <div className="card-body text-center py-16">
            <Activity className="w-16 h-16 mx-auto text-dark-300 mb-4" />
            <h3 className="text-lg font-medium text-dark-900">Select a computer to monitor</h3>
            <p className="text-dark-500 mt-1">Choose a computer from the dropdown above to view real-time and historical metrics</p>
          </div>
        </div>
      )}
    </div>
  )
}

function SummaryCard({ label, value, icon: Icon, color }: any) {
  return (
    <div className="card">
      <div className="card-body">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-sm font-medium text-dark-500">{label}</p>
            <p className="text-3xl font-bold text-dark-900 mt-1">{value}</p>
          </div>
          <div className={clsx('p-3 rounded-xl', getColorClass(color).replace('bg-', 'bg-').replace('text-', ''))}>
            <Icon className="w-6 h-6 text-white" />
          </div>
        </div>
      </div>
    </div>
  )
}

function SimpleChart({ data, color }: any) {
  if (!data.length) return <div className="h-full flex items-center justify-center text-dark-400">No data</div>

  const maxValue = Math.max(...data.map((d: any) => d.value))
  const minValue = Math.min(...data.map((d: any) => d.value))
  const range = maxValue - minValue || 1

  return (
    <svg className="w-full h-full" viewBox="0 0 400 200" preserveAspectRatio="none">
      <defs>
        <linearGradient id="gradient" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={getChartColor(color)} stopOpacity="0.3" />
          <stop offset="100%" stopColor={getChartColor(color)} stopOpacity="0" />
        </linearGradient>
      </defs>
      <path
        d={data.map((d: any, i: number) => {
          const x = (i / (data.length - 1)) * 400
          const y = 200 - ((d.value - minValue) / range) * 180 - 10
          return `${i === 0 ? 'M' : 'L'} ${x} ${y}`
        }).join(' ')}
        fill="none"
        stroke={getChartColor(color)}
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path
        d={[
          ...data.map((d: any, i: number) => {
            const x = (i / (data.length - 1)) * 400
            const y = 200 - ((d.value - minValue) / range) * 180 - 10
            return `${i === 0 ? 'M' : 'L'} ${x} ${y}`
          }).join(' '),
          'L 400 200',
          'L 0 200',
          'Z',
        ].join(' ')}
        fill="url(#gradient)"
      />
    </svg>
  )
}

function getColorClass(color: string) {
  const colors = {
    primary: 'bg-primary-100 text-primary-700 border-primary-200',
    success: 'bg-green-100 text-green-700 border-green-200',
    warning: 'bg-yellow-100 text-yellow-700 border-yellow-200',
    danger: 'bg-red-100 text-red-700 border-red-200',
    info: 'bg-blue-100 text-blue-700 border-blue-200',
  }
  return colors[color as keyof typeof colors] || colors.primary
}

function getChartColor(color: string) {
  const colors = {
    primary: '#0ea5e9',
    success: '#10b981',
    warning: '#f59e0b',
    danger: '#ef4444',
    info: '#3b82f6',
  }
  return colors[color as keyof typeof colors] || colors.primary
}