import { useState, useEffect } from 'react'
import { Search, Loader2, AlertTriangle, CheckCircle, XCircle, Zap, Shield, FileText, AlertCircle, RefreshCw } from 'lucide-react'
import { api } from '../lib/api'

interface Gate {
  gate_id: string
  name: string
  description: string
  laws: string[]
  critical: boolean
  last_evaluation?: string
  last_status?: 'PASS' | 'FAIL' | 'CONDITIONAL' | 'PENDING' | 'SKIPPED'
  last_result?: any
  evaluation_count: number
  pass_rate: number
}

interface GateEvaluation {
  gate_id: string
  status: 'PASS' | 'FAIL' | 'CONDITIONAL' | 'PENDING' | 'SKIPPED'
  evidence_referenced: string[]
  details: string
  evaluated_at: string
  evaluated_by: string
}

function getStatusIcon(status: string) {
  switch (status) {
    case 'PASS': return CheckCircle
    case 'FAIL': return XCircle
    case 'CONDITIONAL': return AlertTriangle
    case 'PENDING': return Loader2
    case 'SKIPPED': return AlertTriangle
    default: return AlertCircle
  }
}

function getStatusColor(status: string) {
  switch (status) {
    case 'PASS': return 'var(--color-success)'
    case 'FAIL': return 'var(--color-error)'
    case 'CONDITIONAL': return 'var(--color-warning)'
    case 'PENDING': return 'var(--color-info)'
    case 'SKIPPED': return 'var(--color-text-secondary)'
    default: return 'var(--color-text-secondary)'
  }
}

function getStatusLabel(status: string) {
  switch (status) {
    case 'PASS': return 'Pass'
    case 'FAIL': return 'Fail'
    case 'CONDITIONAL': return 'Conditional'
    case 'PENDING': return 'Pending'
    case 'SKIPPED': return 'Skipped'
    default: return 'Not Run'
  }
}

function getStatusClass(status: string) {
  switch (status) {
    case 'PASS': return 'badge-success'
    case 'FAIL': return 'badge-error'
    case 'CONDITIONAL': return 'badge-warning'
    case 'PENDING': return 'badge-info'
    case 'SKIPPED': return 'badge-neutral'
    default: return 'badge-neutral'
  }
}

function getStatusAnimate(status: string) {
  return status === 'PENDING'
}

export function Gates() {
  const [gates, setGates] = useState<Gate[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState<string>('all')
  const [showDetail, setShowDetail] = useState<Gate | null>(null)
  const [evaluationHistory, setEvaluationHistory] = useState<GateEvaluation[]>([])
  const [historyLoading, setHistoryLoading] = useState(false)
  const [evaluating, setEvaluating] = useState<string | null>(null)

  const fetchGates = async () => {
    try {
      setLoading(true)
      const res = await api.gates.list()
      setGates(res.data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch gates')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchGates()
  }, [])

  const handleEvaluate = async (gateId: string) => {
    setEvaluating(gateId)
    try {
      await api.gates.evaluate(gateId, {})
      fetchGates()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to evaluate gate')
    } finally {
      setEvaluating(null)
    }
  }

  const handleViewDetail = async (gate: Gate) => {
    setShowDetail(gate)
    try {
      setHistoryLoading(true)
      const mockHistory: GateEvaluation[] = [
        {
          gate_id: gate.gate_id,
          status: gate.last_status || 'PENDING',
          evidence_referenced: ['EVD-001', 'EVD-002'],
          details: 'Gate evaluation completed successfully',
          evaluated_at: gate.last_evaluation || new Date().toISOString(),
          evaluated_by: 'system',
        },
      ]
      setEvaluationHistory(mockHistory)
    } catch (err) {
      setEvaluationHistory([])
    } finally {
      setHistoryLoading(false)
    }
  }

  const filteredGates = gates.filter(g => {
    const matchesSearch = g.gate_id.toLowerCase().includes(search.toLowerCase()) ||
      g.name.toLowerCase().includes(search.toLowerCase()) ||
      g.description.toLowerCase().includes(search.toLowerCase())
    const matchesStatus = statusFilter === 'all' || g.last_status === statusFilter
    return matchesSearch && matchesStatus
  })

  const criticalGates = filteredGates.filter(g => g.critical)
  const standardGates = filteredGates.filter(g => !g.critical)

  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '24px', flexWrap: 'wrap', gap: '16px' }}>
        <div>
          <h1 style={{ fontSize: '1.75rem', fontWeight: 700 }}>CACA Gates</h1>
          <p style={{ color: 'var(--color-text-secondary)', marginTop: '4px' }}>16 Constitutional gates enforcing 36 laws</p>
        </div>
        <div style={{ display: 'flex', gap: '12px' }}>
          <div style={{ position: 'relative', width: '300px' }}>
            <Search size={18} style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', color: 'var(--color-text-secondary)' }} />
            <input
              type="text"
              className="input"
              placeholder="Search gates..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              style={{ paddingLeft: '40px' }}
            />
          </div>
          <select className="input" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} style={{ width: '180px' }}>
            <option value="all">All Statuses</option>
            <option value="PASS">Pass</option>
            <option value="FAIL">Fail</option>
            <option value="CONDITIONAL">Conditional</option>
            <option value="PENDING">Pending</option>
            <option value="SKIPPED">Skipped</option>
          </select>
          <button onClick={fetchGates} className="btn btn-secondary" disabled={loading}>
            <RefreshCw size={16} className={loading ? 'animate-spin' : ''} />
            Refresh
          </button>
        </div>
      </div>

      {error && (
        <div className="badge badge-error" style={{ width: '100%', justifyContent: 'center', marginBottom: '16px' }}>
          {error}
        </div>
      )}

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '16px', marginBottom: '24px' }}>
        <div className="card" style={{ padding: '20px', textAlign: 'center', borderLeft: '4px solid var(--color-error)' }}>
          <p style={{ fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', color: 'var(--color-text-secondary)', marginBottom: '8px' }}>Critical Gates</p>
          <p style={{ fontSize: '2.5rem', fontWeight: 700, color: 'var(--color-error)' }}>{criticalGates.length}</p>
          <p style={{ fontSize: '0.75rem', color: 'var(--color-text-secondary)', marginTop: '4px' }}>
            {criticalGates.filter(g => g.last_status === 'PASS').length} passed
          </p>
        </div>
        <div className="card" style={{ padding: '20px', textAlign: 'center', borderLeft: '4px solid var(--color-primary)' }}>
          <p style={{ fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', color: 'var(--color-text-secondary)', marginBottom: '8px' }}>Standard Gates</p>
          <p style={{ fontSize: '2.5rem', fontWeight: 700, color: 'var(--color-primary)' }}>{standardGates.length}</p>
          <p style={{ fontSize: '0.75rem', color: 'var(--color-text-secondary)', marginTop: '4px' }}>
            {standardGates.filter(g => g.last_status === 'PASS').length} passed
          </p>
        </div>
        <div className="card" style={{ padding: '20px', textAlign: 'center', borderLeft: '4px solid var(--color-success)' }}>
          <p style={{ fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', color: 'var(--color-text-secondary)', marginBottom: '8px' }}>Total Evaluations</p>
          <p style={{ fontSize: '2.5rem', fontWeight: 700, color: 'var(--color-success)' }}>
            {gates.reduce((sum, g) => sum + g.evaluation_count, 0)}
          </p>
        </div>
        <div className="card" style={{ padding: '20px', textAlign: 'center', borderLeft: '4px solid var(--color-warning)' }}>
          <p style={{ fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', color: 'var(--color-text-secondary)', marginBottom: '8px' }}>Avg Pass Rate</p>
          <p style={{ fontSize: '2.5rem', fontWeight: 700, color: 'var(--color-warning)' }}>
            {gates.length > 0 ? Math.round(gates.reduce((sum, g) => sum + g.pass_rate, 0) / gates.length) : 0}%
          </p>
        </div>
      </div>

      {criticalGates.length > 0 && (
        <div className="card" style={{ marginBottom: '24px' }}>
          <div style={{ padding: '16px 24px', borderBottom: '1px solid var(--color-border)', display: 'flex', alignItems: 'center', gap: '12px' }}>
            <Shield size={20} style={{ color: 'var(--color-error)' }} />
            <h2 style={{ fontSize: '1rem', fontWeight: 600 }}>Critical Gates (Constitutional Halt Triggers)</h2>
            <span className="badge badge-error" style={{ fontSize: '0.625rem' }}>{criticalGates.length} gates</span>
          </div>
          <div style={{ padding: '16px', display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(350px, 1fr))', gap: '12px' }}>
            {criticalGates.map(gate => <GateCard gate={gate} onEvaluate={handleEvaluate} onView={handleViewDetail} evaluating={evaluating} />)}
          </div>
        </div>
      )}

      <div className="card">
        <div style={{ padding: '16px 24px', borderBottom: '1px solid var(--color-border)', display: 'flex', alignItems: 'center', gap: '12px' }}>
          <Zap size={20} style={{ color: 'var(--color-primary)' }} />
          <h2 style={{ fontSize: '1rem', fontWeight: 600 }}>Standard Gates</h2>
          <span className="badge badge-primary" style={{ fontSize: '0.625rem' }}>{standardGates.length} gates</span>
        </div>
        <div className="table-container" style={{ padding: '0' }}>
          <table className="table">
            <thead>
              <tr>
                <th>Gate ID</th>
                <th>Name</th>
                <th>Laws</th>
                <th>Status</th>
                <th>Pass Rate</th>
                <th>Evaluations</th>
                <th>Last Run</th>
                <th style={{ textAlign: 'right' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={8} style={{ textAlign: 'center', padding: '48px' }}>
                    <Loader2 size={24} className="animate-spin" style={{ color: 'var(--color-primary)' }} />
                  </td>
                </tr>
              ) : standardGates.length === 0 ? (
                <tr>
                  <td colSpan={8} style={{ textAlign: 'center', padding: '48px', color: 'var(--color-text-secondary)' }}>
                    No standard gates found
                  </td>
                </tr>
              ) : (
                standardGates.map(gate => <GateTableRow key={gate.gate_id} gate={gate} onEvaluate={handleEvaluate} onView={handleViewDetail} evaluating={evaluating} />)
              )}
            </tbody>
          </table>
        </div>
      </div>

      {showDetail && (
        <div className="modal-overlay" onClick={() => setShowDetail(null)} style={{
          position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.5)', zIndex: 1000,
          display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '24px'
        }}>
          <div className="card" style={{ width: '100%', maxWidth: '900px', maxHeight: '90vh', overflow: 'auto' }} onClick={e => e.stopPropagation()}>
            <div style={{ padding: '24px', borderBottom: '1px solid var(--color-border)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div>
                <h2 style={{ fontSize: '1.25rem', fontWeight: 600 }}>{showDetail.gate_id}: {showDetail.name}</h2>
                <p style={{ color: 'var(--color-text-secondary)', fontSize: '0.875rem', marginTop: '4px' }}>
                  {showDetail.critical ? 'Critical Gate - Triggers Constitutional Halt on Failure' : 'Standard Gate'}
                </p>
              </div>
              <button onClick={() => setShowDetail(null)} className="btn btn-ghost btn-sm">
                <AlertCircle size={20} />
              </button>
            </div>
            <div style={{ padding: '24px' }}>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '16px', marginBottom: '24px' }}>
                <div className="card" style={{ padding: '16px' }}>
                  <p style={{ fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', color: 'var(--color-text-secondary)', marginBottom: '4px' }}>Current Status</p>
                  <p style={{ fontSize: '1.25rem', fontWeight: 600, textTransform: 'capitalize' }}>{showDetail.last_status?.toLowerCase() || 'not run'}</p>
                </div>
                <div className="card" style={{ padding: '16px' }}>
                  <p style={{ fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', color: 'var(--color-text-secondary)', marginBottom: '4px' }}>Pass Rate</p>
                  <p style={{ fontSize: '1.25rem', fontWeight: 600 }}>{showDetail.pass_rate}%</p>
                </div>
                <div className="card" style={{ padding: '16px' }}>
                  <p style={{ fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', color: 'var(--color-text-secondary)', marginBottom: '4px' }}>Total Evaluations</p>
                  <p style={{ fontSize: '1.25rem', fontWeight: 600 }}>{showDetail.evaluation_count}</p>
                </div>
                <div className="card" style={{ padding: '16px' }}>
                  <p style={{ fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', color: 'var(--color-text-secondary)', marginBottom: '4px' }}>Last Run</p>
                  <p style={{ fontSize: '1.25rem', fontWeight: 600 }}>{showDetail.last_evaluation ? new Date(showDetail.last_evaluation).toLocaleString() : 'Never'}</p>
                </div>
              </div>

              <div className="card" style={{ padding: '16px', marginBottom: '16px' }}>
                <h3 style={{ fontSize: '0.875rem', fontWeight: 600, marginBottom: '12px' }}>Constitutional Laws Enforced</h3>
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
                  {showDetail.laws.map(law => (
                    <span key={law} className="badge badge-info" style={{ fontSize: '0.6875rem' }}>{law}</span>
                  ))}
                </div>
              </div>

              <div className="card" style={{ padding: '16px', marginBottom: '16px' }}>
                <h3 style={{ fontSize: '0.875rem', fontWeight: 600, marginBottom: '12px' }}>Description</h3>
                <p style={{ fontSize: '0.8125rem', color: 'var(--color-text-secondary)', lineHeight: '1.6' }}>{showDetail.description}</p>
              </div>

              <div className="card" style={{ padding: '0' }}>
                <div style={{ padding: '16px', borderBottom: '1px solid var(--color-border)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <h3 style={{ fontSize: '0.875rem', fontWeight: 600 }}>Evaluation History</h3>
                  {historyLoading && <Loader2 size={18} className="animate-spin" style={{ color: 'var(--color-primary)' }} />}
                </div>
                <div className="table-container" style={{ padding: '0' }}>
                  <table className="table">
                    <thead>
                      <tr>
                        <th>Status</th>
                        <th>Evaluated At</th>
                        <th>Evaluated By</th>
                        <th>Evidence Referenced</th>
                        <th>Details</th>
                      </tr>
                    </thead>
                    <tbody>
                      {historyLoading ? (
                        <tr>
                          <td colSpan={5} style={{ textAlign: 'center', padding: '48px' }}>
                            <Loader2 size={24} className="animate-spin" style={{ color: 'var(--color-primary)' }} />
                          </td>
                        </tr>
                      ) : evaluationHistory.length === 0 ? (
                        <tr>
                          <td colSpan={5} style={{ textAlign: 'center', padding: '48px', color: 'var(--color-text-secondary)' }}>
                            No evaluation history available
                          </td>
                        </tr>
                      ) : (
                        evaluationHistory.map((eval_, i) => {
                          const status = eval_.status
                          const Icon = getStatusIcon(status)
                          return (
                            <tr key={i}>
                              <td>
                                <span className={`badge ${getStatusClass(status)} ${getStatusAnimate(status) ? 'animate-pulse' : ''}`}>
                                  <Icon size={12} style={{ marginRight: '4px' }} />
                                  {getStatusLabel(status)}
                                </span>
                              </td>
                              <td>{new Date(eval_.evaluated_at).toLocaleString()}</td>
                              <td>{eval_.evaluated_by}</td>
                              <td>
                                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px' }}>
                                  {eval_.evidence_referenced.map(e => (
                                    <span key={e} className="badge badge-neutral" style={{ fontSize: '0.625rem' }}>{e}</span>
                                  ))}
                                </div>
                              </td>
                              <td style={{ color: 'var(--color-text-secondary)', fontSize: '0.8125rem' }}>{eval_.details}</td>
                            </tr>
                          )
                        })
                      )}
                    </tbody>
                  </table>
                </div>
              </div>

              <div style={{ display: 'flex', gap: '12px', justifyContent: 'flex-end', marginTop: '24px' }}>
                <button
                  onClick={() => handleEvaluate(showDetail.gate_id)}
                  className="btn btn-primary"
                  disabled={evaluating === showDetail.gate_id}
                >
                  {evaluating === showDetail.gate_id ? <Loader2 size={16} className="animate-spin" /> : 'Run Evaluation'}
                </button>
                <button
                  onClick={() => window.open(`/reports/gate/${showDetail.gate_id}`, '_blank')}
                  className="btn btn-secondary"
                >
                  <FileText size={16} style={{ marginRight: '8px' }} />
                  View Report
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

function GateCard({ gate, onEvaluate, onView, evaluating }: { gate: Gate; onEvaluate: (id: string) => void; onView: (gate: Gate) => void; evaluating: string | null }) {
  const status = gate.last_status || 'undefined'
  const Icon = getStatusIcon(status)
  return (
    <div className="card" style={{ padding: '16px' }}>
      <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: '12px' }}>
        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap', marginBottom: '4px' }}>
            <h3 style={{ fontSize: '0.875rem', fontWeight: 600, color: 'var(--color-text-primary)' }}>
              {gate.gate_id}: {gate.name}
            </h3>
            <span className="badge badge-error" style={{ fontSize: '0.625rem' }}>Critical</span>
          </div>
          <p style={{ fontSize: '0.75rem', color: 'var(--color-text-secondary)', marginBottom: '8px' }}>{gate.description}</p>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px', marginBottom: '8px' }}>
            {gate.laws.slice(0, 3).map(law => (
              <span key={law} className="badge badge-neutral" style={{ fontSize: '0.625rem' }}>{law}</span>
            ))}
            {gate.laws.length > 3 && <span className="badge badge-neutral" style={{ fontSize: '0.625rem' }}>+{gate.laws.length - 3} more</span>}
          </div>
        </div>
        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end', gap: '8px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Icon size={16} color={getStatusColor(status)} />
            <span style={{ fontSize: '0.75rem', fontWeight: 600, color: getStatusColor(status), textTransform: 'capitalize' }}>
              {getStatusLabel(status)}
            </span>
          </div>
          <div style={{ display: 'flex', gap: '4px' }}>
            <button
              onClick={() => onEvaluate(gate.gate_id)}
              className="btn btn-primary btn-sm"
              disabled={evaluating === gate.gate_id}
              style={{ padding: '6px 12px', fontSize: '0.6875rem' }}
            >
              {evaluating === gate.gate_id ? <Loader2 size={12} className="animate-spin" /> : 'Evaluate'}
            </button>
            <button
              onClick={() => onView(gate)}
              className="btn btn-ghost btn-sm"
              style={{ padding: '6px 8px' }}
            >
              <FileText size={14} />
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}

function GateTableRow({ gate, onEvaluate, onView, evaluating }: { gate: Gate; onEvaluate: (id: string) => void; onView: (gate: Gate) => void; evaluating: string | null }) {
  const status = gate.last_status || 'undefined'
  const Icon = getStatusIcon(status)
  return (
    <tr>
      <td><code style={{ fontSize: '0.8125rem' }}>{gate.gate_id}</code></td>
      <td>{gate.name}</td>
      <td>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px' }}>
          {gate.laws.slice(0, 3).map(law => (
            <span key={law} className="badge badge-neutral" style={{ fontSize: '0.625rem' }}>{law}</span>
          ))}
          {gate.laws.length > 3 && <span className="badge badge-neutral" style={{ fontSize: '0.625rem' }}>+{gate.laws.length - 3}</span>}
        </div>
      </td>
      <td>
        <span className={`badge ${getStatusClass(status)} ${getStatusAnimate(status) ? 'animate-pulse' : ''}`}>
          <Icon size={12} style={{ marginRight: '4px' }} />
          {getStatusLabel(status)}
        </span>
      </td>
      <td>{gate.pass_rate}%</td>
      <td>{gate.evaluation_count}</td>
      <td>{gate.last_evaluation ? new Date(gate.last_evaluation).toLocaleString() : '-'}</td>
      <td style={{ textAlign: 'right' }}>
        <div style={{ display: 'flex', gap: '8px', justifyContent: 'flex-end' }}>
          <button
            onClick={() => onEvaluate(gate.gate_id)}
            className="btn btn-primary btn-sm"
            disabled={evaluating === gate.gate_id}
          >
            {evaluating === gate.gate_id ? <Loader2 size={14} className="animate-spin" /> : <Zap size={14} />}
          </button>
          <button
            onClick={() => onView(gate)}
            className="btn btn-ghost btn-sm"
          >
            <FileText size={14} />
          </button>
        </div>
      </td>
    </tr>
  )
}