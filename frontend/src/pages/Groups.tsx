import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { groupsApi } from '../services/api'
import { Plus, Search, ChevronRight, ChevronDown, Users, Zap, Trash2, Edit, RefreshCw } from 'lucide-react'
import { clsx } from 'clsx'
import { ComputerGroup } from '../types'
import toast from 'react-hot-toast'

export default function Groups() {
  const queryClient = useQueryClient()
  const [search, setSearch] = useState('')
  const [expandedGroups, setExpandedGroups] = useState<Set<string>>(new Set())

  const { data, isLoading, refetch } = useQuery({
    queryKey: ['groups', 'tree'],
    queryFn: () => groupsApi.tree(),
  })

  const createMutation = useMutation({
    mutationFn: (data: any) => groupsApi.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['groups'] })
      toast.success('Group created')
    },
    onError: () => toast.error('Failed to create group'),
  })

  const deleteMutation = useMutation({
    mutationFn: (id: string) => groupsApi.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['groups'] })
      toast.success('Group deleted')
    },
    onError: () => toast.error('Failed to delete group'),
  })

  const toggleExpanded = (id: string) => {
    setExpandedGroups(prev => {
      const next = new Set(prev)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })
  }

  const handleCreate = (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault()
    const formData = new FormData(e.currentTarget)
    createMutation.mutate({
      name: formData.get('name'),
      description: formData.get('description'),
      is_dynamic: formData.get('is_dynamic') === 'on',
    })
    ;(e.target as HTMLFormElement).reset()
  }

  function renderGroup(group: ComputerGroup, depth = 0) {
    const isExpanded = expandedGroups.has(group.id)
    const hasChildren = group.children && group.children.length > 0

    return (
      <div key={group.id} className={clsx('transition-all', depth > 0 && 'ml-6 border-l-2 border-dark-200 pl-4')}>
        <div className="flex items-center gap-2 p-2 rounded-lg hover:bg-dark-50">
          {hasChildren && (
            <button
              onClick={() => toggleExpanded(group.id)}
              className={clsx('p-1 rounded text-dark-400 hover:text-dark-600', isExpanded && 'rotate-90')}
            >
              <ChevronRight className="w-4 h-4" />
            </button>
          )}
          <div className="flex items-center gap-2 flex-1 min-w-0">
            <div className={clsx('w-8 h-8 rounded-lg flex items-center justify-center', group.is_dynamic ? 'bg-purple-100' : 'bg-primary-100')}>
              {group.is_dynamic ? <Zap className="w-4 h-4 text-purple-600" /> : <Users className="w-4 h-4 text-primary-600" />}
            </div>
            <div className="flex-1 min-w-0">
              <p className="font-medium text-dark-900 truncate">{group.name}</p>
              <p className="text-xs text-dark-500 flex items-center gap-2">
                <span>{group.computer_count || 0} computers</span>
                {group.is_dynamic && <span className="badge-primary text-xs">Dynamic</span>}
              </p>
            </div>
            <div className="flex items-center gap-1">
              <button className="p-1.5 rounded-lg text-dark-400 hover:bg-dark-100 hover:text-dark-600" title="Edit">
                <Edit className="w-4 h-4" />
              </button>
              <button
                onClick={() => deleteMutation.mutate(group.id)}
                disabled={deleteMutation.isPending}
                className="p-1.5 rounded-lg text-dark-400 hover:bg-red-100 hover:text-red-600"
                title="Delete"
              >
                <Trash2 className="w-4 h-4" />
              </button>
            </div>
          </div>
        </div>

        {hasChildren && isExpanded && (
          <div className="mt-1 space-y-1">
            {group.children!.map(child => renderGroup(child, depth + 1))}
          </div>
        )}
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-dark-900">Computer Groups</h1>
          <p className="text-dark-500">Organize computers into static or dynamic groups</p>
        </div>
        <button
          className="btn-primary"
          onClick={() => document.getElementById('create-group-modal')?.classList.remove('hidden')}
        >
          <Plus className="w-4 h-4" />
          Create Group
        </button>
      </div>

      {/* Search */}
      <div className="card">
        <div className="card-body">
          <div className="relative max-w-md">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-400" />
            <input
              type="search"
              placeholder="Search groups..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="input pl-10"
            />
          </div>
        </div>
      </div>

      {/* Groups Tree */}
      <div className="card">
        <div className="card-body">
          {isLoading ? (
            <div className="flex items-center justify-center py-12">
              <RefreshCw className="w-8 h-8 animate-spin text-primary-600" />
            </div>
          ) : data && data.length === 0 ? (
            <div className="text-center py-12 text-dark-400">
              <Users className="w-12 h-12 mx-auto mb-4 text-dark-300" />
              <p>No groups yet. Create your first group!</p>
            </div>
          ) : (
            <div className="space-y-1 max-h-[600px] overflow-y-auto">
              {data?.map(group => renderGroup(group))}
            </div>
          )}
        </div>
      </div>

      {/* Create Group Modal */}
      <div id="create-group-modal" className="fixed inset-0 z-50 hidden items-center justify-center p-4 bg-black/50">
        <div className="bg-white rounded-xl shadow-xl w-full max-w-md animate-slide-in">
          <div className="p-4 border-b border-dark-200 flex items-center justify-between">
            <h3 className="text-lg font-semibold text-dark-900">Create Group</h3>
            <button onClick={() => document.getElementById('create-group-modal')?.classList.add('hidden')} className="text-dark-400 hover:text-dark-600">✕</button>
          </div>
          <form onSubmit={handleCreate} className="p-4 space-y-4">
            <div>
              <label className="label">Group Name</label>
              <input name="name" type="text" required className="input" placeholder="Enter group name" />
            </div>
            <div>
              <label className="label">Description</label>
              <textarea name="description" className="input" rows={3} placeholder="Optional description" />
            </div>
            <label className="flex items-center gap-2 cursor-pointer">
              <input name="is_dynamic" type="checkbox" className="w-4 h-4 rounded border-dark-300 text-primary-600 focus:ring-primary-500" />
              <span className="text-sm text-dark-700">Dynamic Group (auto-populate based on query)</span>
            </label>
            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => document.getElementById('create-group-modal')?.classList.add('hidden')} className="btn-secondary">Cancel</button>
              <button type="submit" disabled={createMutation.isPending} className="btn-primary">
                {createMutation.isPending ? 'Creating...' : 'Create Group'}
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  )
}