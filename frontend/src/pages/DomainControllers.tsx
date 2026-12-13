import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { dcsApi } from '../services/api'
import { clsx } from 'clsx'
import { HardDrive, Loader2, Cpu, MemoryStick, Database, CheckCircle, AlertCircle, Wifi, Globe, Shield } from 'lucide-react'
import { DomainController } from '../types'

export default function DomainControllers() {
  const { data, isLoading } = useQuery({
    queryKey: ['dcs', 'health'],
    queryFn: () => dcsApi.health(),
  })

  const dcs = data?.dcs || []
  const total = data?.total || 0
  const healthy = data?.healthy || 0
  const issues = data?.issues || 0

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-dark-900">Domain Controllers</h1>
        <p className="text-dark-500">Monitor domain controller health and roles</p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <StatCard label="Total DCs" value={total} icon={Database} color="primary" />
        <StatCard label="Healthy" value={healthy} icon={CheckCircle} color="success" />
        <StatCard label="Issues" value={issues} icon={AlertCircle} color={issues > 0 ? 'danger' : 'success'} />
      </div>

      <div className="card">
        {isLoading ? <div className="card-body flex items-center justify-center py-12"><Loader2 className="w-8 h-8 animate-spin text-primary-600" /></div> : (
          <div className="card-body">
            <div className="space-y-4">
              {dcs.map((dc: any) => (
                <div key={dc.name} className="border border-dark-200 rounded-lg p-4 hover:bg-dark-50 transition-colors">
                  <div className="flex flex-wrap items-center gap-4">
                    <div className="flex items-center gap-3">
                      <div className="w-12 h-12 rounded-xl bg-primary-100 flex items-center justify-center">
                        <HardDrive className="w-6 h-6 text-primary-600" />
                      </div>
                      <div>
                        <h3 className="font-semibold text-dark-900">{dc.name}</h3>
                        <p className="text-sm text-dark-500">{dc.ip} • {dc.site || 'Default Site'}</p>
                      </div>
                    </div>
                    <div className="flex flex-wrap gap-2">
                      {dc.roles.pdc && <span className="badge-primary"><Shield className="w-3 h-3" /> PDC</span>}
                      {dc.roles.rid && <span className="badge-info"><Database className="w-3 h-3" /> RID</span>}
                      {dc.roles.infrastructure && <span className="badge-warning"><Globe className="w-3 h-3" /> Infra</span>}
                      {dc.roles.schema && <span className="badge-purple"><Shield className="w-3 h-3" /> Schema</span>}
                      {dc.roles.domain_naming && <span className="badge-pink"><Globe className="w-3 h-3" /> Domain Naming</span>}
                      {dc.roles.gc && <span className="badge-success"><Database className="w-3 h-3" /> GC</span>}
                    </div>
                    <div className="flex-1" />
                    <div className="flex items-center gap-6 text-sm text-dark-500">
                      <span className="flex items-center gap-1"><Cpu className="w-4 h-4" /> {dc.cpu !== undefined ? `${dc.cpu}%` : '—'}</span>
                      <span className="flex items-center gap-1"><MemoryStick className="w-4 h-4" /> {dc.memory !== undefined ? `${dc.memory}%` : '—'}</span>
                      <span className="flex items-center gap-1"><Database className="w-4 h-4" /> {dc.disk_free_gb !== undefined ? `${dc.disk_free_gb} GB free` : '—'}</span>
                      <span className={clsx('flex items-center gap-1', dc.replication === 'success' ? 'text-green-600' : 'text-red-600')}>
                        <Wifi className="w-4 h-4" /> {dc.replication || '—'}
                      </span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )
        )}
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

function getColorClass(color: string) {
  const colors = { primary: 'bg-primary-100 text-primary-700', success: 'bg-green-100 text-green-700', warning: 'bg-yellow-100 text-yellow-700', danger: 'bg-red-100 text-red-700', info: 'bg-blue-100 text-blue-700', purple: 'bg-purple-100 text-purple-700', pink: 'bg-pink-100 text-pink-700' }
  return colors[color as keyof typeof colors] || colors.primary
}