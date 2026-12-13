import { useQuery } from '@tanstack/react-query'
import { dashboardApi } from '../services/api'
import {
  Monitor,
  Server,
  AlertTriangle,
  Box,
  Shield,
  RefreshCw,
  Users,
  TrendingUp,
  TrendingDown,
  Activity,
  HardDrive,
  Cpu,
  MemoryStick,
  Wifi,
  Box as PackageIcon,
} from 'lucide-react'
import { clsx } from 'clsx'

const statCards = [
  { key: 'total', label: 'Total Computers', icon: Monitor, color: 'primary' },
  { key: 'online', label: 'Online', icon: Server, color: 'success' },
  { key: 'offline', label: 'Offline', icon: Monitor, color: 'danger' },
  { key: 'critical_alerts', label: 'Critical Alerts', icon: AlertTriangle, color: 'warning' },
]

const widgetConfigs = [
  { name: 'computer_status', title: 'Computer Status', icon: Monitor, span: 2 },
  { name: 'os_distribution', title: 'Windows Versions', icon: HardDrive, span: 2 },
  { name: 'top_cpu', title: 'Top CPU Usage', icon: Cpu, span: 2 },
  { name: 'top_ram', title: 'Top RAM Usage', icon: MemoryStick, span: 2 },
  { name: 'recent_alerts', title: 'Recent Alerts', icon: AlertTriangle, span: 3 },
  { name: 'patch_compliance', title: 'Patch Compliance', icon: RefreshCw, span: 2 },
  { name: 'deployment_status', title: 'Deployment Status', icon: Box, span: 2 },
  { name: 'security_score', title: 'Security Score', icon: Shield, span: 2 },
]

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

function StatCard({ label, value, icon: Icon, color, trend }: any) {
  return (
    <div className="card">
      <div className="card-body">
        <div className="flex items-start justify-between">
          <div>
            <p className="text-sm font-medium text-dark-500">{label}</p>
            <p className="text-3xl font-bold text-dark-900 mt-1">{value}</p>
            {trend && (
              <div className="flex items-center gap-1 mt-2 text-sm">
                {trend > 0 ? (
                  <TrendingUp className="w-4 h-4 text-green-500" />
                ) : (
                  <TrendingDown className="w-4 h-4 text-red-500" />
                )}
                <span className={trend > 0 ? 'text-green-500' : 'text-red-500'}>
                  {Math.abs(trend)}%
                </span>
                <span className="text-dark-500">vs last hour</span>
              </div>
            )}
          </div>
          <div className={clsx('p-3 rounded-xl', getColorClass(color))}>
            <Icon className="w-6 h-6" />
          </div>
        </div>
      </div>
    </div>
  )
}

function WidgetCard({ title, icon: Icon, children, span = 1 }: any) {
  return (
    <div className={clsx('card', span > 1 && `lg:col-span-${span}`)}>
      <div className="card-header flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Icon className="w-5 h-5 text-primary-600" />
          <h3 className="text-lg font-semibold text-dark-900">{title}</h3>
        </div>
      </div>
      <div className="card-body">{children}</div>
    </div>
  )
}

function ComputerStatusWidget({ data }: any) {
  if (!data) return <div className="h-32 flex items-center justify-center text-dark-400">Loading...</div>

  const total = Object.values(data).reduce((a: number, b: number) => a + b, 0)
  const statuses = [
    { key: 'online', label: 'Online', color: 'success' },
    { key: 'offline', label: 'Offline', color: 'danger' },
    { key: 'unknown', label: 'Unknown', color: 'warning' },
    { key: 'maintenance', label: 'Maintenance', color: 'info' },
  ]

  return (
    <div className="space-y-3">
      {statuses.map(s => {
        const count = data[s.key] || 0
        const pct = total > 0 ? Math.round((count / total) * 100) : 0
        return (
          <div key={s.key} className="flex items-center gap-3">
            <div className={clsx('w-3 h-3 rounded-full flex-shrink-0', getColorClass(s.color).replace('bg-', 'bg-').replace('text-', '').replace('border-', ''))} />
            <span className="text-sm font-medium text-dark-700 w-24">{s.label}</span>
            <div className="flex-1 h-2 bg-dark-100 rounded-full overflow-hidden">
              <div
                className={clsx('h-full rounded-full transition-all', getColorClass(s.color).replace('bg-', 'bg-').replace('text-', '').replace('border-', ''))}
                style={{ width: `${pct}%` }}
              />
            </div>
            <span className="text-sm text-dark-500 w-16 text-right">{count} ({pct}%)</span>
          </div>
        )
      })}
    </div>
  )
}

function OSDistributionWidget({ data }: any) {
  if (!data) return <div className="h-32 flex items-center justify-center text-dark-400">Loading...</div>

  const entries = Object.entries(data).sort((a, b) => (b[1] as number) - (a[1] as number))
  const total = entries.reduce((a, b) => a + (b[1] as number), 0)

  return (
    <div className="space-y-3">
      {entries.slice(0, 6).map(([os, count]) => {
        const pct = total > 0 ? Math.round((count as number / total) * 100) : 0
        return (
          <div key={os} className="flex items-center gap-3">
            <span className="text-sm font-medium text-dark-700 w-28 truncate">{os.replace('_', ' ').toUpperCase()}</span>
            <div className="flex-1 h-2 bg-dark-100 rounded-full overflow-hidden">
              <div className="h-full bg-primary-500 rounded-full transition-all" style={{ width: `${pct}%` }} />
            </div>
            <span className="text-sm text-dark-500 w-16 text-right">{(count as number)} ({pct}%)</span>
          </div>
        )
      })}
    </div>
  )
}

function TopUsageWidget({ data, unit = '%' }: any) {
  if (!data || !data.length) return <div className="h-32 flex items-center justify-center text-dark-400">No data</div>

  return (
    <div className="space-y-3">
      {data.slice(0, 5).map((item: any, i: number) => (
        <div key={i} className="flex items-center gap-3">
          <span className="text-sm font-medium text-dark-700 w-32 truncate">{item.hostname}</span>
          <div className="flex-1 h-2 bg-dark-100 rounded-full overflow-hidden">
            <div className="h-full bg-primary-500 rounded-full transition-all" style={{ width: `${Math.min(item.cpu || item.ram, 100)}%` }} />
          </div>
          <span className="text-sm font-mono text-dark-900 w-16 text-right">{item.cpu || item.ram}{unit}</span>
        </div>
      ))}
    </div>
  )
}

function RecentAlertsWidget({ data }: any) {
  if (!data || !data.length) return <div className="h-32 flex items-center justify-center text-dark-400">No recent alerts</div>

  const severityColors = {
    critical: 'bg-red-100 text-red-700',
    warning: 'bg-yellow-100 text-yellow-700',
    info: 'bg-blue-100 text-blue-700',
  }

  return (
    <div className="space-y-2 max-h-64 overflow-y-auto">
      {data.slice(0, 8).map((alert: any) => (
        <div key={alert.id} className="flex items-start gap-3 p-3 bg-dark-50 rounded-lg hover:bg-dark-100 transition-colors">
          <span className={clsx('px-2 py-0.5 rounded text-xs font-medium flex-shrink-0', severityColors[alert.severity as keyof typeof severityColors] || 'bg-dark-100 text-dark-600')}>
            {alert.severity}
          </span>
          <div className="flex-1 min-w-0">
            <p className="text-sm font-medium text-dark-900 truncate">{alert.message}</p>
            <p className="text-xs text-dark-500">{alert.computer?.hostname} • {new Date(alert.created_at).toLocaleString()}</p>
          </div>
        </div>
      ))}
    </div>
  )
}

function PatchComplianceWidget({ data }: any) {
  if (!data) return <div className="h-32 flex items-center justify-center text-dark-400">Loading...</div>

  const statuses = [
    { key: 'installed', label: 'Installed', color: 'success' },
    { key: 'not_installed', label: 'Missing', color: 'danger' },
    { key: 'pending_reboot', label: 'Pending Reboot', color: 'warning' },
    { key: 'failed', label: 'Failed', color: 'danger' },
    { key: 'downloading', label: 'Downloading', color: 'info' },
  ]

  return (
    <div className="space-y-3">
      {statuses.map(s => {
        const count = data[s.key] || 0
        return (
          <div key={s.key} className="flex items-center gap-3">
            <div className={clsx('w-3 h-3 rounded-full flex-shrink-0', getColorClass(s.color).replace('bg-', 'bg-').replace('text-', '').replace('border-', ''))} />
            <span className="text-sm font-medium text-dark-700">{s.label}</span>
            <span className="ml-auto text-sm font-mono text-dark-900">{count}</span>
          </div>
        )
      })}
    </div>
  )
}

function DeploymentStatusWidget({ data }: any) {
  if (!data) return <div className="h-32 flex items-center justify-center text-dark-400">Loading...</div>

  const statuses = [
    { key: 'success', label: 'Success', color: 'success' },
    { key: 'in_progress', label: 'In Progress', color: 'info' },
    { key: 'pending', label: 'Pending', color: 'warning' },
    { key: 'failed', label: 'Failed', color: 'danger' },
  ]

  return (
    <div className="space-y-3">
      {statuses.map(s => {
        const count = data[s.key] || 0
        return (
          <div key={s.key} className="flex items-center gap-3">
            <div className={clsx('w-3 h-3 rounded-full flex-shrink-0', getColorClass(s.color).replace('bg-', 'bg-').replace('text-', '').replace('border-', ''))} />
            <span className="text-sm font-medium text-dark-700">{s.label}</span>
            <span className="ml-auto text-sm font-mono text-dark-900">{count}</span>
          </div>
        )
      })}
    </div>
  )
}

function SecurityScoreWidget({ data }: any) {
  if (!data) return <div className="h-32 flex items-center justify-center text-dark-400">Loading...</div>

  const vulns = data.vulnerabilities || {}
  const critical = vulns.critical || 0
  const high = vulns.high || 0
  const medium = vulns.medium || 0
  const low = vulns.low || 0

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-center">
        <div className="relative w-32 h-32">
          <svg className="w-full h-full transform -rotate-90">
            <circle
              cx="64"
              cy="64"
              r="56"
              fill="none"
              stroke="#e2e8f0"
              strokeWidth="8"
            />
            <circle
              cx="64"
              cy="64"
              r="56"
              fill="none"
              stroke="#0ea5e9"
              strokeWidth="8"
              strokeDasharray={`${352 * (data.score / 100)} 352`}
              strokeLinecap="round"
              className="transition-all duration-1000"
            />
          </svg>
          <div className="absolute inset-0 flex items-center justify-center">
            <div className="text-center">
              <p className="text-3xl font-bold text-dark-900">{data.score}</p>
              <p className="text-xs text-dark-500">Security Score</p>
            </div>
          </div>
        </div>
      </div>
      <div className="grid grid-cols-4 gap-2 text-center">
        <div className="p-2 bg-red-50 rounded-lg"><p className="text-2xl font-bold text-red-600">{critical}</p><p className="text-xs text-red-600">Critical</p></div>
        <div className="p-2 bg-orange-50 rounded-lg"><p className="text-2xl font-bold text-orange-600">{high}</p><p className="text-xs text-orange-600">High</p></div>
        <div className="p-2 bg-yellow-50 rounded-lg"><p className="text-2xl font-bold text-yellow-600">{medium}</p><p className="text-xs text-yellow-600">Medium</p></div>
        <div className="p-2 bg-blue-50 rounded-lg"><p className="text-2xl font-bold text-blue-600">{low}</p><p className="text-xs text-blue-600">Low</p></div>
      </div>
    </div>
  )
}

export default function Dashboard() {
  const { data: overview, isLoading: overviewLoading } = useQuery({
    queryKey: ['dashboard', 'overview'],
    queryFn: () => dashboardApi.overview(),
    refetchInterval: 60000,
  })

  const widgetQueries = widgetConfigs.map(w => ({
    ...w,
    query: useQuery({
      queryKey: ['dashboard', 'widget', w.name],
      queryFn: () => dashboardApi.widget(w.name),
      refetchInterval: 60000,
    }),
  }))

  if (overviewLoading) {
    return (
      <div className="space-y-6">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[...Array(4)].map((_, i) => (
            <div key={i} className="card animate-pulse">
              <div className="card-body h-20 bg-dark-100 rounded" />
            </div>
          ))}
        </div>
        <div className="grid grid-cols-1 lg:grid-cols-2 xl:grid-cols-3 gap-4">
          {[...Array(8)].map((_, i) => (
            <div key={i} className="card animate-pulse">
              <div className="card-body h-48 bg-dark-100 rounded" />
            </div>
          ))}
        </div>
      </div>
    )
  }

  const stats = overview?.computers || {}
  const totalComputers = stats.total || 0
  const onlineComputers = stats.online || 0
  const offlineComputers = stats.offline || 0
  const criticalAlerts = overview?.critical_alerts || 0

  return (
    <div className="space-y-6">
      {/* Stats Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          label="Total Computers"
          value={totalComputers}
          icon={Monitor}
          color="primary"
        />
        <StatCard
          label="Online"
          value={onlineComputers}
          icon={Server}
          color="success"
        />
        <StatCard
          label="Offline"
          value={offlineComputers}
          icon={Monitor}
          color="danger"
        />
        <StatCard
          label="Critical Alerts"
          value={criticalAlerts}
          icon={AlertTriangle}
          color={criticalAlerts > 0 ? 'danger' : 'success'}
        />
      </div>

      {/* Widgets Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 xl:grid-cols-6 gap-4">
        {widgetQueries.map(({ name, title, icon: Icon, span, query }) => (
          <WidgetCard key={name} title={title} icon={Icon} span={span}>
            {query.isLoading ? (
              <div className="h-32 flex items-center justify-center text-dark-400">Loading...</div>
            ) : query.error ? (
              <div className="h-32 flex items-center justify-center text-red-500">Error loading widget</div>
            ) : (
              <>
                {name === 'computer_status' && <ComputerStatusWidget data={query.data?.data} />}
                {name === 'os_distribution' && <OSDistributionWidget data={query.data?.data} />}
                {name === 'top_cpu' && <TopUsageWidget data={query.data?.data} />}
                {name === 'top_ram' && <TopUsageWidget data={query.data?.data} unit="%" />}
                {name === 'recent_alerts' && <RecentAlertsWidget data={query.data?.data} />}
                {name === 'patch_compliance' && <PatchComplianceWidget data={query.data?.data} />}
                {name === 'deployment_status' && <DeploymentStatusWidget data={query.data?.data} />}
                {name === 'security_score' && <SecurityScoreWidget data={query.data?.data} />}
              </>
            )}
          </WidgetCard>
        ))}
      </div>
    </div>
  )
}