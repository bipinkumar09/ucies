import { useState, useEffect } from 'react'
import { User, Shield, Key, Bell, Database, Server, Palette, Globe, Save, CheckCircle, XCircle, Eye, EyeOff, FileText } from 'lucide-react'
import { useAuthStore } from '../stores/authStore'

interface UserSettings {
  callerIdentity: string
  authority: string
  theme: 'light' | 'dark' | 'system'
  language: string
  timezone: string
  notifications: {
    email: boolean
    halt: boolean
    assessment: boolean
    gate: boolean
    evidence: boolean
  }
  api: {
    baseUrl: string
    timeout: number
  }
}

export function Settings() {
  const { callerIdentity, authority, logout } = useAuthStore()
  const [settings, setSettings] = useState<UserSettings>({
    callerIdentity: '',
    authority: '',
    theme: 'system',
    language: 'en',
    timezone: 'UTC',
    notifications: {
      email: true,
      halt: true,
      assessment: true,
      gate: true,
      evidence: false,
    },
    api: {
      baseUrl: 'http://localhost:8000',
      timeout: 30000,
    },
  })
  const [loading, setLoading] = useState(false)
  const [saved, setSaved] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [showPasswordModal, setShowPasswordModal] = useState(false)
  const [passwordForm, setPasswordForm] = useState({
    currentPassword: '',
    newPassword: '',
    confirmPassword: '',
  })
  const [showApiKey, setShowApiKey] = useState(false)

  useEffect(() => {
    // Load settings from localStorage
    const stored = localStorage.getItem('ucies-settings')
    if (stored) {
      try {
        setSettings(JSON.parse(stored))
      } catch {
        // Ignore parse errors
      }
    }
    // Set current auth values
    if (callerIdentity) setSettings(s => ({ ...s, callerIdentity }))
    if (authority) setSettings(s => ({ ...s, authority }))
  }, [callerIdentity, authority])

  const handleSave = async () => {
    try {
      setLoading(true)
      setError(null)
      localStorage.setItem('ucies-settings', JSON.stringify(settings))
      setSaved(true)
      setTimeout(() => setSaved(false), 3000)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save settings')
    } finally {
      setLoading(false)
    }
  }

  const handleReset = () => {
    localStorage.removeItem('ucies-settings')
    setSettings({
      callerIdentity: callerIdentity || '',
      authority: authority || '',
      theme: 'system',
      language: 'en',
      timezone: 'UTC',
      notifications: {
        email: true,
        halt: true,
        assessment: true,
        gate: true,
        evidence: false,
      },
      api: {
        baseUrl: 'http://localhost:8000',
        timeout: 30000,
      },
    })
  }

  const handleLogout = () => {
    logout()
  }

  return (
    <div style={{ maxWidth: '900px' }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '24px', flexWrap: 'wrap', gap: '16px' }}>
        <div>
          <h1 style={{ fontSize: '1.75rem', fontWeight: 700 }}>Settings</h1>
          <p style={{ color: 'var(--color-text-secondary)', marginTop: '4px' }}>Manage your preferences and configuration</p>
        </div>
        <div style={{ display: 'flex', gap: '12px' }}>
          <button onClick={handleSave} className="btn btn-primary" disabled={loading}>
            <Save size={18} />
            {loading ? 'Saving...' : 'Save Changes'}
          </button>
        </div>
      </div>

      {error && (
        <div className="badge badge-error" style={{ width: '100%', justifyContent: 'center', marginBottom: '16px' }}>
          {error}
        </div>
      )}

      {saved && (
        <div className="badge badge-success" style={{ width: '100%', justifyContent: 'center', marginBottom: '16px' }}>
          <CheckCircle size={16} style={{ marginRight: '8px' }} />
          Settings saved successfully
        </div>
      )}

      {/* Profile Section */}
      <div className="card" style={{ marginBottom: '24px' }}>
        <div style={{ padding: '20px 24px', borderBottom: '1px solid var(--color-border)' }}>
          <h2 style={{ fontSize: '1rem', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '8px' }}>
            <User size={20} />
            Profile & Authentication
          </h2>
        </div>
        <div style={{ padding: '24px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '16px', marginBottom: '24px', padding: '16px', background: 'var(--color-background)', borderRadius: 'var(--radius-md)' }}>
            <div style={{ width: '56px', height: '56px', borderRadius: '50%', background: 'var(--color-primary-light)', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--color-primary)', fontWeight: 600, fontSize: '1.25rem' }}>
              {callerIdentity?.charAt(0)?.toUpperCase() || 'U'}
            </div>
            <div>
              <h3 style={{ fontSize: '1.125rem', fontWeight: 600 }}>{callerIdentity || 'Not authenticated'}</h3>
              <p style={{ color: 'var(--color-text-secondary)', marginTop: '2px' }}>
                <span className="badge badge-info" style={{ fontSize: '0.625rem' }}>{authority || 'Unknown'}</span>
              </p>
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))', gap: '16px' }}>
            <div>
              <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                Caller Identity
              </label>
              <input
                type="text"
                className="input"
                value={settings.callerIdentity}
                onChange={(e) => setSettings({ ...settings, callerIdentity: e.target.value })}
                disabled
              />
              <p style={{ fontSize: '0.6875rem', color: 'var(--color-text-secondary)', marginTop: '4px' }}>Set at login - cannot be changed here</p>
            </div>
            <div>
              <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                Authority Level
              </label>
              <input
                type="text"
                className="input"
                value={settings.authority}
                onChange={(e) => setSettings({ ...settings, authority: e.target.value })}
                disabled
              />
              <p style={{ fontSize: '0.6875rem', color: 'var(--color-text-secondary)', marginTop: '4px' }}>Set at login - cannot be changed here</p>
            </div>
          </div>

          <div style={{ marginTop: '24px', paddingTop: '24px', borderTop: '1px solid var(--color-border)', display: 'flex', gap: '12px' }}>
            <button onClick={() => setShowPasswordModal(true)} className="btn btn-secondary">
              <Key size={16} style={{ marginRight: '8px' }} />
              Change Password
            </button>
            <button onClick={handleLogout} className="btn btn-ghost" style={{ color: 'var(--color-error)' }}>
              <XCircle size={16} style={{ marginRight: '8px' }} />
              Sign Out
            </button>
          </div>
        </div>
      </div>

      {/* Appearance Section */}
      <div className="card" style={{ marginBottom: '24px' }}>
        <div style={{ padding: '20px 24px', borderBottom: '1px solid var(--color-border)' }}>
          <h2 style={{ fontSize: '1rem', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Palette size={20} />
            Appearance
          </h2>
        </div>
        <div style={{ padding: '24px' }}>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))', gap: '16px' }}>
            <div>
              <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                Theme
              </label>
              <select
                className="input"
                value={settings.theme}
                onChange={(e) => {
                  const newTheme = e.target.value as 'light' | 'dark' | 'system'
                  setSettings({ ...settings, theme: newTheme })
                  document.documentElement.setAttribute('data-theme', newTheme)
                }}
              >
                <option value="system">System Default</option>
                <option value="light">Light</option>
                <option value="dark">Dark</option>
              </select>
            </div>
            <div>
              <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                Language
              </label>
              <select
                className="input"
                value={settings.language}
                onChange={(e) => setSettings({ ...settings, language: e.target.value })}
              >
                <option value="en">English</option>
                <option value="es">Español</option>
                <option value="fr">Français</option>
                <option value="de">Deutsch</option>
                <option value="ja">日本語</option>
                <option value="zh">中文</option>
              </select>
            </div>
            <div>
              <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                Timezone
              </label>
              <select
                className="input"
                value={settings.timezone}
                onChange={(e) => setSettings({ ...settings, timezone: e.target.value })}
              >
                <option value="UTC">UTC</option>
                <option value="America/New_York">Eastern Time (US)</option>
                <option value="America/Chicago">Central Time (US)</option>
                <option value="America/Denver">Mountain Time (US)</option>
                <option value="America/Los_Angeles">Pacific Time (US)</option>
                <option value="Europe/London">London</option>
                <option value="Europe/Paris">Paris</option>
                <option value="Asia/Tokyo">Tokyo</option>
                <option value="Asia/Shanghai">Shanghai</option>
                <option value="Australia/Sydney">Sydney</option>
              </select>
            </div>
          </div>
        </div>
      </div>

      {/* Notifications Section */}
      <div className="card" style={{ marginBottom: '24px' }}>
        <div style={{ padding: '20px 24px', borderBottom: '1px solid var(--color-border)' }}>
          <h2 style={{ fontSize: '1rem', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Bell size={20} />
            Notifications
          </h2>
        </div>
        <div style={{ padding: '24px' }}>
          <p style={{ fontSize: '0.8125rem', color: 'var(--color-text-secondary)', marginBottom: '16px' }}>
            Configure which events trigger notifications
          </p>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '12px' }}>
            {Object.entries(settings.notifications).map(([key, value]) => (
              <label key={key} style={{ display: 'flex', alignItems: 'center', gap: '12px', padding: '12px', background: 'var(--color-background)', borderRadius: 'var(--radius-md)', cursor: 'pointer' }}>
                <input
                  type="checkbox"
                  checked={value}
                  onChange={(e) => setSettings({ ...settings, notifications: { ...settings.notifications, [key]: e.target.checked } })}
                  style={{ width: '18px', height: '18px', accentColor: 'var(--color-primary)' }}
                />
                <span style={{ fontSize: '0.875rem', fontWeight: 500, textTransform: 'capitalize' }}>{key}</span>
              </label>
            ))}
          </div>
        </div>
      </div>

      {/* API Configuration Section */}
      <div className="card" style={{ marginBottom: '24px' }}>
        <div style={{ padding: '20px 24px', borderBottom: '1px solid var(--color-border)' }}>
          <h2 style={{ fontSize: '1rem', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Server size={20} />
            API Configuration
          </h2>
        </div>
        <div style={{ padding: '24px' }}>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))', gap: '16px' }}>
            <div>
              <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                API Base URL
              </label>
              <div style={{ display: 'flex', gap: '8px' }}>
                <input
                  type="text"
                  className="input"
                  value={settings.api.baseUrl}
                  onChange={(e) => setSettings({ ...settings, api: { ...settings.api, baseUrl: e.target.value } })}
                  style={{ flex: 1 }}
                />
                <button onClick={() => { setSettings({ ...settings, api: { ...settings.api, baseUrl: 'http://localhost:8000' } }) }} className="btn btn-ghost btn-sm">
                  Reset
                </button>
              </div>
            </div>
            <div>
              <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                Request Timeout (ms)
              </label>
              <input
                type="number"
                className="input"
                value={settings.api.timeout}
                onChange={(e) => setSettings({ ...settings, api: { ...settings.api, timeout: parseInt(e.target.value) } })}
                min="5000"
                max="120000"
                step="1000"
              />
            </div>
          </div>

          <div style={{ marginTop: '24px', paddingTop: '24px', borderTop: '1px solid var(--color-border)' }}>
            <h3 style={{ fontSize: '0.875rem', fontWeight: 600, marginBottom: '12px' }}>API Key</h3>
            <div style={{ display: 'flex', alignItems: 'center', gap: '12px', flexWrap: 'wrap' }}>
              <div style={{ position: 'relative', flex: 1, minWidth: '300px' }}>
                <input
                  type={showApiKey ? 'text' : 'password'}
                  className="input"
                  value={localStorage.getItem('ucies-auth') ? JSON.parse(localStorage.getItem('ucies-auth')!).state.token : ''}
                  readOnly
                  style={{ fontFamily: 'monospace', fontSize: '0.75rem' }}
                />
                <button
                  onClick={() => setShowApiKey(!showApiKey)}
                  className="btn btn-ghost btn-sm"
                  style={{ position: 'absolute', right: '12px', top: '50%', transform: 'translateY(-50%)' }}
                >
                  {showApiKey ? <EyeOff size={16} /> : <Eye size={16} />}
                </button>
              </div>
              <span className="badge badge-info" style={{ fontSize: '0.625rem' }}>Stored in auth token</span>
            </div>
          </div>
        </div>
      </div>

      {/* Data & Storage Section */}
      <div className="card" style={{ marginBottom: '24px' }}>
        <div style={{ padding: '20px 24px', borderBottom: '1px solid var(--color-border)' }}>
          <h2 style={{ fontSize: '1rem', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Database size={20} />
            Data & Storage
          </h2>
        </div>
        <div style={{ padding: '24px' }}>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '16px' }}>
            <div className="card" style={{ padding: '16px' }}>
              <h3 style={{ fontSize: '0.875rem', fontWeight: 600, marginBottom: '8px' }}>Local Storage</h3>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', fontSize: '0.8125rem' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: 'var(--color-text-secondary)' }}>Settings</span>
                  <span style={{ fontWeight: 500 }}>{localStorage.getItem('ucies-settings') ? 'Configured' : 'Default'}</span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: 'var(--color-text-secondary)' }}>Auth Token</span>
                  <span style={{ fontWeight: 500 }}>{localStorage.getItem('ucies-auth') ? 'Active' : 'None'}</span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: 'var(--color-text-secondary)' }}>Theme Preference</span>
                  <span style={{ fontWeight: 500 }}>{settings.theme}</span>
                </div>
              </div>
            </div>
            <div className="card" style={{ padding: '16px' }}>
              <h3 style={{ fontSize: '0.875rem', fontWeight: 600, marginBottom: '8px' }}>Actions</h3>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                <button onClick={handleReset} className="btn btn-secondary btn-sm">
                  Reset All Settings to Defaults
                </button>
                <button onClick={() => { localStorage.clear(); window.location.reload() }} className="btn btn-ghost btn-sm" style={{ color: 'var(--color-error)' }}>
                  Clear All Local Data
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* About Section */}
      <div className="card">
        <div style={{ padding: '20px 24px', borderBottom: '1px solid var(--color-border)' }}>
          <h2 style={{ fontSize: '1rem', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Shield size={20} />
            About UCIES Ω∞
          </h2>
        </div>
        <div style={{ padding: '24px' }}>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '16px' }}>
            <div className="card" style={{ padding: '16px' }}>
              <h3 style={{ fontSize: '0.875rem', fontWeight: 600, marginBottom: '8px' }}>Version Information</h3>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', fontSize: '0.8125rem' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: 'var(--color-text-secondary)' }}>Framework</span>
                  <span style={{ fontWeight: 500 }}>UCIES Ω∞</span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: 'var(--color-text-secondary)' }}>Version</span>
                  <span style={{ fontWeight: 500 }}>1.0.0-production</span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: 'var(--color-text-secondary)' }}>Constitutional Laws</span>
                  <span style={{ fontWeight: 500 }}>36 (15 mechanism-backed)</span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: 'var(--color-text-secondary)' }}>CACA Gates</span>
                  <span style={{ fontWeight: 500 }}>16</span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: 'var(--color-text-secondary)' }}>Epistemic Statuses</span>
                  <span style={{ fontWeight: 500 }}>14</span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: 'var(--color-text-secondary)' }}>Memory Classes</span>
                  <span style={{ fontWeight: 500 }}>7 (MEM-W/E/K/M/D/P/U)</span>
                </div>
              </div>
            </div>
            <div className="card" style={{ padding: '16px' }}>
              <h3 style={{ fontSize: '0.875rem', fontWeight: 600, marginBottom: '8px' }}>Links</h3>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                <a href="https://github.com/echelonx-ventures/ucies" target="_blank" rel="noopener noreferrer" className="btn btn-ghost btn-sm" style={{ justifyContent: 'flex-start' }}>
                  <Globe size={16} style={{ marginRight: '8px' }} />
                  GitHub Repository
                </a>
                <a href="/docs" target="_blank" rel="noopener noreferrer" className="btn btn-ghost btn-sm" style={{ justifyContent: 'flex-start' }}>
                  <FileText size={16} style={{ marginRight: '8px' }} />
                  Documentation
                </a>
                <a href="/api/docs" target="_blank" rel="noopener noreferrer" className="btn btn-ghost btn-sm" style={{ justifyContent: 'flex-start' }}>
                  <Server size={16} style={{ marginRight: '8px' }} />
                  API Reference
                </a>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Password Change Modal */}
      {showPasswordModal && (
        <div className="modal-overlay" onClick={() => setShowPasswordModal(false)} style={{
          position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.5)', zIndex: 1000,
          display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '24px'
        }}>
          <div className="card" style={{ width: '100%', maxWidth: '450px', maxHeight: '90vh', overflow: 'auto' }} onClick={e => e.stopPropagation()}>
            <div style={{ padding: '24px', borderBottom: '1px solid var(--color-border)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <h2 style={{ fontSize: '1.25rem', fontWeight: 600 }}>Change Password</h2>
              <button onClick={() => setShowPasswordModal(false)} className="btn btn-ghost btn-sm">
                <XCircle size={20} />
              </button>
            </div>
            <form style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
              <div>
                <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                  Current Password
                </label>
                <input
                  type="password"
                  className="input"
                  value={passwordForm.currentPassword}
                  onChange={(e) => setPasswordForm({ ...passwordForm, currentPassword: e.target.value })}
                  placeholder="Enter current password"
                />
              </div>
              <div>
                <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                  New Password
                </label>
                <input
                  type="password"
                  className="input"
                  value={passwordForm.newPassword}
                  onChange={(e) => setPasswordForm({ ...passwordForm, newPassword: e.target.value })}
                  placeholder="Enter new password"
                  minLength={8}
                />
              </div>
              <div>
                <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                  Confirm New Password
                </label>
                <input
                  type="password"
                  className="input"
                  value={passwordForm.confirmPassword}
                  onChange={(e) => setPasswordForm({ ...passwordForm, confirmPassword: e.target.value })}
                  placeholder="Confirm new password"
                />
              </div>
              {passwordForm.newPassword && passwordForm.newPassword !== passwordForm.confirmPassword && (
                <div className="badge badge-error" style={{ fontSize: '0.6875rem' }}>
                  Passwords do not match
                </div>
              )}
              <div style={{ display: 'flex', gap: '12px', justifyContent: 'flex-end', marginTop: '8px' }}>
                <button type="button" onClick={() => setShowPasswordModal(false)} className="btn btn-secondary">
                  Cancel
                </button>
                <button type="button" className="btn btn-primary" disabled={passwordForm.newPassword !== passwordForm.confirmPassword || passwordForm.newPassword.length < 8}>
                  Save Password
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}