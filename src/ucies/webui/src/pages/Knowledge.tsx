import { useState, useEffect } from 'react'
import { Plus, Search, Eye, Loader2, AlertTriangle, CheckCircle, XCircle, ArrowRight, Brain, FileText, Shield } from 'lucide-react'
import { api } from '../lib/api'

interface KnowledgeRecord {
  record_id: string
  domain_id: string
  title: string
  content: string
  epistemic_status: 'VERIFIED' | 'CORROBORATED' | 'PLAUSIBLE' | 'CONJECTURAL' | 'DISPUTED' | 'REFUTED' | 'SUPERSEDED' | 'ARCHIVED' | 'CLASSIFIED' | 'EXPERIMENTAL' | 'DEPRECATED' | 'HYPOTHETICAL' | 'VALIDATED' | 'CERTIFIED'
  knowledge_state: 'ACTIVE' | 'PENDING_REVIEW' | 'UNDER_REVIEW' | 'REQUIRES_CORROBORATION' | 'AWAITING_VALIDATION' | 'CONDITIONALLY_ACCEPTED' | 'ON_HOLD' | 'RETIRED' | 'MERGED' | 'SPLIT' | 'QUARANTINED' | 'EMERGENCY_REVIEW' | 'LEGAL_HOLD'
  memory_class: 'MEM-W' | 'MEM-E' | 'MEM-K' | 'MEM-M' | 'MEM-D' | 'MEM-P' | 'MEM-U'
  confidence: number
  source: string
  tags: string[]
  created_at: string
  created_by: string
  updated_at: string
}

const epistemicStatusConfig = {
  VERIFIED: { icon: CheckCircle, color: 'var(--color-success)', label: 'Verified', class: 'badge-success' },
  CORROBORATED: { icon: CheckCircle, color: 'var(--color-primary)', label: 'Corroborated', class: 'badge-primary' },
  PLAUSIBLE: { icon: Brain, color: 'var(--color-info)', label: 'Plausible', class: 'badge-info' },
  CONJECTURAL: { icon: AlertTriangle, color: 'var(--color-warning)', label: 'Conjectural', class: 'badge-warning' },
  DISPUTED: { icon: AlertTriangle, color: 'var(--color-error)', label: 'Disputed', class: 'badge-error' },
  REFUTED: { icon: XCircle, color: 'var(--color-error)', label: 'Refuted', class: 'badge-error' },
  SUPERSEDED: { icon: ArrowRight, color: 'var(--color-text-secondary)', label: 'Superseded', class: 'badge-neutral' },
  ARCHIVED: { icon: FileText, color: 'var(--color-text-secondary)', label: 'Archived', class: 'badge-neutral' },
  CLASSIFIED: { icon: Shield, color: 'var(--color-warning)', label: 'Classified', class: 'badge-warning' },
  EXPERIMENTAL: { icon: Brain, color: 'var(--color-info)', label: 'Experimental', class: 'badge-info' },
  DEPRECATED: { icon: XCircle, color: 'var(--color-text-secondary)', label: 'Deprecated', class: 'badge-neutral' },
  HYPOTHETICAL: { icon: Brain, color: 'var(--color-warning)', label: 'Hypothetical', class: 'badge-warning' },
  VALIDATED: { icon: CheckCircle, color: 'var(--color-success)', label: 'Validated', class: 'badge-success' },
  CERTIFIED: { icon: Shield, color: 'var(--color-primary)', label: 'Certified', class: 'badge-primary' },
}

const memoryClassConfig = {
  'MEM-W': { label: 'Working', color: 'var(--color-primary)', description: 'Active working memory' },
  'MEM-E': { label: 'Episodic', color: 'var(--color-info)', description: 'Event-based memory' },
  'MEM-K': { label: 'Knowledge', color: 'var(--color-success)', description: 'Structured knowledge' },
  'MEM-M': { label: 'Model', color: 'var(--color-warning)', description: 'Model parameters/weights' },
  'MEM-D': { label: 'Derived', color: 'var(--color-purple)', description: 'Derived/inferred memory' },
  'MEM-P': { label: 'Procedural', color: 'var(--color-orange)', description: 'Procedural/skill memory' },
  'MEM-U': { label: 'Unified', color: 'var(--color-teal)', description: 'Unified cross-domain' },
}

export function Knowledge() {
  const [records, setRecords] = useState<KnowledgeRecord[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState<string>('all')
  const [classFilter, setClassFilter] = useState<string>('all')
  const [showModal, setShowModal] = useState(false)
  const [showDetail, setShowDetail] = useState<KnowledgeRecord | null>(null)
  const [formData, setFormData] = useState({
    domain_id: '',
    title: '',
    content: '',
    epistemic_status: 'CONJECTURAL',
    knowledge_state: 'ACTIVE',
    memory_class: 'MEM-K',
    confidence: 0.5,
    source: '',
    tags: '',
  })
  const [domains, setDomains] = useState<{domain_id: string, name: string}[]>([])

  const fetchRecords = async () => {
    try {
      setLoading(true)
      const res = await api.knowledge.list({ limit: 100 })
      setRecords(res.data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch knowledge records')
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
    fetchRecords()
    fetchDomains()
  }, [])

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      await api.knowledge.create({
        domain_id: formData.domain_id,
        title: formData.title,
        content: formData.content,
        epistemic_status: formData.epistemic_status,
        knowledge_state: formData.knowledge_state,
        memory_class: formData.memory_class,
        confidence: formData.confidence,
        source: formData.source,
        tags: formData.tags.split(',').map(t => t.trim()).filter(Boolean),
      })
      setShowModal(false)
      fetchRecords()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create knowledge record')
    }
  }

  const handleTransition = async (recordId: string, newStatus: string) => {
    try {
      const { authority } = JSON.parse(localStorage.getItem('ucies-auth') || '{}')?.state || {}
      await api.knowledge.transition(recordId, newStatus, authority || 'A1')
      fetchRecords()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to transition record')
    }
  }

  const openCreateModal = () => {
    setFormData({
      domain_id: '',
      title: '',
      content: '',
      epistemic_status: 'CONJECTURAL',
      knowledge_state: 'ACTIVE',
      memory_class: 'MEM-K',
      confidence: 0.5,
      source: '',
      tags: '',
    })
    setShowModal(true)
  }

  const filteredRecords = records.filter(r => {
    const matchesSearch = r.record_id.toLowerCase().includes(search.toLowerCase()) ||
      r.title.toLowerCase().includes(search.toLowerCase()) ||
      r.content.toLowerCase().includes(search.toLowerCase()) ||
      r.tags.some(t => t.toLowerCase().includes(search.toLowerCase()))
    const matchesStatus = statusFilter === 'all' || r.epistemic_status === statusFilter
    const matchesClass = classFilter === 'all' || r.memory_class === classFilter
    return matchesSearch && matchesStatus && matchesClass
  })

  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '24px', flexWrap: 'wrap', gap: '16px' }}>
        <div>
          <h1 style={{ fontSize: '1.75rem', fontWeight: 700 }}>Knowledge</h1>
          <p style={{ color: 'var(--color-text-secondary)', marginTop: '4px' }}>Manage knowledge records with epistemic tracking</p>
        </div>
        <div style={{ display: 'flex', gap: '12px' }}>
          <div style={{ position: 'relative', width: '300px' }}>
            <Search size={18} style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', color: 'var(--color-text-secondary)' }} />
            <input
              type="text"
              className="input"
              placeholder="Search knowledge..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              style={{ paddingLeft: '40px' }}
            />
          </div>
          <select className="input" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} style={{ width: '200px' }}>
            <option value="all">All Epistemic Statuses</option>
            {Object.keys(epistemicStatusConfig).map(s => <option key={s} value={s}>{epistemicStatusConfig[s as keyof typeof epistemicStatusConfig].label}</option>)}
          </select>
          <select className="input" value={classFilter} onChange={(e) => setClassFilter(e.target.value)} style={{ width: '160px' }}>
            <option value="all">All Memory Classes</option>
            {Object.keys(memoryClassConfig).map(c => <option key={c} value={c}>{memoryClassConfig[c as keyof typeof memoryClassConfig].label}</option>)}
          </select>
          <button onClick={openCreateModal} className="btn btn-primary">
            <Plus size={18} />
            New Record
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
                <th>Record ID</th>
                <th>Domain</th>
                <th>Title</th>
                <th>Epistemic Status</th>
                <th>Knowledge State</th>
                <th>Memory Class</th>
                <th>Confidence</th>
                <th>Source</th>
                <th>Updated</th>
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
              ) : filteredRecords.length === 0 ? (
                <tr>
                  <td colSpan={10} style={{ textAlign: 'center', padding: '48px', color: 'var(--color-text-secondary)' }}>
                    No knowledge records found
                  </td>
                </tr>
              ) : (
                filteredRecords.map((record) => {
                  const status = epistemicStatusConfig[record.epistemic_status]
                  const memClass = memoryClassConfig[record.memory_class]
                  const Icon = status.icon
                  return (
                    <tr key={record.record_id}>
                      <td>
                        <code style={{ fontSize: '0.8125rem' }}>{record.record_id}</code>
                      </td>
                      <td>{record.domain_id}</td>
                      <td style={{ maxWidth: '250px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                        {record.title}
                      </td>
                      <td>
                        <span className={`badge ${status.class}`}>
                          <Icon size={12} style={{ marginRight: '4px' }} />
                          {status.label}
                        </span>
                      </td>
                      <td>
                        <span className="badge badge-info" style={{ fontSize: '0.625rem' }}>
                          {record.knowledge_state.replace(/_/g, ' ')}
                        </span>
                      </td>
                      <td>
                        <span
                          className="badge"
                          style={{
                            background: `${memClass.color}20`,
                            color: memClass.color,
                            border: `1px solid ${memClass.color}40`
                          }}
                          title={memClass.description}
                        >
                          {record.memory_class}
                        </span>
                      </td>
                      <td>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                          <div style={{ width: '60px', height: '6px', background: 'var(--color-border)', borderRadius: '3px', overflow: 'hidden' }}>
                            <div style={{ width: `${record.confidence * 100}%`, height: '100%', background: record.confidence >= 0.8 ? 'var(--color-success)' : record.confidence >= 0.5 ? 'var(--color-warning)' : 'var(--color-error)' }} />
                          </div>
                          <span style={{ fontSize: '0.75rem', fontWeight: 500 }}>{Math.round(record.confidence * 100)}%</span>
                        </div>
                      </td>
                      <td style={{ maxWidth: '120px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{record.source}</td>
                      <td>{new Date(record.updated_at).toLocaleString()}</td>
                      <td style={{ textAlign: 'right' }}>
                        <div style={{ display: 'flex', gap: '8px', justifyContent: 'flex-end' }}>
                          <button
                            onClick={() => setShowDetail(record)}
                            className="btn btn-ghost btn-sm"
                            aria-label="View details"
                          >
                            <Eye size={16} />
                          </button>
                          <button
                            onClick={() => handleTransition(record.record_id, 'VALIDATED')}
                            className="btn btn-ghost btn-sm"
                            aria-label="Validate"
                            disabled={record.epistemic_status === 'VALIDATED' || record.epistemic_status === 'CERTIFIED'}
                          >
                            <CheckCircle size={16} />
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
          <div className="card" style={{ width: '100%', maxWidth: '700px', maxHeight: '90vh', overflow: 'auto' }} onClick={e => e.stopPropagation()}>
            <div style={{ padding: '24px', borderBottom: '1px solid var(--color-border)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <h2 style={{ fontSize: '1.25rem', fontWeight: 600 }}>New Knowledge Record</h2>
              <button onClick={() => setShowModal(false)} className="btn btn-ghost btn-sm">
                <XCircle size={20} />
              </button>
            </div>
            <form onSubmit={handleSubmit} style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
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
                    Memory Class <span style={{ color: 'var(--color-error)' }}>*</span>
                  </label>
                  <select
                    className="input"
                    value={formData.memory_class}
                    onChange={(e) => setFormData({ ...formData, memory_class: e.target.value as any })}
                    required
                  >
                    {Object.entries(memoryClassConfig).map(([key, val]) => (
                      <option key={key} value={key}>{val.label} ({key})</option>
                    ))}
                  </select>
                </div>
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                  Title <span style={{ color: 'var(--color-error)' }}>*</span>
                </label>
                <input
                  type="text"
                  className="input"
                  placeholder="Knowledge record title"
                  value={formData.title}
                  onChange={(e) => setFormData({ ...formData, title: e.target.value })}
                  required
                />
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                  Content <span style={{ color: 'var(--color-error)' }}>*</span>
                </label>
                <textarea
                  className="input"
                  rows={6}
                  placeholder="Knowledge content (markdown supported)"
                  value={formData.content}
                  onChange={(e) => setFormData({ ...formData, content: e.target.value })}
                  required
                />
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '16px' }}>
                <div>
                  <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                    Epistemic Status
                  </label>
                  <select
                    className="input"
                    value={formData.epistemic_status}
                    onChange={(e) => setFormData({ ...formData, epistemic_status: e.target.value as any })}
                  >
                    {Object.entries(epistemicStatusConfig).map(([key, val]) => (
                      <option key={key} value={key}>{val.label}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                    Knowledge State
                  </label>
                  <select
                    className="input"
                    value={formData.knowledge_state}
                    onChange={(e) => setFormData({ ...formData, knowledge_state: e.target.value as any })}
                  >
                    <option value="ACTIVE">Active</option>
                    <option value="PENDING_REVIEW">Pending Review</option>
                    <option value="UNDER_REVIEW">Under Review</option>
                    <option value="REQUIRES_CORROBORATION">Requires Corroboration</option>
                    <option value="AWAITING_VALIDATION">Awaiting Validation</option>
                    <option value="CONDITIONALLY_ACCEPTED">Conditionally Accepted</option>
                    <option value="ON_HOLD">On Hold</option>
                    <option value="RETIRED">Retired</option>
                    <option value="MERGED">Merged</option>
                    <option value="SPLIT">Split</option>
                    <option value="QUARANTINED">Quarantined</option>
                    <option value="EMERGENCY_REVIEW">Emergency Review</option>
                    <option value="LEGAL_HOLD">Legal Hold</option>
                  </select>
                </div>
                <div>
                  <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                    Confidence
                  </label>
                  <input
                    type="range"
                    min="0"
                    max="1"
                    step="0.01"
                    value={formData.confidence}
                    onChange={(e) => setFormData({ ...formData, confidence: parseFloat(e.target.value) })}
                    style={{ width: '100%', marginTop: '8px' }}
                  />
                  <p style={{ fontSize: '0.75rem', color: 'var(--color-text-secondary)', marginTop: '4px' }}>{Math.round(formData.confidence * 100)}%</p>
                </div>
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                  Source
                </label>
                <input
                  type="text"
                  className="input"
                  placeholder="Source of this knowledge (document, system, expert, etc.)"
                  value={formData.source}
                  onChange={(e) => setFormData({ ...formData, source: e.target.value })}
                />
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                  Tags (comma-separated)
                </label>
                <input
                  type="text"
                  className="input"
                  placeholder="policy, compliance, gate-g1"
                  value={formData.tags}
                  onChange={(e) => setFormData({ ...formData, tags: e.target.value })}
                />
              </div>

              <div style={{ display: 'flex', gap: '12px', justifyContent: 'flex-end', marginTop: '8px' }}>
                <button type="button" onClick={() => setShowModal(false)} className="btn btn-secondary">
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary" disabled={loading}>
                  {loading ? <Loader2 size={16} className="animate-spin" /> : 'Create Record'}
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
          <div className="card" style={{ width: '100%', maxWidth: '800px', maxHeight: '90vh', overflow: 'auto' }} onClick={e => e.stopPropagation()}>
            <div style={{ padding: '24px', borderBottom: '1px solid var(--color-border)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div>
                <h2 style={{ fontSize: '1.25rem', fontWeight: 600 }}>Knowledge Record Details</h2>
                <p style={{ color: 'var(--color-text-secondary)', fontSize: '0.875rem', marginTop: '4px' }}>{showDetail.record_id}</p>
              </div>
              <button onClick={() => setShowDetail(null)} className="btn btn-ghost btn-sm">
                <XCircle size={20} />
              </button>
            </div>
            <div style={{ padding: '24px' }}>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '16px', marginBottom: '24px' }}>
                <div className="card" style={{ padding: '16px' }}>
                  <p style={{ fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', color: 'var(--color-text-secondary)', marginBottom: '4px' }}>Domain</p>
                  <p style={{ fontSize: '1rem', fontWeight: 500 }}>{showDetail.domain_id}</p>
                </div>
                <div className="card" style={{ padding: '16px' }}>
                  <p style={{ fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', color: 'var(--color-text-secondary)', marginBottom: '4px' }}>Epistemic Status</p>
                  <p style={{ fontSize: '1rem', fontWeight: 500 }}>{epistemicStatusConfig[showDetail.epistemic_status].label}</p>
                </div>
                <div className="card" style={{ padding: '16px' }}>
                  <p style={{ fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', color: 'var(--color-text-secondary)', marginBottom: '4px' }}>Memory Class</p>
                  <p style={{ fontSize: '1rem', fontWeight: 500 }}>{memoryClassConfig[showDetail.memory_class].label} ({showDetail.memory_class})</p>
                </div>
                <div className="card" style={{ padding: '16px' }}>
                  <p style={{ fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', color: 'var(--color-text-secondary)', marginBottom: '4px' }}>Confidence</p>
                  <p style={{ fontSize: '1rem', fontWeight: 500 }}>{Math.round(showDetail.confidence * 100)}%</p>
                </div>
              </div>

              <div className="card" style={{ padding: '16px', marginBottom: '16px' }}>
                <h3 style={{ fontSize: '0.875rem', fontWeight: 600, marginBottom: '12px' }}>Content</h3>
                <div style={{ fontSize: '0.8125rem', lineHeight: '1.6', whiteSpace: 'pre-wrap' }}>{showDetail.content}</div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
                <div className="card" style={{ padding: '16px' }}>
                  <h3 style={{ fontSize: '0.875rem', fontWeight: 600, marginBottom: '12px' }}>Metadata</h3>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', fontSize: '0.8125rem' }}>
                    <div><strong>Source:</strong> {showDetail.source || 'Not specified'}</div>
                    <div><strong>Knowledge State:</strong> {showDetail.knowledge_state.replace(/_/g, ' ')}</div>
                    <div><strong>Created By:</strong> {showDetail.created_by}</div>
                    <div><strong>Created At:</strong> {new Date(showDetail.created_at).toLocaleString()}</div>
                    <div><strong>Updated At:</strong> {new Date(showDetail.updated_at).toLocaleString()}</div>
                  </div>
                </div>
                <div className="card" style={{ padding: '16px' }}>
                  <h3 style={{ fontSize: '0.875rem', fontWeight: 600, marginBottom: '12px' }}>Actions</h3>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                    {['VALIDATED', 'CERTIFIED', 'CORROBORATED', 'SUPERSEDED', 'ARCHIVED'].map(status => (
                      <button
                        key={status}
                        onClick={() => handleTransition(showDetail.record_id, status)}
                        className="btn btn-secondary"
                        disabled={showDetail.epistemic_status === status}
                      >
                        Transition to {epistemicStatusConfig[status as keyof typeof epistemicStatusConfig]?.label || status}
                      </button>
                    ))}
                  </div>
                </div>
              </div>

              {showDetail.tags.length > 0 && (
                <div className="card" style={{ padding: '16px', marginTop: '16px' }}>
                  <h3 style={{ fontSize: '0.875rem', fontWeight: 600, marginBottom: '12px' }}>Tags</h3>
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
                    {showDetail.tags.map(tag => (
                      <span key={tag} className="badge badge-info" style={{ fontSize: '0.6875rem' }}>{tag}</span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}