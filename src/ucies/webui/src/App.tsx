import React from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import { Layout } from './components/Layout'
import { Dashboard } from './pages/Dashboard'
import { Domains } from './pages/Domains'
import { Assessments } from './pages/Assessments'
import { Evidence } from './pages/Evidence'
import { Knowledge } from './pages/Knowledge'
import { Gates } from './pages/Gates'
import { Reports } from './pages/Reports'
import { ConstitutionalHalt } from './pages/ConstitutionalHalt'
import { Settings } from './pages/Settings'
import { useAuthStore } from './stores/authStore'

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, checkAuth } = useAuthStore()

  React.useEffect(() => {
    checkAuth()
  }, [checkAuth])

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />
  }

  return <>{children}</>
}

function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route element={<ProtectedRoute><Layout /></ProtectedRoute>}>
        <Route path="/" element={<Navigate to="/dashboard" replace />} />
        <Route path="dashboard" element={<Dashboard />} />
        <Route path="domains" element={<Domains />} />
        <Route path="assessments" element={<Assessments />} />
        <Route path="evidence" element={<Evidence />} />
        <Route path="knowledge" element={<Knowledge />} />
        <Route path="gates" element={<Gates />} />
        <Route path="reports" element={<Reports />} />
        <Route path="halt" element={<ConstitutionalHalt />} />
        <Route path="settings" element={<Settings />} />
      </Route>
      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  )
}

function LoginPage() {
  const { login } = useAuthStore()
  const [credentials, setCredentials] = React.useState({ callerIdentity: '', authority: 'A2' })
  const [error, setError] = React.useState('')
  const [isLoading, setIsLoading] = React.useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setIsLoading(true)
    try {
      await login(credentials.callerIdentity, credentials.authority)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Login failed')
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div style={{
      minHeight: '100vh',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      background: 'var(--color-background)',
      padding: '24px'
    }}>
      <div className="card" style={{ width: '100%', maxWidth: '400px' }}>
        <div style={{ padding: '32px 24px' }}>
          <div style={{ textAlign: 'center', marginBottom: '32px' }}>
            <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ color: 'var(--color-primary)', marginBottom: '16px' }}>
              <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
            </svg>
            <h1 style={{ fontSize: '1.5rem', fontWeight: 700, marginBottom: '4px' }}>UCIES Ω∞</h1>
            <p style={{ color: 'var(--color-text-secondary)', fontSize: '0.875rem' }}>Constitutional Governance Dashboard</p>
          </div>

          <form onSubmit={handleSubmit}>
            {error && (
              <div className="badge badge-error" style={{ width: '100%', justifyContent: 'center', marginBottom: '16px' }}>
                {error}
              </div>
            )}

            <div style={{ marginBottom: '16px' }}>
              <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                Caller Identity
              </label>
              <input
                type="text"
                className="input"
                placeholder="e.g., svc-ml-platform, user@company.com"
                value={credentials.callerIdentity}
                onChange={(e) => setCredentials({ ...credentials, callerIdentity: e.target.value })}
                required
                disabled={isLoading}
              />
            </div>

            <div style={{ marginBottom: '24px' }}>
              <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                Authority Level
              </label>
              <select
                className="input"
                value={credentials.authority}
                onChange={(e) => setCredentials({ ...credentials, authority: e.target.value })}
                disabled={isLoading}
              >
                <option value="A1">A1 - Viewer</option>
                <option value="A2">A2 - Analyst</option>
                <option value="A3">A3 - Senior Analyst</option>
                <option value="A4">A4 - Lead Reviewer</option>
                <option value="A5">A5 - Constitutional Officer</option>
                <option value="A6">A6 - Governance Board</option>
                <option value="A7">A7 - Constitutional Authority</option>
              </select>
            </div>

            <button type="submit" className="btn btn-primary" style={{ width: '100%' }} disabled={isLoading}>
              {isLoading ? 'Connecting...' : 'Connect'}
            </button>
          </form>

          <div style={{ marginTop: '24px', paddingTop: '16px', borderTop: '1px solid var(--color-border)', fontSize: '0.75rem', color: 'var(--color-text-secondary)', textAlign: 'center' }}>
            <p>API endpoint: <code style={{ fontSize: '0.75rem' }}>http://localhost:8000</code></p>
            <p style={{ marginTop: '8px' }}>Requires UCIES API running with constitutional halt middleware</p>
          </div>
        </div>
      </div>
    </div>
  )
}

function App() {
  return <AppRoutes />
}

export default App