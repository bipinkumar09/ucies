import React from 'react'
import { Outlet, NavLink, useNavigate } from 'react-router-dom'
import { useAuthStore } from '../stores/authStore'
import {
  LayoutDashboard,
  Server,
  FileText,
  Database,
  Lightbulb,
  GitBranch,
  FileCheck,
  AlertTriangle,
  Settings,
  LogOut,
  Menu,
  X,
  Shield,
  Activity,
} from 'lucide-react'

const navigation = [
  { name: 'Dashboard', href: '/dashboard', icon: LayoutDashboard },
  { name: 'Domains', href: '/domains', icon: Server },
  { name: 'Assessments', href: '/assessments', icon: FileCheck },
  { name: 'Evidence', href: '/evidence', icon: Database },
  { name: 'Knowledge', href: '/knowledge', icon: Lightbulb },
  { name: 'Gates', href: '/gates', icon: GitBranch },
  { name: 'Reports', href: '/reports', icon: FileText },
  { name: 'Constitutional Halt', href: '/halt', icon: AlertTriangle, warning: true },
  { name: 'Settings', href: '/settings', icon: Settings },
]

export function Layout() {
  const { callerIdentity, authority, logout, isAuthenticated } = useAuthStore()
  const navigate = useNavigate()
  const [sidebarOpen, setSidebarOpen] = React.useState(false)
  const [haltStatus, setHaltStatus] = React.useState<{ active: boolean } | null>(null)

  React.useEffect(() => {
    const checkHalt = async () => {
      try {
        const res = await fetch('/api/constitutional-halt')
        if (res.ok) {
          setHaltStatus(await res.json())
        }
      } catch {
        setHaltStatus({ active: false })
      }
    }
    checkHalt()
    const interval = setInterval(checkHalt, 30000)
    return () => clearInterval(interval)
  }, [])

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  if (!isAuthenticated) {
    return <Outlet />
  }

  return (
    <div className="app-layout">
      <aside className={`sidebar ${sidebarOpen ? 'open' : ''}`} role="navigation" aria-label="Main navigation">
        <div className="sidebar-header">
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ color: 'var(--color-primary)' }}>
              <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
            </svg>
            <div>
              <h1 style={{ fontSize: '1.125rem', fontWeight: 700 }}>UCIES Ω∞</h1>
              <span className="badge badge-info" style={{ fontSize: '0.625rem' }}>Constitutional Governance</span>
            </div>
          </div>
        </div>

        <nav className="sidebar-nav" aria-label="Sidebar navigation">
          <div className="nav-section">
            <div className="nav-section-title">Core</div>
            {navigation.slice(0, 2).map((item) => (
              <NavLink
                key={item.name}
                to={item.href}
                className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
                onClick={() => setSidebarOpen(false)}
                end={item.href === '/dashboard'}
              >
                <item.icon aria-hidden="true" />
                {item.name}
              </NavLink>
            ))}
          </div>

          <div className="nav-section">
            <div className="nav-section-title">Data</div>
            {navigation.slice(2, 6).map((item) => (
              <NavLink
                key={item.name}
                to={item.href}
                className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
                onClick={() => setSidebarOpen(false)}
              >
                <item.icon aria-hidden="true" />
                {item.name}
              </NavLink>
            ))}
          </div>

          <div className="nav-section">
            <div className="nav-section-title">Governance</div>
            {navigation.slice(6).map((item) => (
              <NavLink
                key={item.name}
                to={item.href}
                className={({ isActive }) => `nav-item ${isActive ? 'active' : ''} ${item.warning ? 'text-error' : ''}`}
                onClick={() => setSidebarOpen(false)}
              >
                <item.icon aria-hidden="true" />
                {item.name}
              </NavLink>
            ))}
          </div>
        </nav>

        <div style={{ padding: '16px', borderTop: '1px solid var(--color-border)' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '12px', padding: '0 12px' }}>
            <div style={{ width: '32px', height: '32px', borderRadius: '50%', background: 'var(--color-primary-light)', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--color-primary)', fontWeight: 600, fontSize: '0.875rem' }}>
              {callerIdentity?.charAt(0)?.toUpperCase() || 'U'}
            </div>
            <div style={{ flex: 1, minWidth: 0 }}>
              <p style={{ fontSize: '0.8125rem', fontWeight: 500, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{callerIdentity}</p>
              <p style={{ fontSize: '0.6875rem', color: 'var(--color-text-secondary)', textTransform: 'uppercase' }}>{authority}</p>
            </div>
          </div>
          <button onClick={handleLogout} className="btn btn-ghost" style={{ width: '100%', justifyContent: 'center', padding: '10px' }}>
            <LogOut style={{ width: '18px', height: '18px', marginRight: '8px' }} />
            Sign Out
          </button>
        </div>
      </aside>

      <div className="main-content">
        <header className="top-bar">
          <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
            <button
              onClick={() => setSidebarOpen(!sidebarOpen)}
              className="btn btn-ghost btn-sm"
              aria-label={sidebarOpen ? 'Close sidebar' : 'Open sidebar'}
              style={{ display: 'none' }}
            >
              {sidebarOpen ? <X size={20} /> : <Menu size={20} />}
            </button>
            <h1 style={{ fontSize: '1.25rem', fontWeight: 600 }}>Dashboard</h1>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
            {haltStatus?.active && (
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', padding: '8px 12px', background: 'rgba(198, 40, 40, 0.1)', border: '1px solid var(--color-error)', borderRadius: 'var(--radius-md)', color: 'var(--color-error)', fontSize: '0.75rem', fontWeight: 600 }}>
                <Shield size={16} />
                <span>CONSTITUTIONAL HALT ACTIVE</span>
                <a href="/halt" className="btn btn-ghost btn-sm" style={{ padding: '4px 8px', color: 'var(--color-error)' }}>
                  View Details
                </a>
              </div>
            )}

            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Activity size={16} style={{ color: 'var(--color-success)' }} />
              <span style={{ fontSize: '0.75rem', color: 'var(--color-text-secondary)' }}>API Connected</span>
            </div>
          </div>
        </header>

        <main className="page-content" role="main">
          <Outlet />
        </main>
      </div>

      {sidebarOpen && (
        <div
          className="sidebar-overlay"
          onClick={() => setSidebarOpen(false)}
          style={{
            position: 'fixed',
            inset: 0,
            background: 'rgba(0,0,0,0.3)',
            zIndex: 99,
            display: 'block',
          }}
          aria-hidden="true"
        />
      )}
    </div>
  )
}