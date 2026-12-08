import { useState, useEffect } from 'react'
import { Plus, Search, Edit, Trash2, Loader2, AlertTriangle, CheckCircle, XCircle } from 'lucide-react'
import { api } from '../lib/api'

interface Domain {
  domain_id: string
  name: string
  description?: string
  status: 'ACTIVE' | 'ARCHIVED' | 'SUSPENDED'
  mem_u_pvc: string
  encryption_key_id: string
  retention_years: number
  created_at: string
  created_by: string
}

export function Domains() {
  const [domains, setDomains] = useState<Domain[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [search, setSearch] = useState('')
  const [showModal, setShowModal] = useState(false)
  const [editingDomain, setEditingDomain] = useState<Domain | null>(null)
  const [formData, setFormData] = useState<Partial<Domain>>({
    domain_id: '',
    name: '',
    description: '',
    status: 'ACTIVE',
    mem_u_pvc: '',
    encryption_key_id: '',
    retention_years: 1,
  })

  const fetchDomains = async () => {
    try {
      setLoading(true)
      const res = await api.domains.list()
      setDomains(res.data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch domains')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchDomains()
  }, [])

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      if (editingDomain) {
        await api.domains.update(editingDomain.domain_id, formData)
      } else {
        await api.domains.create(formData)
      }
      setShowModal(false)
      setEditingDomain(null)
      fetchDomains()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save domain')
    }
  }

  const handleDelete = async (domainId: string) => {
    if (!window.confirm('Are you sure you want to archive this domain?')) return
    try {
      await api.domains.update(domainId, { status: 'ARCHIVED' })
      fetchDomains()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to archive domain')
    }
  }

  const openCreateModal = () => {
    setFormData({
      domain_id: '',
      name: '',
      description: '',
      status: 'ACTIVE',
      mem_u_pvc: '',
      encryption_key_id: '',
      retention_years: 1,
    })
    setEditingDomain(null)
    setShowModal(true)
  }

  const openEditModal = (domain: Domain) => {
    setFormData({ ...domain })
    setEditingDomain(domain)
    setShowModal(true)
  }

  const filteredDomains = domains.filter(d =>
    d.domain_id.toLowerCase().includes(search.toLowerCase()) ||
    d.name.toLowerCase().includes(search.toLowerCase())
  )

  const statusConfig = {
    ACTIVE: { icon: CheckCircle, color: 'var(--color-success)', label: 'Active' },
    ARCHIVED: { icon: XCircle, color: 'var(--color-text-secondary)', label: 'Archived' },
    SUSPENDED: { icon: AlertTriangle, color: 'var(--color-warning)', label: 'Suspended' },
  }

  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '24px', flexWrap: 'wrap', gap: '16px' }}>
        <div>
          <h1 style={{ fontSize: '1.75rem', fontWeight: 700 }}>Domains</h1>
          <p style={{ color: 'var(--color-text-secondary)', marginTop: '4px' }}>Manage MEM-U domains and cross-domain policies</p>
        </div>
        <div style={{ display: 'flex', gap: '12px' }}>
          <div style={{ position: 'relative', width: '300px' }}>
            <Search size={18} style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', color: 'var(--color-text-secondary)' }} />
            <input
              type="text"
              className="input"
              placeholder="Search domains..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              style={{ paddingLeft: '40px' }}
            />
          </div>
          <button onClick={openCreateModal} className="btn btn-primary">
            <Plus size={18} />
            New Domain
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
                <th>Domain ID</th>
                <th>Name</th>
                <th>Status</th>
                <th>Retention</th>
                <th>PVC</th>
                <th>Created</th>
                <th style={{ textAlign: 'right' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={7} style={{ textAlign: 'center', padding: '48px' }}>
                    <Loader2 size={24} className="animate-spin" style={{ color: 'var(--color-primary)' }} />
                  </td>
                </tr>
              ) : filteredDomains.length === 0 ? (
                <tr>
                  <td colSpan={7} style={{ textAlign: 'center', padding: '48px', color: 'var(--color-text-secondary)' }}>
                    No domains found
                  </td>
                </tr>
              ) : (
                filteredDomains.map((domain) => {
                  const status = statusConfig[domain.status]
                  return (
                    <tr key={domain.domain_id}>
                      <td>
                        <code style={{ fontSize: '0.8125rem' }}>{domain.domain_id}</code>
                      </td>
                      <td style={{ fontWeight: 500 }}>{domain.name}</td>
                      <td>
                        <span className={`badge ${domain.status === 'ACTIVE' ? 'badge-success' : domain.status === 'SUSPENDED' ? 'badge-warning' : 'badge-neutral'}`}>
                          <status.icon size={12} style={{ marginRight: '4px' }} />
                          {status.label}
                        </span>
                      </td>
                      <td>{domain.retention_years} years</td>
                      <td>
                        <code style={{ fontSize: '0.75rem' }}>{domain.mem_u_pvc}</code>
                      </td>
                      <td>{new Date(domain.created_at).toLocaleDateString()}</td>
                      <td style={{ textAlign: 'right' }}>
                        <div style={{ display: 'flex', gap: '8px', justifyContent: 'flex-end' }}>
                          <button
                            onClick={() => openEditModal(domain)}
                            className="btn btn-ghost btn-sm"
                            aria-label="Edit domain"
                          >
                            <Edit size={16} />
                          </button>
                          {domain.status === 'ACTIVE' && (
                            <button
                              onClick={() => handleDelete(domain.domain_id)}
                              className="btn btn-ghost btn-sm"
                              aria-label="Archive domain"
                              style={{ color: 'var(--color-error)' }}
                            >
                              <Trash2 size={16} />
                            </button>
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

      {showModal && (
        <div className="modal-overlay" onClick={() => setShowModal(false)} style={{
          position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.5)', zIndex: 1000,
          display: 'flex', alignItems: 'center', justifyContent: 'center', padding: '24px'
        }}>
          <div className="card" style={{ width: '100%', maxWidth: '500px', maxHeight: '90vh', overflow: 'auto' }} onClick={e => e.stopPropagation()}>
            <div style={{ padding: '24px', borderBottom: '1px solid var(--color-border)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <h2 style={{ fontSize: '1.25rem', fontWeight: 600 }}>
                {editingDomain ? 'Edit Domain' : 'Create Domain'}
              </h2>
              <button onClick={() => setShowModal(false)} className="btn btn-ghost btn-sm">
                <XCircle size={20} />
              </button>
            </div>
            <form onSubmit={handleSubmit} style={{ padding: '24px', display: 'flex', flexDirection: 'column', gap: '16px' }}>
              <div>
                <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                  Domain ID
                </label>
                <input
                  type="text"
                  className="input"
                  placeholder="finance, hr, engineering"
                  value={formData.domain_id}
                  onChange={(e) => setFormData({ ...formData, domain_id: e.target.value })}
                  required
                  disabled={!!editingDomain}
                />
                <p style={{ fontSize: '0.6875rem', color: 'var(--color-text-secondary)', marginTop: '4px' }}>
                  {editingDomain ? 'Cannot be changed after creation' : 'Lowercase, alphanumeric, hyphens only'}
                </p>
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                  Display Name
                </label>
                <input
                  type="text"
                  className="input"
                  placeholder="Finance Domain"
                  value={formData.name}
                  onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                  required
                />
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                  Description
                </label>
                <textarea
                  className="input"
                  rows={3}
                  placeholder="Description of this domain's purpose"
                  value={formData.description || ''}
                  onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                />
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                  Status
                </label>
                <select
                  className="input"
                  value={formData.status}
                  onChange={(e) => setFormData({ ...formData, status: e.target.value as any })}
                >
                  <option value="ACTIVE">Active</option>
                  <option value="ARCHIVED">Archived</option>
                  <option value="SUSPENDED">Suspended</option>
                </select>
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                  MEM-U PVC Name
                </label>
                <input
                  type="text"
                  className="input"
                  placeholder="ucies-finance-mem-u"
                  value={formData.mem_u_pvc}
                  onChange={(e) => setFormData({ ...formData, mem_u_pvc: e.target.value })}
                  required
                />
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                  Encryption Key ID
                </label>
                <input
                  type="text"
                  className="input"
                  placeholder="kms-key-finance"
                  value={formData.encryption_key_id}
                  onChange={(e) => setFormData({ ...formData, encryption_key_id: e.target.value })}
                  required
                />
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '6px' }}>
                  Retention (years)
                </label>
                <input
                  type="number"
                  className="input"
                  min="1"
                  max="100"
                  value={formData.retention_years}
                  onChange={(e) => setFormData({ ...formData, retention_years: parseInt(e.target.value) })}
                  required
                />
              </div>

              <div style={{ display: 'flex', gap: '12px', justifyContent: 'flex-end', marginTop: '8px' }}>
                <button type="button" onClick={() => setShowModal(false)} className="btn btn-secondary">
                  Cancel
                </button>
                <button type="submit" className="btn btn-primary" disabled={loading}>
                  {loading ? <Loader2 size={16} className="animate-spin" /> : editingDomain ? 'Update' : 'Create'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}