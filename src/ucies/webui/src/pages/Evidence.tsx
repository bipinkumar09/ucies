import { useState, useEffect } from 'react'
import { Plus, Search, Eye, Loader2, CheckCircle, XCircle, Download, Shield } from 'lucide-react'
import { api } from '../lib/api'

interface EvidenceItem {
  evidence_id: string
  domain_id: string
  assessment_id?: string
  gate_id?: string
  content_hash: string
  content_preview: string
  content_type: string
  size_bytes: number
  verified: boolean
  verification_method?: string
  verified_at?: string
  verified_by?: string
  created_at: string
  created_by: string
  tags: string[]
}

export function Evidence() {
  const [evidence, setEvidence] = useState<EvidenceItem[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [search, setSearch] = useState('')
  const [filter, setFilter] = useState<'all' | 'verified' | 'unverified'>('all')
  const [showModal, setShowModal] = useState(false)
  const [showDetail, setShowDetail] = useState<EvidenceItem | null>(null)
  const [formData, setFormData] = useState({
    domain_id: '',
    assessment_id: '',
    gate_id: '',
    content: '',
    content_type: 'text/plain',
    tags: '',
  })
  const [domains, setDomains] = useState<{domain_id: string, name: string}[]>([])
  const [assessments, setAssessments] = useState<{assessment_id: string, domain_id: string}[]>([])

  const fetchEvidence = async () => {
    try {
      setLoading(true)
      const res = await api.evidence.list({ limit: 100 })
      setEvidence(res.data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch evidence')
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

  const fetchAssessments = async () => {
    try {
      const res = await api.assessments.list({ limit: 100 })
      setAssessments(res.data)
    } catch (err) {
      console.error('Failed to fetch assessments:', err)
    }
  }

  useEffect(() => {
    fetchEvidence()
    fetchDomains()
    fetchAssessments()
  }, [])

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      await api.evidence.append({
        domain_id: formData.domain_id,
        assessment_id: formData.assessment_id || undefined,
        gate_id: formData.gate_id || undefined,
        content: formData.content,
        content_type: formData.content_type,
        tags: formData.tags.split(',').map(t => t.trim()).filter(Boolean),
      })
      setShowModal(false)
      fetchEvidence()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to append evidence')
    }
  }

  const handleVerify = async (evidenceId: string) => {
    try {
      await api.evidence.verify(evidenceId)
      fetchEvidence()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to verify evidence')
    }
  }

  const openCreateModal = () => {
    setFormData({
      domain_id: '',
      assessment_id: '',
      gate_id: '',
      content: '',
      content_type: 'text/plain',
      tags: '',
    })
    setShowModal(true)
  }

  const filteredEvidence = evidence.filter(e => {
    const matchesSearch = e.evidence_id.toLowerCase().includes(search.toLowerCase()) ||
      e.domain_id.toLowerCase().includes(search.toLowerCase()) ||
      e.content_preview.toLowerCase().includes(search.toLowerCase()) ||
      e.tags.some(t => t.toLowerCase().includes(search.toLowerCase()))
    const matchesFilter = filter === 'all' || (filter === 'verified' && e.verified) || (filter === 'unverified' && !e.verified)
    return matchesSearch && matchesFilter
  })

  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '24px', flexWrap: 'wrap', gap: '16px' }}>
        <div>
          <h1 style={{ fontSize: '1.75rem', fontWeight: 700 }}>Evidence</h1>
          <p style={{ color: 'var(--color-text-secondary)', marginTop: '4px' }}>Manage and verify evidence packages</p>
        </div>
        <div style={{ display: 'flex', gap: '12px' }}>
          <div style={{ position: 'relative', width: '300px' }}>
            <Search size={18} style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', color: 'var(--color-text-secondary)' }} />
            <input
              type="text"
              className="input"
              placeholder="Search evidence..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              style={{ paddingLeft: '40px' }}
            />
          </div>
          <select className="input" value={filter} onChange={(e) => setFilter(e.target.value as any)} style={{ width: '180px' }}>
            <option value="all">All</option>
            <option value="verified">Verified</option>
            <option value="unverified">Unverified</option>
          </select>
          <button onClick={openCreateModal} className="btn btn-primary">
            <Plus size={18} />
            Add Evidence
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
                <th>Evidence ID</th>
                <th>Domain</th>
                <th>Assessment</th>
                <th>Gate</th>
                <th>Hash</th>
                <th>Type</th>
                <th>Size</th>
                <th>Verified</th>
                <th>Created</th>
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
              ) : filteredEvidence.length === 0 ? (
                <tr>
                  <td colSpan={10} style={{ textAlign: 'center', padding: '48px', color: 'var(--color-text-secondary)' }}>
                    No evidence found
                  </td>
                </tr>
              ) : (
                filteredEvidence.map((item) => (
                  <tr key={item.evidence_id}>
                    <td>
                      <code style={{ fontSize: '0.8125rem' }}>{item.evidence_id}</code>
                    </td>
                    <td>{item.domain_id}</td>
                    <td>{item.assessment_id || '-'}</td>
                    <td>{item.gate_id || '-'}</td>
                    <td>
                      <code style={{ fontSize: '0.75rem' }}>{item.content_hash.slice(0, 16)}...</code>
                    </td>
                    <td>
                      <span className="badge badge-info" style={{ fontSize: '0.625rem' }}>{item.content_type}</span>
                    </td>
                    <td>{formatBytes(item.size_bytes)}</td>
                    <td>
                      <span className={`badge ${item.verified ? 'badge-success' : 'badge-warning'}`}>
                        <CheckCircle size={12} style={{ marginRight: '4px' }} />
                        {item.verified ? 'Verified' : 'Pending'}
                      </span>
                    </td>
                    <td>{new Date(item.created_at).toLocaleString()}</td>
                    <td style={{ textAlign: 'right' }}>
                      <div style={{ display: 'flex', gap: '8px', justifyContent: 'flex-end' }}>
                        <button
                          onClick={() => setShowDetail(item)}
                          className="btn btn-ghost btn-sm"
                          aria-label="View details"
                        >
                          <Eye size={16} />
                        </button>
                        {!item.verified && (
                          <button
                            onClick={() => handleVerify(item.evidence_id)}
                            className="btn btn-ghost btn-sm"
                            aria-label="Verify evidence"
                          >
                            <Shield size={16} />
                          </button>
                        )}
                        <button
                          onClick={() => window.open(`/api/evidence/${item.evidence_id}/download`, '_blank')}
                          className="btn btn-ghost btn-sm"
                          aria-label="Download evidence"
                        >
                          <Download size={16} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))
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
          <div className="card" style={{ width: '100%', maxWidth: '600px', maxHeight: '90vh', overflow: 'auto' }} onClick={e => e.stopPropagation()}>
            <div style={{ padding: '24px', borderBottom: '1px solid var(--color-border)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <h2 style={{ fontSize: '1.25rem', fontWeight: 600 }}>Add Evidence</h2>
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
                  Assessment (optional)
                </label>
                <select
                  className="input"
                  value={formData.assessment_id}
                  onChange={(e) => setFormData({ ...formData, assessment_id: e.target.value })}
                >
                  <option value="">None</option>
                  {assessments.map(a => <option key={a.assessment_id} value={a.assessment_id}>{a.assessment_id}</option>)}
                </select>
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                  Gate ID (optional)
                </label>
                <input
                  type="text"
                  className="input"
                  placeholder="G1, G5, etc."
                  value={formData.gate_id}
                  onChange={(e) => setFormData({ ...formData, gate_id: e.target.value })}
                />
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                  Content <span style={{ color: 'var(--color-error)' }}>*</span>
                </label>
                <textarea
                  className="input"
                  rows={6}
                  placeholder="Evidence content (JSON, text, base64, etc.)"
                  value={formData.content}
                  onChange={(e) => setFormData({ ...formData, content: e.target.value })}
                  required
                />
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                  Content Type
                </label>
                <select
                  className="input"
                  value={formData.content_type}
                  onChange={(e) => setFormData({ ...formData, content_type: e.target.value })}
                >
                  <option value="text/plain">text/plain</option>
                  <option value="application/json">application/json</option>
                  <option value="application/pdf">application/pdf</option>
                  <option value="text/markdown">text/markdown</option>
                  <option value="application/octet-stream">application/octet-stream</option>
                </select>
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                  Tags (comma-separated)
                </label>
                <input
                  type="text"
                  className="input"
                  placeholder="audit, compliance, gate-g1"
                  value={formData.tags}
                  onChange={(e) => setFormData({ ...formData, tags: e.target.value })}
                />
              </div>

              <div style={{ display: 'flex', gap: '12px', justifyContent: 'flex-end', marginTop: '8px' }}>
                <button type="button" onClick={() => setShowModal(false)} className="btn btn-secondary">
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary" disabled={loading}>
                  {loading ? <Loader2 size={16} className="animate-spin" /> : 'Add Evidence'}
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
                <h2 style={{ fontSize: '1.25rem', fontWeight: 600 }}>Evidence Details</h2>
                <p style={{ color: 'var(--color-text-secondary)', fontSize: '0.875rem', marginTop: '4px' }}>{showDetail.evidence_id}</p>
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
                  <p style={{ fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', color: 'var(--color-text-secondary)', marginBottom: '4px' }}>Verified</p>
                  <p style={{ fontSize: '1rem', fontWeight: 500 }}>{showDetail.verified ? 'Yes' : 'No'}</p>
                </div>
                <div className="card" style={{ padding: '16px' }}>
                  <p style={{ fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', color: 'var(--color-text-secondary)', marginBottom: '4px' }}>Content Type</p>
                  <p style={{ fontSize: '1rem', fontWeight: 500 }}>{showDetail.content_type}</p>
                </div>
                <div className="card" style={{ padding: '16px' }}>
                  <p style={{ fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', color: 'var(--color-text-secondary)', marginBottom: '4px' }}>Size</p>
                  <p style={{ fontSize: '1rem', fontWeight: 500 }}>{formatBytes(showDetail.size_bytes)}</p>
                </div>
              </div>

              {showDetail.verified && (
                <div className="card" style={{ padding: '16px', marginBottom: '16px', borderLeft: '4px solid var(--color-success)' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
                    <CheckCircle size={16} style={{ color: 'var(--color-success)' }} />
                    <span style={{ fontWeight: 600, color: 'var(--color-success)' }}>Verified</span>
                  </div>
                  <p style={{ fontSize: '0.8125rem', color: 'var(--color-text-secondary)' }}>
                    Method: {showDetail.verification_method || 'Unknown'} ·
                    By: {showDetail.verified_by || 'Unknown'} ·
                    At: {showDetail.verified_at ? new Date(showDetail.verified_at).toLocaleString() : 'Unknown'}
                  </p>
                </div>
              )}

              <div className="card" style={{ padding: '16px', marginBottom: '16px' }}>
                <h3 style={{ fontSize: '0.875rem', fontWeight: 600, marginBottom: '12px' }}>Content Hash (SHA-256)</h3>
                <code style={{ fontSize: '0.75rem', wordBreak: 'break-all', fontFamily: 'monospace' }}>{showDetail.content_hash}</code>
              </div>

              <div className="card" style={{ padding: '16px' }}>
                <h3 style={{ fontSize: '0.875rem', fontWeight: 600, marginBottom: '12px' }}>Content Preview</h3>
                <pre style={{ fontSize: '0.75rem', maxHeight: '300px', overflow: 'auto', whiteSpace: 'pre-wrap', fontFamily: 'monospace' }}>{showDetail.content_preview}</pre>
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

function formatBytes(bytes: number): string {
  if (bytes === 0) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
}