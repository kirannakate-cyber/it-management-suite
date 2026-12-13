import { useState, useEffect } from 'react'
import { Outlet, NavLink, useNavigate, useLocation } from 'react-router-dom'
import { useAuth } from '../store/authStore'
import {
  LayoutDashboard,
  Monitor,
  Users,
  Server,
  Network,
  AlertTriangle,
  Box,
  Package,
  Shield,
  RefreshCw,
  Ticket,
  Database,
  Key,
  Wifi,
  FileText,
  Settings,
  LogOut,
  Menu,
  X,
  Bell,
  User,
  ChevronDown,
  Search,
  Home,
  Activity,
  HardDrive,
  Cpu,
  MemoryStick,
  Globe,
  Lock,
  Terminal,
  Zap,
  Eye,
  MoreVertical,
} from 'lucide-react'
import { clsx } from 'clsx'

const navigation = [
  { name: 'Dashboard', href: '/dashboard', icon: LayoutDashboard },
  { name: 'Computers', href: '/computers', icon: Monitor },
  { name: 'Groups', href: '/groups', icon: Users },
  { name: 'Monitoring', href: '/monitoring', icon: Activity },
  { name: 'Alerts', href: '/alerts', icon: AlertTriangle },
  { name: 'Deployments', href: '/deployments', icon: Box },
  { name: 'Packages', href: '/packages', icon: Package },
  { name: 'Active Directory', href: '#', icon: Server, children: [
    { name: 'Users', href: '/ad/users', icon: Users },
    { name: 'Computers', href: '/ad/computers', icon: Monitor },
    { name: 'Groups', href: '/ad/groups', icon: Users },
    { name: 'OUs', href: '/ad/ous', icon: Database },
    { name: 'GPOs', href: '/ad/gpos', icon: FileText },
    { name: 'Domain Controllers', href: '/ad/dcs', icon: HardDrive },
  ]},
  { name: 'Security', href: '/security', icon: Shield },
  { name: 'Patches', href: '/patches', icon: RefreshCw },
  { name: 'Tickets', href: '/tickets', icon: Ticket },
  { name: 'Assets', href: '/assets', icon: Database },
  { name: 'Licenses', href: '/licenses', icon: Key },
  { name: 'Network', href: '/network', icon: Wifi },
  { name: 'Reports', href: '/reports', icon: FileText },
  { name: 'Audit', href: '/audit', icon: Terminal },
  { name: 'Settings', href: '/settings', icon: Settings },
]

export default function Layout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [expandedMenus, setExpandedMenus] = useState<Set<string>>(new Set())
  const [userMenuOpen, setUserMenuOpen] = useState(false)
  const [alertCount, setAlertCount] = useState(0)

  // Fetch alert count periodically
  useEffect(() => {
    const fetchAlerts = async () => {
      try {
        const res = await fetch('/api/v1/alerts/summary')
        const data = await res.json()
        setAlertCount(data.total_active || 0)
      } catch (e) {
        console.error('Failed to fetch alerts')
      }
    }
    fetchAlerts()
    const interval = setInterval(fetchAlerts, 60000)
    return () => clearInterval(interval)
  }, [])

  const toggleMenu = (name: string) => {
    setExpandedMenus(prev => {
      const next = new Set(prev)
      if (next.has(name)) next.delete(name)
      else next.add(name)
      return next
    })
  }

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  return (
    <div className="min-h-screen bg-dark-50">
      {/* Mobile sidebar overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/50 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={clsx(
          'fixed lg:static inset-y-0 left-0 z-50 w-64 bg-white border-r border-dark-200 transform transition-transform duration-300 ease-in-out',
          sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        )}
      >
        <div className="flex flex-col h-full">
          {/* Logo */}
          <div className="flex items-center gap-3 px-4 py-5 border-b border-dark-200">
            <div className="w-10 h-10 rounded-xl bg-primary-600 flex items-center justify-center">
              <Cpu className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-dark-900">IT Management</h1>
              <p className="text-xs text-dark-500">Enterprise Suite</p>
            </div>
          </div>

          {/* Navigation */}
          <nav className="flex-1 overflow-y-auto p-3 space-y-1" aria-label="Main navigation">
            {navigation.map((item) => {
              const hasChildren = !!item.children
              const isExpanded = expandedMenus.has(item.name)
              const isActive = location.pathname === item.href
              const isChildActive = item.children?.some(child => location.pathname === child.href)

              if (hasChildren) {
                return (
                  <div key={item.name}>
                    <button
                      onClick={() => toggleMenu(item.name)}
                      className={clsx(
                        'w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-dark-600 hover:bg-primary-50 hover:text-primary-700 transition-all duration-200 font-medium',
                        (isExpanded || isChildActive) && 'bg-primary-50 text-primary-700'
                      )}
                      aria-expanded={isExpanded}
                    >
                      <item.icon className="w-5 h-5 flex-shrink-0" />
                      <span className="flex-1 truncate">{item.name}</span>
                      <ChevronDown
                        className={clsx('w-4 h-4 flex-shrink-0 transition-transform', isExpanded && 'rotate-180')}
                      />
                    </button>
                    {isExpanded && (
                      <ul className="mt-1 ml-2 space-y-1 animate-slide-in">
                        {item.children!.map((child) => (
                          <li key={child.name}>
                            <NavLink
                              to={child.href}
                              className={({ isActive }) => clsx(
                                'flex items-center gap-2 px-3 py-2 rounded-lg text-sm text-dark-600 hover:bg-primary-50 hover:text-primary-700 transition-colors',
                                isActive && 'bg-primary-50 text-primary-700 font-medium'
                              )}
                            >
                              <child.icon className="w-4 h-4" />
                              {child.name}
                            </NavLink>
                          </li>
                        ))}
                      </ul>
                    )}
                  </div>
                )
              }

              return (
                <NavLink
                  key={item.name}
                  to={item.href}
                  className={({ isActive }) => clsx(
                    'flex items-center gap-3 px-3 py-2.5 rounded-lg text-dark-600 hover:bg-primary-50 hover:text-primary-700 transition-all duration-200 font-medium',
                    isActive && 'bg-primary-50 text-primary-700 border-l-2 border-primary-600 pl-[calc(0.75rem-2px)]'
                  )}
                >
                  <item.icon className="w-5 h-5 flex-shrink-0" />
                  {item.name}
                </NavLink>
              )
            })}
          </nav>

          {/* User info */}
          <div className="p-3 border-t border-dark-200">
            <div className="flex items-center gap-3 px-3 py-2">
              <div className="w-8 h-8 rounded-full bg-primary-100 flex items-center justify-center">
                <User className="w-5 h-5 text-primary-700" />
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-dark-900 truncate">{user?.full_name || user?.username}</p>
                <p className="text-xs text-dark-500 capitalize">{user?.role?.replace('_', ' ')}</p>
              </div>
            </div>
          </div>
        </div>
      </aside>

      {/* Main content */}
      <div className="lg:pl-64">
        {/* Top bar */}
        <header className="sticky top-0 z-30 bg-white border-b border-dark-200">
          <div className="flex items-center justify-between h-16 px-4 lg:px-6">
            {/* Mobile menu button */}
            <button
              className="lg:hidden p-2 rounded-lg text-dark-600 hover:bg-dark-100"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open menu"
            >
              <Menu className="w-6 h-6" />
            </button>

            {/* Page title */}
            <div className="flex-1 lg:flex-none">
              <h1 className="text-lg font-semibold text-dark-900">
                {navigation.find(n => n.href === location.pathname)?.name || 'Dashboard'}
              </h1>
            </div>

            {/* Right side actions */}
            <div className="flex items-center gap-3">
              {/* Search */}
              <div className="hidden sm:block relative">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-400" />
                <input
                  type="search"
                  placeholder="Search computers, users, assets..."
                  className="input w-64 pl-10 pr-4"
                />
              </div>

              {/* Notifications */}
              <div className="relative">
                <button
                  className="relative p-2 rounded-lg text-dark-600 hover:bg-dark-100 transition-colors"
                  aria-label={`Notifications ${alertCount > 0 ? `(${alertCount})` : ''}`}
                >
                  <Bell className="w-5 h-5" />
                  {alertCount > 0 && (
                    <span className="absolute -top-1 -right-1 w-5 h-5 bg-red-500 text-white text-xs font-medium rounded-full flex items-center justify-center">
                      {alertCount > 9 ? '9+' : alertCount}
                    </span>
                  )}
                </button>
              </div>

              {/* User menu */}
              <div className="relative">
                <button
                  onClick={() => setUserMenuOpen(!userMenuOpen)}
                  className="flex items-center gap-2 p-1.5 rounded-lg hover:bg-dark-100 transition-colors"
                >
                  <div className="w-8 h-8 rounded-full bg-primary-100 flex items-center justify-center">
                    <User className="w-5 h-5 text-primary-700" />
                  </div>
                  <span className="hidden md:block text-sm font-medium text-dark-700">{user?.full_name || user?.username}</span>
                  <ChevronDown className="w-4 h-4 text-dark-400 hidden md:block" />
                </button>

                {userMenuOpen && (
                  <div className="dropdown animate-fade-in">
                    <div className="px-4 py-2 border-b border-dark-200">
                      <p className="text-sm font-medium text-dark-900">{user?.full_name || user?.username}</p>
                      <p className="text-xs text-dark-500">{user?.email}</p>
                      <p className="text-xs text-dark-500 capitalize">{user?.role?.replace('_', ' ')}</p>
                    </div>
                    <NavLink
                      to="/settings"
                      className="dropdown-item"
                      onClick={() => setUserMenuOpen(false)}
                    >
                      <Settings className="w-4 h-4" />
                      Settings
                    </NavLink>
                    <hr className="my-1 border-dark-200" />
                    <button
                      onClick={handleLogout}
                      className="dropdown-item w-full text-left text-red-600"
                    >
                      <LogOut className="w-4 h-4" />
                      Log out
                    </button>
                  </div>
                )}
              </div>
            </div>
          </div>
        </header>

        {/* Page content */}
        <main className="p-4 lg:p-6">
          <Outlet />
        </main>
      </div>
    </div>
  )
}