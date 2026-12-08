import { useState, useEffect } from 'react'
import { Plus, Search, Eye, Loader2, AlertTriangle, CheckCircle, XCircle, Play, FileText, Clock } from 'lucide-react'
import { api } from '../lib/api'

interface Assessment {
  assessment_id: string
  domain_id: string
  template_id: string
  caller_identity: string
  authority_level: string
  status: 'PENDING' | 'RUNNING' | 'COMPLETED' | 'FAILED' | 'CANCELLED'
  overall_result?: 'PASS' | 'FAIL' | 'CONDITIONAL'
  gates_evaluated: number
  gates_passed: number
  gates_failed: number
  gates_conditional: number
  started_at?: string
  completed_at?: string
  created_at: string
}

interface GateResult {
  gate_id: string
  name: string
  status: 'PASS' | 'FAIL' | 'CONDITIONAL' | 'PENDING' | 'SKIPPED'
  evidence_count: number
  details?: string
}

export function Assessments() {
  const [assessments, setAssessments] = useState<Assessment[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState<string>('all')
  const [showModal, setShowModal] = useState(false)
  const [showDetail, setShowDetail] = useState<Assessment | null>(null)
  const [gateResults, setGateResults] = useState<GateResult[]>([])
  const [gateLoading, setGateLoading] = useState(false)
  const [formData, setFormData] = useState({
    domain_id: '',
    template_id: 'standard',
    caller_identity: '',
    authority_level: 'A1',
  })
  const [domains, setDomains] = useState<{domain_id: string, name: string}[]>([])

  const fetchAssessments = async () => {
    try {
      setLoading(true)
      const res = await api.assessments.list({ limit: 100 })
      setAssessments(res.data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch assessments')
    } finally {
      setLoading(false)
    }
  }

  const fetchDomains = async () => {
    try {
      const res = await api.domains.list()
      setDomains(res.data.filter((d: any) => d.status === 'ACTIVE'))
    } catch (err) {
      console.error('Failed to fetch domains:', err)
    }
  }

  useEffect(() => {
    fetchAssessments()
    fetchDomains()
  }, [])

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      await api.assessments.trigger(formData)
      setShowModal(false)
      fetchAssessments()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to trigger assessment')
    }
  }

  const handleViewDetail = async (assessment: Assessment) => {
    setShowDetail(assessment)
    try {
      setGateLoading(true)
      const res = await api.assessments.gates(assessment.assessment_id)
      setGateResults(res.data)
    } catch (err) {
      setGateResults([])
    } finally {
      setGateLoading(false)
    }
  }

  const openCreateModal = () => {
    setFormData({
      domain_id: '',
      template_id: 'standard',
      caller_identity: '',
      authority_level: 'A1',
    })
    setShowModal(true)
  }

  const statusConfig = {
    PENDING: { icon: Clock, color: 'var(--color-info)', label: 'Pending', class: 'badge-info', animate: false },
    RUNNING: { icon: Loader2, color: 'var(--color-primary)', label: 'Running', class: 'badge-primary', animate: true },
    COMPLETED: { icon: CheckCircle, color: 'var(--color-success)', label: 'Completed', class: 'badge-success', animate: false },
    FAILED: { icon: XCircle, color: 'var(--color-error)', label: 'Failed', class: 'badge-error', animate: false },
    CANCELLED: { icon: AlertTriangle, color: 'var(--color-text-secondary)', label: 'Cancelled', class: 'badge-neutral', animate: false },
  }

  const resultConfig = {
    PASS: { icon: CheckCircle, color: 'var(--color-success)', label: 'Pass', class: 'badge-success' },
    FAIL: { icon: XCircle, color: 'var(--color-error)', label: 'Fail', class: 'badge-error' },
    CONDITIONAL: { icon: AlertTriangle, color: 'var(--color-warning)', label: 'Conditional', class: 'badge-warning' },
  }

  const filteredAssessments = assessments.filter(a => {
    const matchesSearch = a.assessment_id.toLowerCase().includes(search.toLowerCase()) ||
      a.domain_id.toLowerCase().includes(search.toLowerCase()) ||
      a.caller_identity.toLowerCase().includes(search.toLowerCase())
    const matchesStatus = statusFilter === 'all' || a.status === statusFilter
    return matchesSearch && matchesStatus
  })

  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '24px', flexWrap: 'wrap', gap: '16px' }}>
        <div>
          <h1 style={{ fontSize: '1.75rem', fontWeight: 700 }}>Assessments</h1>
          <p style={{ color: 'var(--color-text-secondary)', marginTop: '4px' }}>Trigger and monitor constitutional assessments</p>
        </div>
        <div style={{ display: 'flex', gap: '12px' }}>
          <div style={{ position: 'relative', width: '300px' }}>
            <Search size={18} style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', color: 'var(--color-text-secondary)' }} />
            <input
              type="text"
              className="input"
              placeholder="Search assessments..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              style={{ paddingLeft: '40px' }}
            />
          </div>
          <select className="input" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} style={{ width: '180px' }}>
            <option value="all">All Statuses</option>
            <option value="PENDING">Pending</option>
            <option value="RUNNING">Running</option>
            <option value="COMPLETED">Completed</option>
            <option value="FAILED">Failed</option>
            <option value="CANCELLED">Cancelled</option>
          </select>
          <button onClick={openCreateModal} className="btn btn-primary">
            <Plus size={18} />
            New Assessment
          </button>
        </div>
      </div>

      {error && (
        <div className="badge badge-error" style={{ width: '100%', justifyContent: 'center', marginBottom: '16px' }}>
          {error}
        </div>
      )}

      <div className="card">
        <div className="table-container">
          <table className="table">
            <thead>
              <tr>
                <th>Assessment ID</th>
                <th>Domain</th>
                <th>Caller</th>
                <th>Authority</th>
                <th>Status</th>
                <th>Result</th>
                <th>Gates</th>
                <th>Started</th>
                <th>Completed</th>
                <th style={{ textAlign: 'right' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={10} style={{ textAlign: 'center', padding: '48px' }}>
                    <Loader2 size={24} className="animate-spin" style={{ color: 'var(--color-primary)' }} />
                  </td>
                </tr>
              ) : filteredAssessments.length === 0 ? (
                <tr>
                  <td colSpan={10} style={{ textAlign: 'center', padding: '48px', color: 'var(--color-text-secondary)' }}>
                    No assessments found
                  </td>
                </tr>
              ) : (
                filteredAssessments.map((assessment) => {
                  const status = statusConfig[assessment.status]
                  const result = assessment.overall_result ? resultConfig[assessment.overall_result] : null
                  const Icon = status.icon
                  return (
                    <tr key={assessment.assessment_id}>
                      <td>
                        <code style={{ fontSize: '0.8125rem' }}>{assessment.assessment_id}</code>
                      </td>
                      <td>{assessment.domain_id}</td>
                      <td>{assessment.caller_identity}</td>
                      <td>
                        <span className="badge badge-info" style={{ fontSize: '0.625rem' }}>{assessment.authority_level}</span>
                      </td>
                      <td>
                        <span className={`badge ${status.class} ${status.animate ? 'animate-pulse' : ''}`}>
                          <Icon size={12} style={{ marginRight: '4px' }} />
                          {status.label}
                        </span>
                      </td>
                      <td>
                        {result ? (
                          <span className={`badge ${result.class}`}>
                            <result.icon size={12} style={{ marginRight: '4px' }} />
                            {result.label}
                          </span>
                        ) : (
                          <span style={{ color: 'var(--color-text-secondary)' }}>-</span>
                        )}
                      </td>
                      <td>
                        <span style={{ fontSize: '0.8125rem', fontFamily: 'monospace' }}>
                          {assessment.gates_passed}/{assessment.gates_evaluated}
                        </span>
                      </td>
                      <td>{assessment.started_at ? new Date(assessment.started_at).toLocaleString() : '-'}</td>
                      <td>{assessment.completed_at ? new Date(assessment.completed_at).toLocaleString() : '-'}</td>
                      <td style={{ textAlign: 'right' }}>
                        <div style={{ display: 'flex', gap: '8px', justifyContent: 'flex-end' }}>
                          <button
                            onClick={() => handleViewDetail(assessment)}
                            className="btn btn-ghost btn-sm"
                            aria-label="View details"
                          >
                            <Eye size={16} />
                          </button>
                          {assessment.status === 'PENDING' && (
                            <button
                              onClick={() => api.assessments.trigger({ ...assessment, status: 'RUNNING' })}
                              className="btn btn-ghost btn-sm"
                              aria-label="Run assessment"
                            >
                              <Play size={16} />
                            </button>
                          )}
                          <button
                            onClick={() => window.open(`/reports/${assessment.assessment_id}`, '_blank')}
                            className="btn btn-ghost btn-sm"
                            aria-label="View report"
                          >
                            <FileText size={16} />
                          </button>
                        </div>
                      </td>
                    </tr>
                  )
                })
              )}
            </tbody>
          </table>
        </div>
      </div>

      {showModal && (
        <div className="modal-overlay" onClick={() => setShowModal(false)} style={{
          position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.5)', zIndex: 1000,
          display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '24px'
        }}>
          <div className="card" style={{ width: '100%', maxWidth: '500px', maxHeight: '90vh', overflow: 'auto' }} onClick={e => e.stopPropagation()}>
            <div style={{ padding: '24px', borderBottom: '1px solid var(--color-border)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <h2 style={{ fontSize: '1.25rem', fontWeight: 600 }}>New Assessment</h2>
              <button onClick={() => setShowModal(false)} className="btn btn-ghost btn-sm">
                <XCircle size={20} />
              </button>
            </div>
            <form onSubmit={handleSubmit} style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
              <div>
                <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                  Domain <span style={{ color: 'var(--color-error)' }}>*</span>
                </label>
                <select
                  className="input"
                  value={formData.domain_id}
                  onChange={(e) => setFormData({ ...formData, domain_id: e.target.value })}
                  required
                >
                  <option value="">Select domain</option>
                  {domains.map(d => <option key={d.domain_id} value={d.domain_id}>{d.name} ({d.domain_id})</option>)}
                </select>
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                  Template
                </label>
                <select
                  className="input"
                  value={formData.template_id}
                  onChange={(e) => setFormData({ ...formData, template_id: e.target.value })}
                >
                  <option value="standard">Standard Assessment</option>
                  <option value="comprehensive">Comprehensive</option>
                  <option value="quick">Quick Check</option>
                </select>
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                  Caller Identity <span style={{ color: 'var(--color-error)' }}>*</span>
                </label>
                <input
                  type="text"
                  className="input"
                  placeholder="system-audit, user-john, agent-xyz"
                  value={formData.caller_identity}
                  onChange={(e) => setFormData({ ...formData, caller_identity: e.target.value })}
                  required
                />
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                  Authority Level <span style={{ color: 'var(--color-error)' }}>*</span>
                </label>
                <select
                  className="input"
                  value={formData.authority_level}
                  onChange={(e) => setFormData({ ...formData, authority_level: e.target.value })}
                  required
                >
                  <option value="A0">A0 - None</option>
                  <option value="A1">A1 - Observer</option>
                  <option value="A2">A2 - Contributor</option>
                  <option value="A3">A3 - Validator</option>
                  <option value="A4">A4 - Recommender (max)</option>
                  <option value="A5">A5 - Approver</option>
                  <option value="A6">A6 - Executor</option>
                  <option value="A7">A7 - Constitutional</option>
                </select>
              </div>

              <div style={{ display: 'flex', gap: '12px', justifyContent: 'flex-end', marginTop: '8px' }}>
                <button type="button" onClick={() => setShowModal(false)} className="btn btn-secondary">
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary" disabled={loading}>
                  {loading ? <Loader2 size={16} className="animate-spin" /> : 'Trigger Assessment'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {showDetail && (
        <div className="modal-overlay" onClick={() => setShowDetail(null)} style={{
          position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.5)', zIndex: 1000,
          display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '24px'
        }}>
          <div className="card" style={{ width: '100%', maxWidth: '900px', maxHeight: '90vh', overflow: 'auto' }} onClick={e => e.stopPropagation()}>
            <div style={{ padding: '24px', borderBottom: '1px solid var(--color-border)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div>
                <h2 style={{ fontSize: '1.25rem', fontWeight: 600 }}>Assessment Details</h2>
                <p style={{ color: 'var(--color-text-secondary)', fontSize: '0.875rem', marginTop: '4px' }}>
                  {showDetail.assessment_id} · {showDetail.domain_id} · {showDetail.caller_identity}
                </p>
              </div>
              <button onClick={() => setShowDetail(null)} className="btn btn-ghost btn-sm">
                <XCircle size={20} />
              </button>
            </div>
            <div style={{ padding: '24px' }}>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '16px', marginBottom: '24px' }}>
                <div className="card" style={{ padding: '16px' }}>
                  <p style={{ fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', color: 'var(--color-text-secondary)', marginBottom: '4px' }}>Status</p>
                  <p style={{ fontSize: '1.25rem', fontWeight: 600, textTransform: 'capitalize' }}>{showDetail.status.toLowerCase()}</p>
                </div>
                <div className="card" style={{ padding: '16px' }}>
                  <p style={{ fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', color: 'var(--color-text-secondary)', marginBottom: '4px' }}>Result</p>
                  <p style={{ fontSize: '1.25rem', fontWeight: 600 }}>{showDetail.overall_result || 'Pending'}</p>
                </div>
                <div className="card" style={{ padding: '16px' }}>
                  <p style={{ fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', color: 'var(--color-text-secondary)', marginBottom: '4px' }}>Authority</p>
                  <p style={{ fontSize: '1.25rem', fontWeight: 600 }}>{showDetail.authority_level}</p>
                </div>
                <div className="card" style={{ padding: '16px' }}>
                  <p style={{ fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', color: 'var(--color-text-secondary)', marginBottom: '4px' }}>Gates</p>
                  <p style={{ fontSize: '1.25rem', fontWeight: 600 }}>{showDetail.gates_passed}/{showDetail.gates_evaluated} passed</p>
                </div>
              </div>

              <div className="card">
                <div style={{ padding: '16px', borderBottom: '1px solid var(--color-border)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <h3 style={{ fontSize: '1rem', fontWeight: 600 }}>Gate Results</h3>
                  {gateLoading && <Loader2 size={18} className="animate-spin" style={{ color: 'var(--color-primary)' }} />}
                </div>
                <div className="table-container" style={{ padding: '0' }}>
                  <table className="table">
                    <thead>
                      <tr>
                        <th>Gate</th>
                        <th>Name</th>
                        <th>Status</th>
                        <th>Evidence Count</th>
                        <th>Details</th>
                      </tr>
                    </thead>
                    <tbody>
                      {gateLoading ? (
                        <tr>
                          <td colSpan={5} style={{ textAlign: 'center', padding: '48px' }}>
                            <Loader2 size={24} className="animate-spin" style={{ color: 'var(--color-primary)' }} />
                          </td>
                        </tr>
                      ) : gateResults.length === 0 ? (
                        <tr>
                          <td colSpan={5} style={{ textAlign: 'center', padding: '48px', color: 'var(--color-text-secondary)' }}>
                            No gate results available
                          </td>
                        </tr>
                      ) : (
                        gateResults.map((gate) => {
                          const gateStatusConfig = {
                            PASS: { icon: CheckCircle, color: 'var(--color-success)', label: 'Pass', class: 'badge-success', animate: false },
                            FAIL: { icon: XCircle, color: 'var(--color-error)', label: 'Fail', class: 'badge-error', animate: false },
                            CONDITIONAL: { icon: AlertTriangle, color: 'var(--color-warning)', label: 'Conditional', class: 'badge-warning', animate: false },
                            PENDING: { icon: Loader2, color: 'var(--color-info)', label: 'Pending', class: 'badge-info', animate: true },
                            SKIPPED: { icon: AlertTriangle, color: 'var(--color-text-secondary)', label: 'Skipped', class: 'badge-neutral', animate: false },
                          }
                          const gs = gateStatusConfig[gate.status]
                          const Icon = gs.icon
                          return (
                            <tr key={gate.gate_id}>
                              <td><code style={{ fontSize: '0.8125rem' }}>{gate.gate_id}</code></td>
                              <td>{gate.name}</td>
                              <td>
                                <span className={`badge ${gs.class} ${gs.animate ? 'animate-pulse' : ''}`}>
                                  <Icon size={12} style={{ marginRight: '4px' }} />
                                  {gs.label}
                                </span>
                              </td>
                              <td>{gate.evidence_count}</td>
                              <td style={{ color: 'var(--color-text-secondary)', fontSize: '0.8125rem' }}>{gate.details || '-'}</td>
                            </tr>
                          )
                        })
                      )}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}