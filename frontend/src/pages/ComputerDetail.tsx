import { useParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { computersApi, monitoringApi } from '../services/api'
import { clsx } from 'clsx'
import { formatDistanceToNow, format } from 'date-fns'
import {
  Monitor,
  Cpu,
  MemoryStick,
  HardDrive,
  Wifi,
  WifiOff,
  HelpCircle,
  AlertTriangle,
  Box,
  Shield,
  RefreshCw,
  Settings,
  Terminal,
  FileText,
  ChevronRight,
  Loader2,
  Activity,
  Battery,
  Thermometer,
  Database,
  Globe,
  Lock,
  User,
} from 'lucide-react'
import { Computer, ComputerStatus, HardwareInfo, SoftwareInfo } from '../types'

const statusConfig: Record<ComputerStatus, { label: string; color: string; icon: any }> = {
  online: { label: 'Online', color: 'success', icon: Wifi },
  offline: { label: 'Offline', color: 'danger', icon: WifiOff },
  unknown: { label: 'Unknown', color: 'warning', icon: HelpCircle },
  maintenance: { label: 'Maintenance', color: 'info', icon: Settings },
}

const tabs = [
  { id: 'overview', label: 'Overview', icon: Activity },
  { id: 'hardware', label: 'Hardware', icon: Cpu },
  { id: 'software', label: 'Software', icon: Box },
  { id: 'monitoring', label: 'Monitoring', icon: Activity },
  { id: 'security', label: 'Security', icon: Shield },
  { id: 'patches', label: 'Patches', icon: RefreshCw },
  { id: 'deployments', label: 'Deployments', icon: Box },
]

export default function ComputerDetail() {
  const { id } = useParams<{ id: string }>()
  const [activeTab, setActiveTab] = useState('overview')

  const { data: computer, isLoading: computerLoading } = useQuery({
    queryKey: ['computer', id],
    queryFn: () => computersApi.get(id!),
    enabled: !!id,
  })

  const { data: metrics } = useQuery({
    queryKey: ['monitoring', 'realtime', id],
    queryFn: () => monitoringApi.realtime(id!),
    enabled: !!id && activeTab === 'monitoring',
    refetchInterval: 10000,
  })

  if (computerLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <Loader2 className="w-8 h-8 animate-spin text-primary-600" />
      </div>
    )
  }

  if (!computer?.computer) {
    return (
      <div className="card">
        <div className="card-body text-center py-12 text-red-500">
          Computer not found
        </div>
      </div>
    )
  }

  const comp = computer.computer
  const hw = computer.hardware
  const status = comp.status || 'unknown'
  const config = statusConfig[status]
  const StatusIcon = config.icon

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
        <div className="flex items-start gap-4">
          <div className={clsx('w-16 h-16 rounded-2xl flex items-center justify-center', getColorClass(config.color).replace('text-', 'bg-').replace('border-', ''))}>
            <Monitor className="w-8 h-8 text-white" />
          </div>
          <div>
            <div className="flex items-center gap-3">
              <h1 className="text-2xl font-bold text-dark-900">{comp.hostname}</h1>
              <span className={clsx('inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-sm font-medium', getColorClass(config.color))}>
                <StatusIcon className="w-4 h-4" />
                {config.label}
              </span>
            </div>
            <div className="flex flex-wrap gap-4 mt-2 text-sm text-dark-500">
              {comp.ip_address && <span className="flex items-center gap-1"><Globe className="w-4 h-4" /> {comp.ip_address}</span>}
              {comp.mac_address && <span className="flex items-center gap-1"><Database className="w-4 h-4" /> {comp.mac_address}</span>}
              {comp.os && <span className="flex items-center gap-1"><Terminal className="w-4 h-4" /> {comp.os.replace('_', ' ').toUpperCase()}{comp.os_version ? ` ${comp.os_version}` : ''}</span>}
              {comp.domain && <span className="flex items-center gap-1"><Lock className="w-4 h-4" /> {comp.domain}</span>}
              {comp.site && <span className="flex items-center gap-1"><User className="w-4 h-4" /> {comp.site.name}</span>}
            </div>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <button className="btn-secondary btn-sm"><Settings className="w-4 h-4" /> Settings</button>
          <button className="btn-primary btn-sm"><RefreshCw className="w-4 h-4" /> Refresh</button>
        </div>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label="CPU" value={hw?.cpu_name ? `${hw.cpu_cores || '?'} cores` : '—'} icon={Cpu} color="primary" />
        <StatCard label="RAM" value={hw?.total_ram_gb ? `${hw.total_ram_gb} GB` : '—'} icon={MemoryStick} color="success" />
        <StatCard label="Disk" value={hw?.disk_info ? 'Configured' : '—'} icon={HardDrive} color="warning" />
        <StatCard label="Last Seen" value={comp.last_seen ? formatDistanceToNow(new Date(comp.last_seen), { addSuffix: true }) : 'Never'} icon={Activity} color="info" />
      </div>

      {/* Tabs */}
      <div className="card">
        <div className="border-b border-dark-200">
          <nav className="flex gap-1 px-4" aria-label="Tabs">
            {tabs.map(tab => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={clsx(
                  'flex items-center gap-2 px-4 py-3 text-sm font-medium border-b-2 -mb-px transition-colors',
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
          {activeTab === 'overview' && <OverviewTab computer={comp} hardware={hw} />}
          {activeTab === 'hardware' && <HardwareTab hardware={hw} />}
          {activeTab === 'software' && <SoftwareTab software={computer.software || []} />}
          {activeTab === 'monitoring' && <MonitoringTab metrics={metrics?.metrics} />}
          {activeTab === 'security' && <SecurityTab />}
          {activeTab === 'patches' && <PatchesTab />}
          {activeTab === 'deployments' && <DeploymentsTab />}
        </div>
      </div>
    </div>
  )
}

function StatCard({ label, value, icon: Icon, color }: any) {
  return (
    <div className="card">
      <div className="card-body">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-sm font-medium text-dark-500">{label}</p>
            <p className="text-xl font-bold text-dark-900 mt-1">{value}</p>
          </div>
          <div className={clsx('p-3 rounded-xl', getColorClass(color).replace('bg-', 'bg-').replace('text-', ''))}>
            <Icon className="w-6 h-6 text-white" />
          </div>
        </div>
      </div>
    </div>
  )
}

function OverviewTab({ computer, hardware }: any) {
  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      {/* System Info */}
      <div className="space-y-4">
        <h3 className="text-lg font-semibold text-dark-900">System Information</h3>
        <dl className="space-y-3">
          <InfoRow label="Hostname" value={computer.hostname} />
          <InfoRow label="FQDN" value={computer.fqdn || '—'} />
          <InfoRow label="IP Address" value={computer.ip_address || '—'} />
          <InfoRow label="MAC Address" value={computer.mac_address || '—'} />
          <InfoRow label="Operating System" value={computer.os ? `${computer.os.replace('_', ' ').toUpperCase()} ${computer.os_version || ''}`.trim() : '—'} />
          <InfoRow label="OS Build" value={computer.os_build || '—'} />
          <InfoRow label="Domain/Workgroup" value={computer.domain || computer.workgroup || '—'} />
          <InfoRow label="Agent Version" value={computer.agent_version || '—'} />
          <InfoRow label="Agent Status" value={computer.agent_status || '—'} />
          <InfoRow label="Last Boot" value={computer.last_boot ? format(new Date(computer.last_boot), 'PPpp') : '—'} />
          <InfoRow label="Last Seen" value={computer.last_seen ? format(new Date(computer.last_seen), 'PPpp') : '—'} />
        </dl>
      </div>

      {/* Hardware Summary */}
      <div className="space-y-4">
        <h3 className="text-lg font-semibold text-dark-900">Hardware Summary</h3>
        <dl className="space-y-3">
          {hardware ? (
            <>
              <InfoRow label="Manufacturer" value={hardware.manufacturer || '—'} />
              <InfoRow label="Model" value={hardware.model || '—'} />
              <InfoRow label="Chassis Type" value={hardware.chassis_type || '—'} />
              <InfoRow label="CPU" value={hardware.cpu_name || '—'} />
              <InfoRow label="CPU Cores/Threads" value={`${hardware.cpu_cores || '?'} / ${hardware.cpu_threads || '?'}`} />
              <InfoRow label="CPU Architecture" value={hardware.cpu_architecture || '—'} />
              <InfoRow label="Total RAM" value={hardware.total_ram_gb ? `${hardware.total_ram_gb} GB` : '—'} />
              <InfoRow label="RAM Type/Speed" value={`${hardware.ram_type || '?'} ${hardware.ram_speed ? `@ ${hardware.ram_speed}MHz` : ''}`.trim()} />
              <InfoRow label="Motherboard" value={`${hardware.motherboard_manufacturer || ''} ${hardware.motherboard_model || ''}`.trim() || '—'} />
              <InfoRow label="BIOS" value={`${hardware.bios_vendor || ''} ${hardware.bios_version || ''} (${hardware.bios_date ? format(new Date(hardware.bios_date), 'PP') : ''})`.trim() || '—'} />
              <InfoRow label="TPM" value={hardware.tpm_version ? `${hardware.tpm_version} (${hardware.tpm_manufacturer || ''})` : '—'} />
            </>
          ) : (
            <InfoRow label="No hardware data available" value="Run inventory scan" />
          )}
        </dl>
      </div>
    </div>
  )
}

function HardwareTab({ hardware }: any) {
  if (!hardware) {
    return <div className="text-center py-12 text-dark-400">No hardware data available</div>
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <Section title="Processor">
        <InfoRow label="Name" value={hardware.cpu_name} />
        <InfoRow label="Cores" value={hardware.cpu_cores} />
        <InfoRow label="Threads" value={hardware.cpu_threads} />
        <InfoRow label="Max Clock" value={hardware.cpu_max_clock ? `${hardware.cpu_max_clock} GHz` : '—'} />
        <InfoRow label="Architecture" value={hardware.cpu_architecture} />
      </Section>

      <Section title="Memory">
        <InfoRow label="Total RAM" value={hardware.total_ram_gb ? `${hardware.total_ram_gb} GB` : '—'} />
        <InfoRow label="Slots" value={hardware.ram_slots} />
        <InfoRow label="Type" value={hardware.ram_type} />
        <InfoRow label="Speed" value={hardware.ram_speed ? `${hardware.ram_speed} MHz` : '—'} />
      </Section>

      <Section title="Motherboard & BIOS">
        <InfoRow label="Manufacturer" value={hardware.motherboard_manufacturer} />
        <InfoRow label="Model" value={hardware.motherboard_model} />
        <InfoRow label="Serial" value={hardware.motherboard_serial} />
        <InfoRow label="BIOS Vendor" value={hardware.bios_vendor} />
        <InfoRow label="BIOS Version" value={hardware.bios_version} />
        <InfoRow label="BIOS Date" value={hardware.bios_date ? format(new Date(hardware.bios_date), 'PP') : '—'} />
        <InfoRow label="TPM Version" value={hardware.tpm_version} />
        <InfoRow label="TPM Manufacturer" value={hardware.tpm_manufacturer} />
      </Section>

      <Section title="Chassis">
        <InfoRow label="Type" value={hardware.chassis_type} />
        <InfoRow label="Serial" value={hardware.chassis_serial} />
        <InfoRow label="Manufacturer" value={hardware.manufacturer} />
        <InfoRow label="Model" value={hardware.model} />
      </Section>

      {hardware.disk_info && (
        <Section title="Disks" fullWidth>
          <div className="overflow-x-auto">
            <table className="table">
              <thead>
                <tr><th>Name</th><th>Size</th><th>Type</th><th>Health</th></tr>
              </thead>
              <tbody>
                {Object.entries(hardware.disk_info).map(([key, disk]: any) => (
                  <tr key={key}>
                    <td>{disk.name || key}</td>
                    <td>{disk.size_gb ? `${disk.size_gb} GB` : '—'}</td>
                    <td>{disk.type || '—'}</td>
                    <td>{disk.health || '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Section>
      )}

      {hardware.monitor_info && (
        <Section title="Monitors" fullWidth>
          <div className="space-y-2">
            {Object.entries(hardware.monitor_info).map(([key, monitor]: any) => (
              <div key={key} className="p-3 bg-dark-50 rounded-lg">
                <p className="font-medium">{monitor.model || key}</p>
                <p className="text-sm text-dark-500">{monitor.serial || ''} {monitor.size_inch ? `• ${monitor.size_inch}"` : ''}</p>
              </div>
            ))}
          </div>
        </Section>
      )}

      {hardware.battery_info && (
        <Section title="Battery">
          <InfoRow label="Design Capacity" value={hardware.battery_info.design_capacity ? `${hardware.battery_info.design_capacity} mWh` : '—'} />
          <InfoRow label="Full Charge Capacity" value={hardware.battery_info.full_charge_capacity ? `${hardware.battery_info.full_charge_capacity} mWh` : '—'} />
          <InfoRow label="Cycle Count" value={hardware.battery_info.cycle_count} />
          <InfoRow label="Health" value={hardware.battery_info.health ? `${hardware.battery_info.health}%` : '—'} />
        </Section>
      )}
    </div>
  )
}

function SoftwareTab({ software }: any) {
  return (
    <div>
      <div className="mb-4 flex items-center justify-between">
        <h3 className="text-lg font-semibold text-dark-900">Installed Software ({software.length})</h3>
        <input type="search" placeholder="Filter software..." className="input w-64" />
      </div>
      <div className="table-container">
        <table className="table">
          <thead>
            <tr>
              <th>Name</th>
              <th>Version</th>
              <th>Publisher</th>
              <th>Install Date</th>
              <th>Size</th>
              <th>Architecture</th>
            </tr>
          </thead>
          <tbody>
            {software.map((s: SoftwareInfo) => (
              <tr key={s.id}>
                <td className="font-medium">{s.name}</td>
                <td>{s.version || '—'}</td>
                <td>{s.publisher || '—'}</td>
                <td>{s.install_date ? format(new Date(s.install_date), 'PP') : '—'}</td>
                <td>{s.size_mb ? `${s.size_mb} MB` : '—'}</td>
                <td>{s.architecture || '—'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

function MonitoringTab({ metrics }: any) {
  if (!metrics) {
    return <div className="text-center py-12 text-dark-400">No real-time metrics available</div>
  }

  const metricCards = [
    { key: 'cpu_usage', label: 'CPU Usage', icon: Cpu, unit: '%', color: 'primary' },
    { key: 'ram_usage', label: 'RAM Usage', icon: MemoryStick, unit: '%', color: 'success' },
    { key: 'disk_usage', label: 'Disk Usage', icon: HardDrive, unit: '%', color: 'warning' },
    { key: 'network_in', label: 'Network In', icon: Activity, unit: 'MB/s', color: 'info' },
    { key: 'network_out', label: 'Network Out', icon: Activity, unit: 'MB/s', color: 'primary' },
    { key: 'temperature', label: 'Temperature', icon: Thermometer, unit: '°C', color: 'danger' },
  ]

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
      {metricCards.map(m => {
        const data = metrics[m.key]
        return (
          <div key={m.key} className="card">
            <div className="card-body">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-dark-500">{m.label}</p>
                  <p className="text-3xl font-bold text-dark-900 mt-1">
                    {data ? data.value.toFixed(1) : '—'}
                    <span className="text-sm font-normal text-dark-500 ml-1">{m.unit}</span>
                  </p>
                  {data && (
                    <div className="mt-2 h-2 bg-dark-100 rounded-full overflow-hidden">
                      <div
                        className={clsx('h-full rounded-full transition-all', getColorClass(m.color).replace('bg-', 'bg-').replace('text-', ''))}
                        style={{ width: `${Math.min(data.value, 100)}%` }}
                      />
                    </div>
                  )}
                </div>
                <div className={clsx('p-3 rounded-xl', getColorClass(m.color).replace('bg-', 'bg-').replace('text-', ''))}>
                  <m.icon className="w-6 h-6 text-white" />
                </div>
              </div>
            </div>
          </div>
        )
      })}
    </div>
  )
}

function SecurityTab() {
  return <div className="text-center py-12 text-dark-400">Security details - connect to security API</div>
}

function PatchesTab() {
  return <div className="text-center py-12 text-dark-400">Patch status - connect to patches API</div>
}

function DeploymentsTab() {
  return <div className="text-center py-12 text-dark-400">Deployment history - connect to deployments API</div>
}

function Section({ title, children, fullWidth }: any) {
  return (
    <div className={clsx('space-y-3', fullWidth && 'lg:col-span-2')}>
      <h4 className="text-sm font-semibold text-dark-700 uppercase tracking-wider text-primary-600">{title}</h4>
      <div className="bg-dark-50 rounded-lg p-4 space-y-3">{children}</div>
    </div>
  )
}

function InfoRow({ label, value }: any) {
  return (
    <div className="flex flex-col sm:flex-row sm:items-center gap-2">
      <dt className="text-sm text-dark-500 w-full sm:w-48">{label}</dt>
      <dd className="text-sm font-medium text-dark-900 text-sm sm:text-right flex-1 truncate">{value || '—'}</dd>
    </div>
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

import { useState } from 'react'
import toast from 'react-hot-toast'