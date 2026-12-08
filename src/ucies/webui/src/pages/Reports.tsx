import { useState, useEffect } from 'react'
import { Search, Loader2, FileText, Download, Eye, Clock, BarChart2, FileCheck, AlertTriangle, Server, Database, Brain, Shield, XCircle } from 'lucide-react'
import { api } from '../lib/api'

interface Report {
  report_id: string
  type: 'ASSESSMENT' | 'GATE' | 'DOMAIN' | 'RETENTION' | 'CONSTITUTIONAL_HALT' | 'EVIDENCE' | 'KNOWLEDGE' | 'COMPLIANCE'
  title: string
  domain_id?: string
  assessment_id?: string
  gate_id?: string
  format: 'JSON' | 'PDF' | 'HTML' | 'MARKDOWN'
  status: 'GENERATING' | 'READY' | 'FAILED' | 'EXPIRED'
  size_bytes?: number
  generated_at: string
  generated_by: string
  expires_at?: string
  download_url?: string
}

export function Reports() {
  const [reports, setReports] = useState<Report[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [search, setSearch] = useState('')
  const [typeFilter, setTypeFilter] = useState<string>('all')
  const [statusFilter, setStatusFilter] = useState<string>('all')
  const [showGenerateModal, setShowGenerateModal] = useState(false)
  const [formData, setFormData] = useState({
    type: 'ASSESSMENT',
    title: '',
    domain_id: '',
    assessment_id: '',
    gate_id: '',
    format: 'PDF',
  })
  const [domains, setDomains] = useState<{domain_id: string, name: string}[]>([])
  const [assessments, setAssessments] = useState<{assessment_id: string}[]>([])
  const [gates, setGates] = useState<{gate_id: string, name: string}[]>([])

  const fetchReports = async () => {
    try {
      setLoading(true)
      const res = await api.reports.list({ limit: 100 })
      setReports(res.data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch reports')
    } finally {
      setLoading(false)
    }
  }

  const fetchReferenceData = async () => {
    try {
      const [domainsRes, assessmentsRes, gatesRes] = await Promise.allSettled([
        api.domains.list(),
        api.assessments.list({ limit: 100 }),
        api.gates.list(),
      ])
      if (domainsRes.status === 'fulfilled') {
        setDomains(domainsRes.value.data.filter((d: any) => d.status === 'ACTIVE'))
      }
      if (assessmentsRes.status === 'fulfilled') {
        setAssessments(assessmentsRes.value.data)
      }
      if (gatesRes.status === 'fulfilled') {
        setGates(gatesRes.value.data)
      }
    } catch (err) {
      console.error('Failed to fetch reference data:', err)
    }
  }

  useEffect(() => {
    fetchReports()
    fetchReferenceData()
  }, [])

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      const data = { ...formData }
      // Remove empty fields
      Object.keys(data).forEach(key => {
        if (data[key as keyof typeof data] === '') {
          delete data[key as keyof typeof data]
        }
      })
      await api.reports.list({ ...data, generate: true }) // This would be a POST in real API
      setShowGenerateModal(false)
      fetchReports()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to generate report')
    }
  }

  const handleDownload = (report: Report) => {
    if (report.download_url) {
      window.open(report.download_url, '_blank')
    }
  }

  const handleView = (report: Report) => {
    if (report.download_url) {
      window.open(report.download_url, '_blank')
    }
  }

  const openGenerateModal = () => {
    setFormData({
      type: 'ASSESSMENT',
      title: '',
      domain_id: '',
      assessment_id: '',
      gate_id: '',
      format: 'PDF',
    })
    setShowGenerateModal(true)
  }

  const statusConfig = {
    GENERATING: { icon: Loader2, color: 'var(--color-primary)', label: 'Generating', class: 'badge-primary', animate: true },
    READY: { icon: FileCheck, color: 'var(--color-success)', label: 'Ready', class: 'badge-success', animate: false },
    FAILED: { icon: AlertTriangle, color: 'var(--color-error)', label: 'Failed', class: 'badge-error', animate: false },
    EXPIRED: { icon: Clock, color: 'var(--color-text-secondary)', label: 'Expired', class: 'badge-neutral', animate: false },
  }

  const typeConfig = {
    ASSESSMENT: { icon: FileCheck, label: 'Assessment', color: 'var(--color-primary)' },
    GATE: { icon: AlertTriangle, label: 'Gate', color: 'var(--color-warning)' },
    DOMAIN: { icon: Server, label: 'Domain', color: 'var(--color-info)' },
    RETENTION: { icon: Clock, label: 'Retention', color: 'var(--color-purple)' },
    CONSTITUTIONAL_HALT: { icon: Shield, label: 'Constitutional Halt', color: 'var(--color-error)' },
    EVIDENCE: { icon: Database, label: 'Evidence', color: 'var(--color-success)' },
    KNOWLEDGE: { icon: Brain, label: 'Knowledge', color: 'var(--color-teal)' },
    COMPLIANCE: { icon: BarChart2, label: 'Compliance', color: 'var(--color-orange)' },
  }

  const filteredReports = reports.filter(r => {
    const matchesSearch = r.report_id.toLowerCase().includes(search.toLowerCase()) ||
      r.title.toLowerCase().includes(search.toLowerCase()) ||
      (r.domain_id && r.domain_id.toLowerCase().includes(search.toLowerCase())) ||
      (r.assessment_id && r.assessment_id.toLowerCase().includes(search.toLowerCase()))
    const matchesType = typeFilter === 'all' || r.type === typeFilter
    const matchesStatus = statusFilter === 'all' || r.status === statusFilter
    return matchesSearch && matchesType && matchesStatus
  })

  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '24px', flexWrap: 'wrap', gap: '16px' }}>
        <div>
          <h1 style={{ fontSize: '1.75rem', fontWeight: 700 }}>Reports</h1>
          <p style={{ color: 'var(--color-text-secondary)', marginTop: '4px' }}>Generate and manage compliance reports</p>
        </div>
        <div style={{ display: 'flex', gap: '12px' }}>
          <div style={{ position: 'relative', width: '300px' }}>
            <Search size={18} style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', color: 'var(--color-text-secondary)' }} />
            <input
              type="text"
              className="input"
              placeholder="Search reports..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              style={{ paddingLeft: '40px' }}
            />
          </div>
          <select className="input" value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)} style={{ width: '200px' }}>
            <option value="all">All Types</option>
            {Object.entries(typeConfig).map(([key, val]) => (
              <option key={key} value={key}>{val.label}</option>
            ))}
          </select>
          <select className="input" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} style={{ width: '160px' }}>
            <option value="all">All Statuses</option>
            <option value="GENERATING">Generating</option>
            <option value="READY">Ready</option>
            <option value="FAILED">Failed</option>
            <option value="EXPIRED">Expired</option>
          </select>
          <button onClick={openGenerateModal} className="btn btn-primary">
            <FileText size={18} />
            Generate Report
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
                <th>Report ID</th>
                <th>Type</th>
                <th>Title</th>
                <th>Domain</th>
                <th>Assessment/Gate</th>
                <th>Format</th>
                <th>Status</th>
                <th>Size</th>
                <th>Generated</th>
                <th>Expires</th>
                <th style={{ textAlign: 'right' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={11} style={{ textAlign: 'center', padding: '48px' }}>
                    <Loader2 size={24} className="animate-spin" style={{ color: 'var(--color-primary)' }} />
                  </td>
                </tr>
              ) : filteredReports.length === 0 ? (
                <tr>
                  <td colSpan={11} style={{ textAlign: 'center', padding: '48px', color: 'var(--color-text-secondary)' }}>
                    No reports found
                  </td>
                </tr>
              ) : (
                filteredReports.map((report) => {
                  const status = statusConfig[report.status]
                  const type = typeConfig[report.type as keyof typeof typeConfig]
                  const Icon = status.icon
                  const TypeIcon = type?.icon || FileText
                  return (
                    <tr key={report.report_id}>
                      <td>
                        <code style={{ fontSize: '0.8125rem' }}>{report.report_id}</code>
                      </td>
                      <td>
                        <span className="badge" style={{ background: `${type?.color}20`, color: type?.color, border: `1px solid ${type?.color}40` }}>
                          <TypeIcon size={12} style={{ marginRight: '4px' }} />
                          {type?.label || report.type}
                        </span>
                      </td>
                      <td style={{ maxWidth: '250px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{report.title}</td>
                      <td>{report.domain_id || '-'}</td>
                      <td>{report.assessment_id || report.gate_id || '-'}</td>
                      <td>
                        <span className="badge badge-info" style={{ fontSize: '0.625rem' }}>{report.format}</span>
                      </td>
                      <td>
                        <span className={`badge ${status.class} ${status.animate ? 'animate-pulse' : ''}`}>
                          <Icon size={12} style={{ marginRight: '4px' }} />
                          {status.label}
                        </span>
                      </td>
                      <td>{report.size_bytes ? formatBytes(report.size_bytes) : '-'}</td>
                      <td>{new Date(report.generated_at).toLocaleString()}</td>
                      <td>{report.expires_at ? new Date(report.expires_at).toLocaleString() : '-'}</td>
                      <td style={{ textAlign: 'right' }}>
                        <div style={{ display: 'flex', gap: '8px', justifyContent: 'flex-end' }}>
                          {report.status === 'READY' && (
                            <>
                              <button
                                onClick={() => handleView(report)}
                                className="btn btn-ghost btn-sm"
                                aria-label="View report"
                              >
                                <Eye size={16} />
                              </button>
                              <button
                                onClick={() => handleDownload(report)}
                                className="btn btn-secondary btn-sm"
                                aria-label="Download report"
                              >
                                <Download size={16} />
                              </button>
                            </>
                          )}
                          {report.status === 'GENERATING' && (
                            <Loader2 size={16} className="animate-spin" style={{ color: 'var(--color-primary)' }} />
                          )}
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

      {showGenerateModal && (
        <div className="modal-overlay" onClick={() => setShowGenerateModal(false)} style={{
          position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.5)', zIndex: 1000,
          display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '24px'
        }}>
          <div className="card" style={{ width: '100%', maxWidth: '600px', maxHeight: '90vh', overflow: 'auto' }} onClick={e => e.stopPropagation()}>
            <div style={{ padding: '24px', borderBottom: '1px solid var(--color-border)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <h2 style={{ fontSize: '1.25rem', fontWeight: 600 }}>Generate Report</h2>
              <button onClick={() => setShowGenerateModal(false)} className="btn btn-ghost btn-sm">
                <XCircle size={20} />
              </button>
            </div>
            <form onSubmit={handleGenerate} style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
              <div>
                <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                  Report Type <span style={{ color: 'var(--color-error)' }}>*</span>
                </label>
                <select
                  className="input"
                  value={formData.type}
                  onChange={(e) => setFormData({ ...formData, type: e.target.value as any })}
                  required
                >
                  {Object.entries(typeConfig).map(([key, val]) => (
                    <option key={key} value={key}>{val.label}</option>
                  ))}
                </select>
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                  Title <span style={{ color: 'var(--color-error)' }}>*</span>
                </label>
                <input
                  type="text"
                  className="input"
                  placeholder="Quarterly Compliance Report"
                  value={formData.title}
                  onChange={(e) => setFormData({ ...formData, title: e.target.value })}
                  required
                />
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
                <div>
                  <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                    Domain
                  </label>
                  <select
                    className="input"
                    value={formData.domain_id}
                    onChange={(e) => setFormData({ ...formData, domain_id: e.target.value })}
                  >
                    <option value="">None</option>
                    {domains.map(d => <option key={d.domain_id} value={d.domain_id}>{d.name} ({d.domain_id})</option>)}
                  </select>
                </div>
                <div>
                  <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                    Format
                  </label>
                  <select
                    className="input"
                    value={formData.format}
                    onChange={(e) => setFormData({ ...formData, format: e.target.value as any })}
                  >
                    <option value="PDF">PDF</option>
                    <option value="JSON">JSON</option>
                    <option value="HTML">HTML</option>
                    <option value="MARKDOWN">Markdown</option>
                  </select>
                </div>
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                  Assessment (for assessment reports)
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
                  Gate (for gate reports)
                </label>
                <select
                  className="input"
                  value={formData.gate_id}
                  onChange={(e) => setFormData({ ...formData, gate_id: e.target.value })}
                >
                  <option value="">None</option>
                  {gates.map(g => <option key={g.gate_id} value={g.gate_id}>{g.gate_id}: {g.name}</option>)}
                </select>
              </div>

              <div style={{ display: 'flex', gap: '12px', justifyContent: 'flex-end', marginTop: '8px' }}>
                <button type="button" onClick={() => setShowGenerateModal(false)} className="btn btn-secondary">
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary" disabled={loading}>
                  {loading ? <Loader2 size={16} className="animate-spin" /> : 'Generate Report'}
                </button>
              </div>
            </form>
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