import { useState } from 'react'
import { reportsApi } from '../services/api'
import { clsx } from 'clsx'
import { FileText, Download, Loader2, Database, Shield, RefreshCw, Ticket, Key, Box, Users, HardDrive } from 'lucide-react'

const reports = [
  { id: 'computers', title: 'Computer Inventory', description: 'Complete hardware and software inventory of all computers', icon: Monitor, category: 'Inventory' },
  { id: 'software', title: 'Software Inventory', description: 'Installed applications across all computers', icon: Box, category: 'Inventory' },
  { id: 'vulnerabilities', title: 'Vulnerability Report', description: 'Security vulnerabilities with severity and patch status', icon: Shield, category: 'Security' },
  { id: 'compliance', title: 'Compliance Report', description: 'Security compliance status by category and computer', icon: CheckCircle, category: 'Security' },
  { id: 'patches', title: 'Patch Compliance', description: 'Windows update compliance across all computers', icon: RefreshCw, category: 'Patches' },
  { id: 'deployments', title: 'Deployment History', description: 'Software deployment success/failure history', icon: Box, category: 'Deployments' },
  { id: 'adUsers', title: 'AD Users Report', description: 'Active Directory user accounts and status', icon: Users, category: 'Active Directory' },
  { id: 'assets', title: 'Asset Summary', description: 'Complete asset inventory with lifecycle status', icon: Database, category: 'Assets' },
]

import { Monitor, Box, Shield, CheckCircle, RefreshCw, Users, Database, Database as Db } from 'lucide-react'

export default function Reports() {
  const [format, setFormat] = useState<'json' | 'csv'>('csv')

  const generateReport = async (reportId: string) => {
    try {
      let blob: Blob
      switch (reportId) {
        case 'computers':
          blob = await reportsApi.computers({ format })
          break
        case 'software':
          blob = await reportsApi.software({ format })
          break
        case 'vulnerabilities':
          blob = await reportsApi.vulnerabilities({ format })
          break
        case 'compliance':
          blob = await reportsApi.compliance({ format })
          break
        case 'patches':
          blob = await reportsApi.patches({ format })
          break
        case 'deployments':
          blob = await reportsApi.deployments({ format })
          break
        case 'adUsers':
          blob = await reportsApi.adUsers({ format })
          break
        case 'assets':
          blob = await reportsApi.assets({ format })
          break
        default:
          return
      }

      const url = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `${reportId}-report.${format}`
      document.body.appendChild(a)
      a.click()
      window.URL.revokeObjectURL(url)
      document.body.removeChild(a)
    } catch (error) {
      console.error('Report generation failed:', error)
      toast.error('Failed to generate report')
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-dark-900">Reports</h1>
          <p className="text-dark-500">Generate and export detailed reports</p>
        </div>
        <div className="flex items-center gap-3">
          <span className="text-sm text-dark-500">Format:</span>
          <select value={format} onChange={e => setFormat(e.target.value as any)} className="input w-auto">
            <option value="csv">CSV</option>
            <option value="json">JSON</option>
          </select>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {reports.map(report => (
          <ReportCard key={report.id} report={report} onGenerate={generateReport} format={format} />
        ))}
      </div>
    </div>
  )
}

function ReportCard({ report, onGenerate, format }: any) {
  return (
    <div className="card hover:shadow-md transition-shadow">
      <div className="card-body">
        <div className="flex items-start gap-4">
          <div className={clsx('w-12 h-12 rounded-xl flex items-center justify-center flex-shrink-0', `bg-${report.category.toLowerCase().replace(' ', '-')}-100 text-${report.category.toLowerCase().replace(' ', '-')}-600`)}>
            <report.icon className="w-6 h-6" />
          </div>
          <div className="flex-1 min-w-0">
            <div className="flex items-center justify-between">
              <h3 className="font-semibold text-dark-900">{report.title}</h3>
              <span className="badge-primary text-xs">{report.category}</span>
            </div>
            <p className="text-sm text-dark-500 mt-1">{report.description}</p>
            <button
              onClick={() => onGenerate(report.id)}
              className="btn-secondary btn-sm mt-3"
            >
              <Download className="w-4 h-4" />
              Export {format.toUpperCase()}
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}

import { Download, CheckCircle } from 'lucide-react'
import toast from 'react-hot-toast'