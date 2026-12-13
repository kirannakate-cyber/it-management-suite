import { Routes, Route, Navigate } from 'react-router-dom'
import { useAuth } from './store/authStore'
import Layout from './components/Layout'
import Login from './pages/Login'
import Dashboard from './pages/Dashboard'
import Computers from './pages/Computers'
import ComputerDetail from './pages/ComputerDetail'
import Groups from './pages/Groups'
import Monitoring from './pages/Monitoring'
import Alerts from './pages/Alerts'
import Deployments from './pages/Deployments'
import Packages from './pages/Packages'
import ADUsers from './pages/ADUsers'
import ADComputers from './pages/ADComputers'
import ADGroups from './pages/ADGroups'
import ADOUs from './pages/ADOUs'
import GPOs from './pages/GPOs'
import DomainControllers from './pages/DomainControllers'
import Security from './pages/Security'
import Patches from './pages/Patches'
import Tickets from './pages/Tickets'
import Assets from './pages/Assets'
import Licenses from './pages/Licenses'
import Network from './pages/Network'
import Reports from './pages/Reports'
import Settings from './pages/Settings'
import Audit from './pages/Audit'

function PrivateRoute({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth()

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-4 border-primary-500 border-t-transparent"></div>
      </div>
    )
  }

  if (!user) {
    return <Navigate to="/login" replace />
  }

  return <>{children}</>
}

function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route
        element={
          <PrivateRoute>
            <Layout />
          </PrivateRoute>
        }
      >
        <Route path="/" element={<Navigate to="/dashboard" replace />} />
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/computers" element={<Computers />} />
        <Route path="/computers/:id" element={<ComputerDetail />} />
        <Route path="/groups" element={<Groups />} />
        <Route path="/monitoring" element={<Monitoring />} />
        <Route path="/alerts" element={<Alerts />} />
        <Route path="/deployments" element={<Deployments />} />
        <Route path="/packages" element={<Packages />} />
        <Route path="/ad/users" element={<ADUsers />} />
        <Route path="/ad/computers" element={<ADComputers />} />
        <Route path="/ad/groups" element={<ADGroups />} />
        <Route path="/ad/ous" element={<ADOUs />} />
        <Route path="/ad/gpos" element={<GPOs />} />
        <Route path="/ad/dcs" element={<DomainControllers />} />
        <Route path="/security" element={<Security />} />
        <Route path="/patches" element={<Patches />} />
        <Route path="/tickets" element={<Tickets />} />
        <Route path="/assets" element={<Assets />} />
        <Route path="/licenses" element={<Licenses />} />
        <Route path="/network" element={<Network />} />
        <Route path="/reports" element={<Reports />} />
        <Route path="/settings" element={<Settings />} />
        <Route path="/audit" element={<Audit />} />
      </Route>
    </Routes>
  )
}

export default App