import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { settingsApi } from '../services/api'
import { clsx } from 'clsx'
import { Settings, Loader2, Save, Database, Shield, Bell, Users, Globe, HardDrive, Cpu, Zap, Key, Wifi, Terminal, Eye, EyeOff } from 'lucide-react'

const categories = [
  { key: 'general', label: 'General', icon: Settings },
  { key: 'monitoring', label: 'Monitoring', icon: Activity },
  { key: 'alerts', label: 'Alerts', icon: Bell },
  { key: 'deployment', label: 'Deployment', icon: Box },
  { key: 'security', label: 'Security', icon: Shield },
  { key: 'notifications', label: 'Notifications', icon: Bell },
  { key: 'active_directory', label: 'Active Directory', icon: Users },
  { key: 'wsus', label: 'WSUS', icon: Database },
  { key: 'snmp', label: 'SNMP', icon: Wifi },
  { key: 'agent', label: 'Agent', icon: Cpu },
]

import { Activity, Box, Database, Wifi, Cpu, Users, Shield, Bell } from 'lucide-react'

export default function Settings() {
  const [activeCategory, setActiveCategory] = useState('general')
  const [settings, setSettings] = useState<any>({})
  const [saving, setSaving] = useState(false)

  const { data } = useQuery({
    queryKey: ['settings', activeCategory],
    queryFn: () => settingsApi.get(activeCategory),
  })

  const handleSave = async () => {
    setSaving(true)
    try {
      await settingsApi.bulkUpdate({ [activeCategory]: settings[activeCategory] || {} })
      toast.success('Settings saved')
    } catch (e) {
      toast.error('Failed to save settings')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-dark-900">Settings</h1>
        <p className="text-dark-500">Configure system settings and preferences</p>
      </div>

      <div className="card">
        <div className="flex flex-col lg:flex-row">
          {/* Sidebar */}
          <div className="lg:w-56 border-r border-dark-200 p-4">
            <nav className="space-y-1">
              {categories.map(cat => (
                <button
                  key={cat.key}
                  onClick={() => setActiveCategory(cat.key)}
                  className={clsx(
                    'w-full flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-colors',
                    activeCategory === cat.key
                      ? 'bg-primary-50 text-primary-700'
                      : 'text-dark-600 hover:bg-dark-100 hover:text-dark-900'
                  )}
                >
                  <cat.icon className="w-5 h-5 flex-shrink-0" />
                  {cat.label}
                </button>
              ))}
            </nav>
          </div>

          {/* Content */}
          <div className="flex-1 p-6">
            {data && data[activeCategory] ? (
              <SettingsForm
                category={activeCategory}
                items={data[activeCategory]}
                settings={settings[activeCategory] || {}}
                onChange={(key, value) => {
                  setSettings(prev => ({
                    ...prev,
                    [activeCategory]: { ...prev[activeCategory], [key]: value }
                  }))
                }}
                onSave={handleSave}
                saving={saving}
              />
            ) : (
              <div className="flex items-center justify-center h-64">
                <Loader2 className="w-8 h-8 animate-spin text-primary-600" />
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}

function SettingsForm({ items, settings, onChange, onSave, saving }: any) {
  return (
    <form onSubmit={e => { e.preventDefault(); onSave() }}>
      <div className="space-y-6">
        {items.map((item: any) => (
          <SettingField key={item.key} item={item} value={settings[item.key] ?? item.value} onChange={onChange} />
        ))}
      </div>
      <div className="flex justify-end gap-3 pt-6 border-t border-dark-200 mt-6">
        <button type="submit" disabled={saving} className="btn-primary">
          {saving ? 'Saving...' : 'Save Changes'}
          <Save className="w-4 h-4" />
        </button>
      </div>
    </form>
  )
}

function SettingField({ item, value, onChange }: any) {
  const { key, label: description, type } = item
  const label = key.split('_').map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(' ')

  if (type === 'boolean') {
    return (
      <label className="flex items-center justify-between cursor-pointer">
        <div>
          <p className="font-medium text-dark-900">{label}</p>
          <p className="text-sm text-dark-500">{item.description}</p>
        </div>
        <input
          type="checkbox"
          checked={value}
          onChange={e => onChange(key, e.target.checked)}
          className="w-5 h-5 rounded border-dark-300 text-primary-600 focus:ring-primary-500"
        />
      </label>
    )
  }

  if (type === 'password') {
    return (
      <div>
        <label className="label">{label}</label>
        <div className="relative">
          <input
            type="password"
            value={value}
            onChange={e => onChange(key, e.target.value)}
            className="input pr-12"
            placeholder="••••••••"
          />
        </div>
        <p className="text-xs text-dark-500 mt-1">{item.description}</p>
      </div>
    )
  }

  if (type === 'json') {
    return (
      <div>
        <label className="label">{label}</label>
        <textarea
          value={JSON.stringify(value, null, 2)}
          onChange={e => { try { onChange(key, JSON.parse(e.target.value)) } catch {} }}
          className="input font-mono text-sm"
          rows={4}
          placeholder="JSON value"
        />
        <p className="text-xs text-dark-500 mt-1">{item.description}</p>
      </div>
    )
  }

  if (type === 'number') {
    return (
      <div>
        <label className="label">{label}</label>
        <input
          type="number"
          value={value}
          onChange={e => onChange(key, Number(e.target.value))}
          className="input"
        />
        <p className="text-xs text-dark-500 mt-1">{item.description}</p>
      </div>
    )
  }

  return (
    <div>
      <label className="label">{label}</label>
      <input
        type="text"
        value={value}
        onChange={e => onChange(key, e.target.value)}
        className="input"
        placeholder={item.description}
      />
      <p className="text-xs text-dark-500 mt-1">{item.description}</p>
    </div>
  )
}

import toast from 'react-hot-toast'