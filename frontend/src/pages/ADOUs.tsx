import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { adOUsApi } from '../services/api'
import { clsx } from 'clsx'
import { Database, Search, Loader2, ChevronRight, ChevronDown, FolderOpen, Folder } from 'lucide-react'
import { ADOU } from '../types'

export default function ADOUs() {
  const { data: tree } = useQuery({
    queryKey: ['adOUs', 'tree'],
    queryFn: () => adOUsApi.tree(),
  })

  const [expanded, setExpanded] = useState<Set<string>>(new Set())

  function renderOU(ou: ADOU & { children_list?: ADOU[] }) {
    const isExpanded = expanded.has(ou.distinguished_name)
    const hasChildren = ou.children_list && ou.children_list.length > 0

    return (
      <div key={ou.distinguished_name} className="ml-4 border-l-2 border-dark-200 pl-4">
        <div className="flex items-center gap-2 p-1.5 rounded hover:bg-dark-50">
          {hasChildren && (
            <button onClick={() => { setExpanded(prev => { const n = new Set(prev); isExpanded ? n.delete(ou.distinguished_name) : n.add(ou.distinguished_name); return n }) }} className={clsx('p-1 text-dark-400', isExpanded && 'rotate-90')}>
              <ChevronRight className="w-4 h-4" />
            </button>
          )}
          <div className="flex items-center gap-2">
            <div className="w-6 h-6 rounded flex items-center justify-center bg-yellow-100">
              {hasChildren ? (isExpanded ? <FolderOpen className="w-4 h-4 text-yellow-600" /> : <Folder className="w-4 h-4 text-yellow-600" />)} : <Folder className="w-4 h-4 text-yellow-600" />}
            </div>
            <span className="font-medium text-dark-900">{ou.name}</span>
            {ou.gpo_links && ou.gpo_links.length > 0 && <span className="badge-info">{ou.gpo_links.length} GPOs</span>}
            {ou.blocked_inheritance && <span className="badge-warning">Blocked</span>}
          </div>
        </div>
        {hasChildren && isExpanded && (
          <div className="mt-1 space-y-1">
            {ou.children_list!.map(child => renderOU(child))}
          </div>
        )}
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-dark-900">Active Directory OUs</h1>
        <p className="text-dark-500">Organizational Unit hierarchy</p>
      </div>

      <div className="card">
        <div className="card-body">
          {tree ? (
            <div className="space-y-1 max-h-[600px] overflow-y-auto">
              {tree.map(ou => renderOU(ou))}
            </div>
          ) : (
            <div className="flex items-center justify-center py-12">
              <Loader2 className="w-8 h-8 animate-spin text-primary-600" />
            </div>
          )}
        </div>
      </div>
    </div>
  )
}