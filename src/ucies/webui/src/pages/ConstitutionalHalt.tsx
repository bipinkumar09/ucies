import { useState, useEffect } from 'react'
import { Shield, AlertTriangle, CheckCircle, XCircle, Loader2, RefreshCw, Key, AlertCircle, FileText } from 'lucide-react'
import { api } from '../lib/api'

interface HaltStatus {
  active: boolean
  reason?: string
  halted_at?: string
  halted_by?: string
  authority_level?: string
  affected_domains?: string[]
  trigger_gate?: string
  trigger_law?: string
}

interface HaltEvent {
  event_id: string
  type: 'HALT_TRIGGERED' | 'HALT_LIFTED' | 'HALT_ATTEMPTED'
  reason: string
  actor: string
  authority: string
  gate_id?: string
  law_id?: string
  timestamp: string
  metadata?: any
}

interface LiftRequest {
  reason: string
  authority: string
}

export function ConstitutionalHalt() {
  const [haltStatus, setHaltStatus] = useState<HaltStatus | null>(null)
  const [history, setHistory] = useState<HaltEvent[]>([])
  const [loading, setLoading] = useState(true)
  const [historyLoading, setHistoryLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [showLiftModal, setShowLiftModal] = useState(false)
  const [lifting, setLifting] = useState(false)
  const [liftForm, setLiftForm] = useState<LiftRequest>({
    reason: '',
    authority: '',
  })
  const [currentUser, setCurrentUser] = useState<{ callerIdentity: string; authority: string } | null>(null)

  const fetchHaltStatus = async () => {
    try {
      const res = await api.halt.status()
      setHaltStatus(res.data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch halt status')
    } finally {
      setLoading(false)
    }
  }

  const fetchHistory = async () => {
    try {
      setHistoryLoading(true)
      // In a real implementation, this would call an API endpoint
      // For now, mock data
      const mockHistory: HaltEvent[] = [
        {
          event_id: 'HALT-EVT-001',
          type: 'HALT_TRIGGERED',
          reason: 'Gate G14 (Cross-Domain Access) failed - unauthorized domain access detected',
          actor: 'system-monitor',
          authority: 'A7',
          gate_id: 'G14',
          law_id: 'LAW-030',
          timestamp: new Date(Date.now() - 3600000).toISOString(),
        },
        {
          event_id: 'HALT-EVT-002',
          type: 'HALT_LIFTED',
          reason: 'Remediation verified - access controls restored',
          actor: 'admin-jane',
          authority: 'A7',
          timestamp: new Date(Date.now() - 1800000).toISOString(),
        },
      ]
      setHistory(mockHistory)
    } catch (err) {
      console.error('Failed to fetch halt history:', err)
    } finally {
      setHistoryLoading(false)
    }
  }

  const fetchCurrentUser = async () => {
    try {
      const auth = JSON.parse(localStorage.getItem('ucies-auth') || '{}')?.state
      if (auth) {
        setCurrentUser({ callerIdentity: auth.callerIdentity, authority: auth.authority })
      }
    } catch (err) {
      console.error('Failed to get current user:', err)
    }
  }

  useEffect(() => {
    fetchHaltStatus()
    fetchHistory()
    fetchCurrentUser()
  }, [])

  // Auto-refresh halt status
  useEffect(() => {
    const interval = setInterval(fetchHaltStatus, 10000)
    return () => clearInterval(interval)
  }, [])

  const handleLift = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!haltStatus?.active) return
    try {
      setLifting(true)
      await api.halt.lift(liftForm.reason, liftForm.authority)
      setShowLiftModal(false)
      fetchHaltStatus()
      fetchHistory()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to lift halt')
    } finally {
      setLifting(false)
    }
  }

  const openLiftModal = () => {
    if (currentUser) {
      setLiftForm({
        reason: '',
        authority: currentUser.authority,
      })
    }
    setShowLiftModal(true)
  }

  if (loading) {
    return (
      <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', minHeight: '400px' }}>
        <Loader2 size={48} className="animate-spin" style={{ color: 'var(--color-primary)' }} />
        <p style={{ marginTop: '16px', color: 'var(--color-text-secondary)' }}>Loading constitutional halt status...</p>
      </div>
    )
  }

  if (error && !haltStatus) {
    return (
      <div className="card" style={{ padding: '48px', textAlign: 'center' }}>
        <AlertCircle size={48} style={{ color: 'var(--color-error)', marginBottom: '16px' }} />
        <h2 style={{ fontSize: '1.25rem', fontWeight: 600, marginBottom: '8px' }}>Failed to Load Halt Status</h2>
        <p style={{ color: 'var(--color-text-secondary)', marginBottom: '24px' }}>{error}</p>
        <button onClick={fetchHaltStatus} className="btn btn-primary">
          <RefreshCw size={16} />
          Retry
        </button>
      </div>
    )
  }

  const isHalted = haltStatus?.active === true

  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '24px', flexWrap: 'wrap', gap: '16px' }}>
        <div>
          <h1 style={{ fontSize: '1.75rem', fontWeight: 700 }}>Constitutional Halt</h1>
          <p style={{ color: 'var(--color-text-secondary)', marginTop: '4px' }}>
            {isHalted ? 'System is currently halted due to constitutional violation' : 'System operating normally - no constitutional violations detected'}
          </p>
        </div>
        <div style={{ display: 'flex', gap: '12px' }}>
          <button onClick={fetchHaltStatus} className="btn btn-secondary" disabled={loading}>
            <RefreshCw size={16} className={loading ? 'animate-spin' : ''} />
            Refresh
          </button>
          {isHalted && (
            <button onClick={openLiftModal} className="btn btn-primary" disabled={lifting}>
              <Key size={16} />
              Request Lift
            </button>
          )}
        </div>
      </div>

      {error && (
        <div className="badge badge-error" style={{ width: '100%', justifyContent: 'center', marginBottom: '16px' }}>
          {error}
        </div>
      )}

      {/* Main Halt Status Card */}
      <div className="card" style={{ marginBottom: '24px', borderLeft: `6px solid ${isHalted ? 'var(--color-error)' : 'var(--color-success)'}` }}>
        <div style={{ padding: '24px' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '16px', marginBottom: '24px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
              <div style={{ width: '64px', height: '64px', borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center', background: isHalted ? 'rgba(198, 40, 40, 0.15)' : 'rgba(16, 185, 129, 0.15)', border: `2px solid ${isHalted ? 'var(--color-error)' : 'var(--color-success)'}` }}>
                {isHalted ? <Shield size={32} style={{ color: 'var(--color-error)' }} /> : <CheckCircle size={32} style={{ color: 'var(--color-success)' }} />}
              </div>
              <div>
                <h2 style={{ fontSize: '1.5rem', fontWeight: 700, color: isHalted ? 'var(--color-error)' : 'var(--color-success)' }}>
                  {isHalted ? 'CONSTITUTIONAL HALT ACTIVE' : 'SYSTEM OPERATIONAL'}
                </h2>
                <p style={{ fontSize: '0.875rem', color: 'var(--color-text-secondary)', marginTop: '4px' }}>
                  {isHalted ? 'All non-essential operations suspended per LAW-030' : 'All constitutional gates passing'}
                </p>
              </div>
            </div>
            {isHalted && currentUser && (
              <div style={{ textAlign: 'right' }}>
                <p style={{ fontSize: '0.75rem', color: 'var(--color-text-secondary)' }}>Your Authority</p>
                <p style={{ fontSize: '1rem', fontWeight: 600 }}>{currentUser.authority}</p>
                <p style={{ fontSize: '0.6875rem', color: 'var(--color-text-secondary)' }}>{currentUser.callerIdentity}</p>
              </div>
            )}
          </div>

          {isHalted && haltStatus && (
            <div style={{ background: 'rgba(198, 40, 40, 0.05)', border: '1px solid rgba(198, 40, 40, 0.2)', borderRadius: 'var(--radius-md)', padding: '20px' }}>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '16px' }}>
                <div>
                  <p style={{ fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', color: 'var(--color-text-secondary)', marginBottom: '4px' }}>Trigger Reason</p>
                  <p style={{ fontSize: '0.875rem', fontWeight: 500 }}>{haltStatus.reason || 'Not specified'}</p>
                </div>
                <div>
                  <p style={{ fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', color: 'var(--color-text-secondary)', marginBottom: '4px' }}>Triggered By</p>
                  <p style={{ fontSize: '0.875rem', fontWeight: 500 }}>{haltStatus.halted_by || 'Unknown'}</p>
                </div>
                <div>
                  <p style={{ fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', color: 'var(--color-text-secondary)', marginBottom: '4px' }}>Authority Level</p>
                  <p style={{ fontSize: '0.875rem', fontWeight: 500 }}>
                    <span className="badge badge-error" style={{ fontSize: '0.625rem' }}>{haltStatus.authority_level || 'A7'}</span>
                  </p>
                </div>
                <div>
                  <p style={{ fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', color: 'var(--color-text-secondary)', marginBottom: '4px' }}>Halted At</p>
                  <p style={{ fontSize: '0.875rem', fontWeight: 500 }}>{haltStatus.halted_at ? new Date(haltStatus.halted_at).toLocaleString() : 'Unknown'}</p>
                </div>
                {haltStatus.trigger_gate && (
                  <div>
                    <p style={{ fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', color: 'var(--color-text-secondary)', marginBottom: '4px' }}>Trigger Gate</p>
                    <p style={{ fontSize: '0.875rem', fontWeight: 500 }}>
                      <span className="badge badge-warning">{haltStatus.trigger_gate}</span>
                    </p>
                  </div>
                )}
                {haltStatus.trigger_law && (
                  <div>
                    <p style={{ fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', color: 'var(--color-text-secondary)', marginBottom: '4px' }}>Trigger Law</p>
                    <p style={{ fontSize: '0.875rem', fontWeight: 500 }}>
                      <span className="badge badge-error">{haltStatus.trigger_law}</span>
                    </p>
                  </div>
                )}
                {haltStatus.affected_domains && haltStatus.affected_domains.length > 0 && (
                  <div style={{ gridColumn: '1 / -1' }}>
                    <p style={{ fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', color: 'var(--color-text-secondary)', marginBottom: '4px' }}>Affected Domains</p>
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
                      {haltStatus.affected_domains.map(domain => (
                        <span key={domain} className="badge badge-neutral">{domain}</span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}

          {!isHalted && (
            <div style={{ background: 'rgba(16, 185, 129, 0.05)', border: '1px solid rgba(16, 185, 129, 0.2)', borderRadius: 'var(--radius-md)', padding: '20px', textAlign: 'center' }}>
              <CheckCircle size={32} style={{ color: 'var(--color-success)', marginBottom: '12px' }} />
              <h3 style={{ fontSize: '1rem', fontWeight: 600, marginBottom: '8px' }}>No Constitutional Violations</h3>
              <p style={{ color: 'var(--color-text-secondary)' }}>All 16 CACA gates are passing. The system is operating within constitutional parameters.</p>
            </div>
          )}
        </div>
      </div>

      {/* Lift Requirements Info */}
      <div className="card" style={{ marginBottom: '24px' }}>
        <div style={{ padding: '20px 24px', borderBottom: '1px solid var(--color-border)' }}>
          <h2 style={{ fontSize: '1rem', fontWeight: 600 }}>Halt Lift Requirements (LAW-036)</h2>
        </div>
        <div style={{ padding: '24px', display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '16px' }}>
          <div className="card" style={{ padding: '16px', borderLeft: '4px solid var(--color-primary)' }}>
            <div style={{ display: 'flex', alignItems: 'flex-start', gap: '12px' }}>
              <Shield size={20} style={{ color: 'var(--color-primary)', marginTop: '2px' }} />
              <div>
                <h3 style={{ fontSize: '0.875rem', fontWeight: 600, marginBottom: '4px' }}>A7 Authority Required</h3>
                <p style={{ fontSize: '0.75rem', color: 'var(--color-text-secondary)' }}>Only Constitutional-level authority (A7) can lift a halt</p>
              </div>
            </div>
          </div>
          <div className="card" style={{ padding: '16px', borderLeft: '4px solid var(--color-warning)' }}>
            <div style={{ display: 'flex', alignItems: 'flex-start', gap: '12px' }}>
              <AlertTriangle size={20} style={{ color: 'var(--color-warning)', marginTop: '2px' }} />
              <div>
                <h3 style={{ fontSize: '0.875rem', fontWeight: 600, marginBottom: '4px' }}>Remediation Evidence</h3>
                <p style={{ fontSize: '0.75rem', color: 'var(--color-text-secondary)' }}>Must provide evidence that root cause has been addressed</p>
              </div>
            </div>
          </div>
          <div className="card" style={{ padding: '16px', borderLeft: '4px solid var(--color-info)' }}>
            <div style={{ display: 'flex', alignItems: 'flex-start', gap: '12px' }}>
              <FileText size={20} style={{ color: 'var(--color-info)', marginTop: '2px' }} />
              <div>
                <h3 style={{ fontSize: '0.875rem', fontWeight: 600, marginBottom: '4px' }}>Documented Reason</h3>
                <p style={{ fontSize: '0.75rem', color: 'var(--color-text-secondary)' }}>Detailed justification for lift must be recorded</p>
              </div>
            </div>
          </div>
          <div className="card" style={{ padding: '16px', borderLeft: '4px solid var(--color-success)' }}>
            <div style={{ display: 'flex', alignItems: 'flex-start', gap: '12px' }}>
              <CheckCircle size={20} style={{ color: 'var(--color-success)', marginTop: '2px' }} />
              <div>
                <h3 style={{ fontSize: '0.875rem', fontWeight: 600, marginBottom: '4px' }}>Gate Re-evaluation</h3>
                <p style={{ fontSize: '0.75rem', color: 'var(--color-text-secondary)' }}>All critical gates must pass after remediation</p>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Halt History */}
      <div className="card">
        <div style={{ padding: '16px 24px', borderBottom: '1px solid var(--color-border)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <h2 style={{ fontSize: '1rem', fontWeight: 600 }}>Halt Event History</h2>
          <button onClick={fetchHistory} className="btn btn-ghost btn-sm" disabled={historyLoading}>
            <RefreshCw size={14} className={historyLoading ? 'animate-spin' : ''} />
            Refresh
          </button>
        </div>
        <div className="table-container" style={{ padding: '0' }}>
          <table className="table">
            <thead>
              <tr>
                <th>Event ID</th>
                <th>Type</th>
                <th>Reason</th>
                <th>Actor</th>
                <th>Authority</th>
                <th>Gate</th>
                <th>Law</th>
                <th>Timestamp</th>
              </tr>
            </thead>
            <tbody>
              {historyLoading ? (
                <tr>
                  <td colSpan={8} style={{ textAlign: 'center', padding: '48px' }}>
                    <Loader2 size={24} className="animate-spin" style={{ color: 'var(--color-primary)' }} />
                  </td>
                </tr>
              ) : history.length === 0 ? (
                <tr>
                  <td colSpan={8} style={{ textAlign: 'center', padding: '48px', color: 'var(--color-text-secondary)' }}>
                    No halt events recorded
                  </td>
                </tr>
              ) : (
                history.map((event) => {
                  const typeConfig = {
                    HALT_TRIGGERED: { icon: Shield, color: 'var(--color-error)', label: 'Halt Triggered', class: 'badge-error' },
                    HALT_LIFTED: { icon: Key, color: 'var(--color-success)', label: 'Halt Lifted', class: 'badge-success' },
                    HALT_ATTEMPTED: { icon: AlertCircle, color: 'var(--color-warning)', label: 'Lift Attempted', class: 'badge-warning' },
                  }
                  const t = typeConfig[event.type]
                  const Icon = t.icon
                  return (
                    <tr key={event.event_id}>
                      <td><code style={{ fontSize: '0.8125rem' }}>{event.event_id}</code></td>
                      <td>
                        <span className={`badge ${t.class}`}>
                          <Icon size={12} style={{ marginRight: '4px' }} />
                          {t.label}
                        </span>
                      </td>
                      <td style={{ maxWidth: '300px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{event.reason}</td>
                      <td>{event.actor}</td>
                      <td>
                        <span className="badge badge-info" style={{ fontSize: '0.625rem' }}>{event.authority}</span>
                      </td>
                      <td>{event.gate_id ? <code style={{ fontSize: '0.8125rem' }}>{event.gate_id}</code> : '-'}</td>
                      <td>{event.law_id ? <code style={{ fontSize: '0.8125rem' }}>{event.law_id}</code> : '-'}</td>
                      <td>{new Date(event.timestamp).toLocaleString()}</td>
                    </tr>
                  )
                })
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Lift Modal */}
      {showLiftModal && (
        <div className="modal-overlay" onClick={() => setShowLiftModal(false)} style={{
          position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.5)', zIndex: 1000,
          display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '24px'
        }}>
          <div className="card" style={{ width: '100%', maxWidth: '500px', maxHeight: '90vh', overflow: 'auto' }} onClick={e => e.stopPropagation()}>
            <div style={{ padding: '24px', borderBottom: '1px solid var(--color-border)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <h2 style={{ fontSize: '1.25rem', fontWeight: 600, color: 'var(--color-error)' }}>
                <Shield size={20} style={{ marginRight: '8px', verticalAlign: 'middle' }} />
                Request Constitutional Halt Lift
              </h2>
              <button onClick={() => setShowLiftModal(false)} className="btn btn-ghost btn-sm">
                <XCircle size={20} />
              </button>
            </div>
            <form onSubmit={handleLift} style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
              <div className="card" style={{ padding: '16px', border: '1px solid rgba(198, 40, 40, 0.3)', background: 'rgba(198, 40, 40, 0.05)' }}>
                <p style={{ fontSize: '0.8125rem', color: 'var(--color-text-secondary)', lineHeight: '1.6' }}>
                  <strong>Warning:</strong> Lifting a constitutional halt requires A7 (Constitutional) authority.
                  You must provide evidence that the root cause has been fully remediated and all critical gates are passing.
                  This action will be permanently recorded in the constitutional audit log.
                </p>
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                  Your Authority Level <span style={{ color: 'var(--color-error)' }}>*</span>
                </label>
                <input
                  type="text"
                  className="input"
                  value={liftForm.authority}
                  onChange={(e) => setLiftForm({ ...liftForm, authority: e.target.value })}
                  required
                  disabled
                />
                <p style={{ fontSize: '0.6875rem', color: 'var(--color-text-secondary)', marginTop: '4px' }}>
                  Must be A7 (Constitutional) to lift halt
                </p>
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                  Lift Reason <span style={{ color: 'var(--color-error)' }}>*</span>
                </label>
                <textarea
                  className="input"
                  rows={4}
                  placeholder="Provide detailed justification for lifting the halt, including remediation steps taken and evidence that all critical gates now pass."
                  value={liftForm.reason}
                  onChange={(e) => setLiftForm({ ...liftForm, reason: e.target.value })}
                  required
                />
              </div>

              <div style={{ display: 'flex', gap: '12px', justifyContent: 'flex-end', marginTop: '8px' }}>
                <button type="button" onClick={() => setShowLiftModal(false)} className="btn btn-secondary">
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary" disabled={lifting || liftForm.authority !== 'A7'}>
                  {lifting ? <Loader2 size={16} className="animate-spin" /> : 'Request Lift'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}