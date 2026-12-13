import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { securityApi } from '../services/api'
import { clsx } from 'clsx'
import { Shield, AlertTriangle, Bug, CheckCircle, Lock, HardDrive, Usb, UserCheck, Search, Loader2, ChevronLeft, ChevronRight } from 'lucide-react'
import { VulnerabilitySeverity } from '../types'

const tabs = [
  { id: 'vulnerabilities', label: 'Vulnerabilities', icon: Bug },
  { id: 'compliance', label: 'Compliance', icon: CheckCircle },
  { id: 'antivirus', label: 'Antivirus', icon: Shield },
  { id: 'bitlocker', label: 'BitLocker', icon: Lock },
  { id: 'usb', label: 'USB Devices', icon: Usb },
  { id: 'admins', label: 'Local Admins', icon: UserCheck },
]

const severityConfig: Record<VulnerabilitySeverity, { label: string; color: string }> = {
  critical: { label: 'Critical', color: 'danger' },
  high: { label: 'High', color: 'danger' },
  medium: { label: 'Medium', color: 'warning' },
  low: { label: 'Low', color: 'info' },
  info: { label: 'Info', color: 'success' },
}

export default function Security() {
  const [activeTab, setActiveTab] = useState('vulnerabilities')

  const { data: vulnSummary } = useQuery({
    queryKey: ['security', 'vulnerabilities', 'summary'],
    queryFn: () => securityApi.vulnerabilities.summary(),
    refetchInterval: 60000,
  })

  const { data: complianceSummary } = useQuery({
    queryKey: ['security', 'compliance', 'dashboard'],
    queryFn: () => securityApi.compliance.dashboard(),
    refetchInterval: 60000,
  })

  const { data: avSummary } = useQuery({
    queryKey: ['security', 'antivirus', 'dashboard'],
    queryFn: () => securityApi.antivirus.dashboard(),
    refetchInterval: 60000,
  })

  const { data: blSummary } = useQuery({
    queryKey: ['security', 'bitlocker', 'dashboard'],
    queryFn: () => securityApi.bitlocker.dashboard(),
    refetchInterval: 60000,
  })

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-dark-900">Security & Endpoint Protection</h1>
          <p className="text-dark-500">Monitor and manage security posture across all endpoints</p>
        </div>
      </div>

      {/* Tabs */}
      <div className="card">
        <div className="border-b border-dark-200">
          <nav className="flex gap-1 px-4 overflow-x-auto" aria-label="Security tabs">
            {tabs.map(tab => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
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
          {activeTab === 'vulnerabilities' && <VulnerabilitiesTab summary={vulnSummary} />}
          {activeTab === 'compliance' && <ComplianceTab summary={complianceSummary} />}
          {activeTab === 'antivirus' && <AntivirusTab summary={avSummary} />}
          {activeTab === 'bitlocker' && <BitLockerTab summary={blSummary} />}
          {activeTab === 'usb' && <USBTab />}
          {activeTab === 'admins' && <AdminsTab />}
        </div>
      </div>
    </div>
  )
}

function VulnerabilitiesTab({ summary }: any) {
  return (
    <div>
      <div className="grid grid-cols-1 sm:grid-cols-5 gap-4 mb-6">
        <StatCard label="Critical" value={summary?.by_severity?.critical || 0} color="danger" />
        <StatCard label="High" value={summary?.by_severity?.high || 0} color="danger" />
        <StatCard label="Medium" value={summary?.by_severity?.medium || 0} color="warning" />
        <StatCard label="Low" value={summary?.by_severity?.low || 0} color="info" />
        <StatCard label="Unpatched" value={summary?.unpatched || 0} color="primary" />
      </div>
      <div className="card">
        <div className="card-body text-center py-12">
          <p className="text-dark-500">Vulnerability list - connect to vulnerabilities API</p>
        </div>
      </div>
    </div>
  )
}

function ComplianceTab({ summary }: any) {
  const score = summary?.overall_score || 0
  return (
    <div>
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 mb-6">
        <div className="card">
          <div className="card-body text-center">
            <div className="relative w-32 h-32 mx-auto mb-4">
              <svg className="w-full h-full transform -rotate-90">
                <circle cx="64" cy="64" r="56" fill="none" stroke="#e2e8f0" strokeWidth="8" />
                <circle cx="64" cy="64" r="56" fill="none" stroke="#10b981" strokeWidth="8" strokeDasharray={`${352 * (score / 100)} 352`} strokeLinecap="round" />
              </svg>
              <div className="absolute inset-0 flex items-center justify-center">
                <p className="text-3xl font-bold text-dark-900">{score}%</p>
              </div>
            </div>
            <p className="text-dark-500">Overall Compliance Score</p>
          </div>
        </div>
        <StatCard label="Total Checks" value={summary?.total_checks || 0} color="primary" />
        <StatCard label="Compliant" value={summary?.compliant || 0} color="success" />
      </div>
      <div className="card">
        <div className="card-body">
          {summary?.by_category && Object.entries(summary.by_category).map(([category, statuses]: [string, any]) => (
            <div key={category} className="mb-4">
              <h4 className="font-medium text-dark-900 mb-2 capitalize">{category}</h4>
              <div className="flex gap-2">
                {Object.entries(statuses).map(([status, count]) => (
                  <span key={status} className={clsx('badge', getColorClass(status))}>{status}: {count}</span>
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}

function AntivirusTab({ summary }: any) {
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
      {Object.entries(summary?.status_counts || {}).map(([status, count]) => (
        <StatCard key={status} label={status.charAt(0).toUpperCase() + status.slice(1)} value={count} color={status === 'healthy' ? 'success' : status === 'outdated' ? 'warning' : 'danger'} />
      ))}
    </div>
  )
}

function BitLockerTab({ summary }: any) {
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
      {Object.entries(summary?.status_counts || {}).map(([status, count]) => (
        <StatCard key={status} label={status} value={count} color={status === 'On' ? 'success' : 'danger'} />
      ))}
    </div>
  )
}

function USBTab() {
  return <div className="card"><div className="card-body text-center py-12"><p className="text-dark-500">USB device management - connect to USB API</p></div></div>
}

function AdminsTab() {
  return <div className="card"><div className="card-body text-center py-12"><p className="text-dark-500">Local admin audit - connect to admins API</p></div></div>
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