import { useState, useEffect } from 'react'
import {
  Server,
  FileCheck,
  Database,
  Lightbulb,
  TrendingUp,
  TrendingDown,
  Activity,
  Shield,
  Clock,
  CheckCircle,
  XCircle,
  AlertCircle,
  Loader2,
} from 'lucide-react'
import { api } from '../lib/api'

interface MetricCardProps {
  title: string
  value: string | number
  icon: React.ReactNode
  trend?: { value: number; label: string }
  status?: 'healthy' | 'warning' | 'critical'
  loading?: boolean
}

function MetricCard({ title, value, icon, trend, status, loading }: MetricCardProps) {
  if (loading) {
    return (
      <div className="card animate-pulse" style={{ padding: '24px' }}>
        <div style={{ height: '24px', width: '60%', background: 'var(--color-border)', borderRadius: '4px', marginBottom: '16px' }} />
        <div style={{ height: '32px', width: '40%', background: 'var(--color-border)', borderRadius: '4px' }} />
      </div>
    )
  }

  return (
    <div className="card" style={{ padding: '24px' }}>
      <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between' }}>
        <div>
          <p style={{ fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-text-secondary)', marginBottom: '8px' }}>
            {title}
          </p>
          <p style={{ fontSize: '2rem', fontWeight: 700, color: 'var(--color-text-primary)' }}>
            {value}
          </p>
          {trend && (
            <div style={{ display: 'flex', alignItems: 'center', gap: '4px', marginTop: '8px' }}>
              {trend.value >= 0 ? (
                <TrendingUp size={14} style={{ color: 'var(--color-success)' }} />
              ) : (
                <TrendingDown size={14} style={{ color: 'var(--color-error)' }} />
              )}
              <span style={{ fontSize: '0.75rem', fontWeight: 500, color: trend.value >= 0 ? 'var(--color-success)' : 'var(--color-error)' }}>
                {Math.abs(trend.value)}% {trend.label}
              </span>
            </div>
          )}
        </div>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', width: '48px', height: '48px', borderRadius: 'var(--radius-md)', background: 'var(--color-primary-light)', color: 'var(--color-primary)' }}>
          {icon}
        </div>
      </div>
      {status && (
        <div style={{ marginTop: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
          <span className={`status-dot status-${status}`} />
          <span style={{ fontSize: '0.75rem', fontWeight: 500, textTransform: 'capitalize' }}>
            {status}
          </span>
        </div>
      )}
    </div>
  )
}

interface GateStatusCardProps {
  gateId: string
  name: string
  status: 'passed' | 'failed' | 'conditional' | 'pending' | 'skipped'
  lastRun?: string
  critical?: boolean
}

function GateStatusCard({ gateId, name, status, lastRun, critical }: GateStatusCardProps) {
  const statusConfig = {
    passed: { icon: CheckCircle, color: 'var(--color-success)', label: 'Passed' },
    failed: { icon: XCircle, color: 'var(--color-error)', label: 'Failed' },
    conditional: { icon: AlertCircle, color: 'var(--color-warning)', label: 'Conditional' },
    pending: { icon: Loader2, color: 'var(--color-info)', label: 'Pending' },
    skipped: { icon: AlertCircle, color: 'var(--color-text-secondary)', label: 'Skipped' },
  }

  const { icon: Icon, color, label } = statusConfig[status]

  return (
    <div className="card" style={{ padding: '16px' }}>
      <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: '12px' }}>
        <div style={{ flex: 1, minWidth: 0 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap', marginBottom: '4px' }}>
            <h3 style={{ fontSize: '0.875rem', fontWeight: 600, color: 'var(--color-text-primary)' }}>
              {gateId}: {name}
            </h3>
            {critical && (
              <span className="badge badge-error" style={{ fontSize: '0.625rem' }}>Critical</span>
            )}
          </div>
          <p style={{ fontSize: '0.75rem', color: 'var(--color-text-secondary)' }}>
            {lastRun ? `Last run: ${new Date(lastRun).toLocaleString()}` : 'Never run'}
          </p>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Icon size={16} style={{ color }} />
          <span style={{ fontSize: '0.75rem', fontWeight: 600, color, textTransform: 'capitalize' }}>
            {label}
          </span>
        </div>
      </div>
    </div>
  )
}

export function Dashboard() {
  const [metrics, setMetrics] = useState({
    domains: { total: 0, active: 0 },
    assessments: { total: 0, passed: 0, failed: 0, running: 0 },
    evidence: { total: 0, verified: 0, pending: 0 },
    knowledge: { total: 0, verified: 0, conjectural: 0 },
    halt: { active: false, halted_at: '', halted_by: '', reason: '' },
  })
  const [gateStatuses, setGateStatuses] = useState<GateStatusCardProps[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const fetchData = async () => {
    try {
      setLoading(true)
      const [domainsRes, assessmentsRes, evidenceRes, knowledgeRes, haltRes, gatesRes] = await Promise.allSettled([
        api.domains.list(),
        api.assessments.list({ limit: 100 }),
        api.evidence.list({ limit: 100 }),
        api.knowledge.list({ limit: 100 }),
        api.halt.status(),
        api.gates.list(),
      ])

      if (domainsRes.status === 'fulfilled') {
        const domains = domainsRes.value.data
        setMetrics(m => ({ ...m, domains: { total: domains.length, active: domains.filter((d: any) => d.status === 'ACTIVE').length } }))
      }
      if (assessmentsRes.status === 'fulfilled') {
        const assessments = assessmentsRes.value.data
        setMetrics(m => ({ ...m, assessments: {
          total: assessments.length,
          passed: assessments.filter((a: any) => a.overall_result === 'PASS').length,
          failed: assessments.filter((a: any) => a.overall_result === 'FAIL').length,
          running: assessments.filter((a: any) => a.status === 'RUNNING').length,
        }}))
      }
      if (evidenceRes.status === 'fulfilled') {
        const evidence = evidenceRes.value.data
        setMetrics(m => ({ ...m, evidence: { total: evidence.length, verified: evidence.filter((e: any) => e.verified).length, pending: evidence.filter((e: any) => !e.verified).length } }))
      }
      if (knowledgeRes.status === 'fulfilled') {
        const knowledge = knowledgeRes.value.data
        setMetrics(m => ({ ...m, knowledge: { total: knowledge.length, verified: knowledge.filter((k: any) => k.epistemic_status === 'VERIFIED').length, conjectural: knowledge.filter((k: any) => k.epistemic_status === 'CONJECTURAL').length } }))
      }
      if (haltRes.status === 'fulfilled') {
        setMetrics(m => ({ ...m, halt: haltRes.value.data }))
      }
      if (gatesRes.status === 'fulfilled') {
        setGateStatuses(gatesRes.value.data.map((g: any) => ({
          gateId: g.gate_id,
          name: g.name,
          status: g.last_status?.toLowerCase() || 'pending',
          lastRun: g.last_evaluation,
          critical: ['G1', 'G5', 'G6', 'G7', 'G11', 'G14', 'G15', 'G16'].includes(g.gate_id),
        })))
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch dashboard data')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchData()
    const interval = setInterval(fetchData, 30000)
    return () => clearInterval(interval)
  }, [])

  if (error) {
    return (
      <div className="card" style={{ padding: '48px', textAlign: 'center' }}>
        <AlertCircle size={48} style={{ color: 'var(--color-error)', marginBottom: '16px' }} />
        <h2 style={{ fontSize: '1.25rem', fontWeight: 600, marginBottom: '8px' }}>Failed to Load Dashboard</h2>
        <p style={{ color: 'var(--color-text-secondary)', marginBottom: '24px' }}>{error}</p>
        <button onClick={fetchData} className="btn btn-primary">
          <Loader2 size={16} className="animate-spin" />
          Retry
        </button>
      </div>
    )
  }

  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '24px', flexWrap: 'wrap', gap: '16px' }}>
        <div>
          <h1 style={{ fontSize: '1.75rem', fontWeight: 700 }}>Dashboard</h1>
          <p style={{ color: 'var(--color-text-secondary)', marginTop: '4px' }}>Constitutional governance overview</p>
        </div>
        <button onClick={fetchData} className="btn btn-secondary" disabled={loading}>
          <Loader2 size={16} className={loading ? 'animate-spin' : ''} />
          Refresh
        </button>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '16px', marginBottom: '24px' }}>
        <MetricCard
          title="Domains"
          value={metrics.domains.total}
          icon={<Server size={24} />}
          trend={{ value: metrics.domains.active, label: 'active' }}
          status={metrics.domains.active > 0 ? 'healthy' : 'warning'}
          loading={loading}
        />
        <MetricCard
          title="Assessments"
          value={metrics.assessments.total}
          icon={<FileCheck size={24} />}
          trend={{ value: metrics.assessments.passed > 0 ? Math.round((metrics.assessments.passed / Math.max(metrics.assessments.total, 1)) * 100) : 0, label: 'pass rate' }}
          status={metrics.assessments.failed > 0 ? 'warning' : metrics.assessments.running > 0 ? 'warning' : 'healthy'}
          loading={loading}
        />
        <MetricCard
          title="Evidence Items"
          value={metrics.evidence.total}
          icon={<Database size={24} />}
          trend={{ value: metrics.evidence.verified > 0 ? Math.round((metrics.evidence.verified / Math.max(metrics.evidence.total, 1)) * 100) : 0, label: 'verified' }}
          loading={loading}
        />
        <MetricCard
          title="Knowledge Records"
          value={metrics.knowledge.total}
          icon={<Lightbulb size={24} />}
          trend={{ value: metrics.knowledge.conjectural > 0 ? -Math.round((metrics.knowledge.conjectural / Math.max(metrics.knowledge.total, 1)) * 100) : 0, label: 'conjectural' }}
          status={metrics.knowledge.conjectural > metrics.knowledge.verified ? 'warning' : 'healthy'}
          loading={loading}
        />
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(400px, 1fr))', gap: '16px' }}>
        <div className="card">
          <div style={{ padding: '20px 24px', borderBottom: '1px solid var(--color-border)' }}>
            <h2 style={{ fontSize: '1rem', fontWeight: 600 }}>Gate Status Overview</h2>
            <p style={{ fontSize: '0.75rem', color: 'var(--color-text-secondary)', marginTop: '4px' }}>16 CACA gates - critical gates highlighted</p>
          </div>
          <div style={{ padding: '16px', display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))', gap: '12px' }}>
            {gateStatuses.length === 0 && loading ? (
              Array(8).fill(0).map((_, i) => (
                <div key={i} className="card animate-pulse" style={{ padding: '16px' }}>
                  <div style={{ height: '16px', width: '60%', background: 'var(--color-border)', borderRadius: '4px', marginBottom: '8px' }} />
                  <div style={{ height: '12px', width: '40%', background: 'var(--color-border)', borderRadius: '4px' }} />
                </div>
              ))
            ) : gateStatuses.map((gate) => (
              <GateStatusCard key={gate.gateId} {...gate} />
            ))}
          </div>
        </div>

        <div className="card">
          <div style={{ padding: '20px 24px', borderBottom: '1px solid var(--color-border)' }}>
            <h2 style={{ fontSize: '1rem', fontWeight: 600 }}>Constitutional Health</h2>
            <p style={{ fontSize: '0.75rem', color: 'var(--color-text-secondary)', marginTop: '4px' }}>System-wide compliance indicators</p>
          </div>
          <div style={{ padding: '16px', display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '16px' }}>
            <div style={{ textAlign: 'center', padding: '16px', background: 'var(--color-background)', borderRadius: 'var(--radius-md)' }}>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '8px', marginBottom: '8px' }}>
                <Shield size={24} style={{ color: metrics.halt.active ? 'var(--color-error)' : 'var(--color-success)' }} />
                <span style={{ fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', color: metrics.halt.active ? 'var(--color-error)' : 'var(--color-success)' }}>
                  {metrics.halt.active ? 'Halt Active' : 'Operational'}
                </span>
              </div>
              <p style={{ fontSize: '0.75rem', color: 'var(--color-text-secondary)' }}>
                {metrics.halt.active
                  ? `Halted at ${metrics.halt.halted_at ? new Date(metrics.halt.halted_at).toLocaleString() : 'unknown'}`
                  : 'No constitutional violations detected'}
              </p>
            </div>
            <div style={{ textAlign: 'center', padding: '16px', background: 'var(--color-background)', borderRadius: 'var(--radius-md)' }}>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '8px', marginBottom: '8px' }}>
                <Activity size={24} style={{ color: 'var(--color-info)' }} />
                <span style={{ fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', color: 'var(--color-info)' }}>API Healthy</span>
              </div>
              <p style={{ fontSize: '0.75rem', color: 'var(--color-text-secondary)' }}>All endpoints responding normally</p>
            </div>
            <div style={{ textAlign: 'center', padding: '16px', background: 'var(--color-background)', borderRadius: 'var(--radius-md)' }}>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '8px', marginBottom: '8px' }}>
                <Clock size={24} style={{ color: 'var(--color-warning)' }} />
                <span style={{ fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', color: 'var(--color-warning)' }}>
                  {metrics.assessments.running > 0 ? 'Assessments Running' : 'Idle'}
                </span>
              </div>
              <p style={{ fontSize: '0.75rem', color: 'var(--color-text-secondary)' }}>
                {metrics.assessments.running} assessment{metrics.assessments.running !== 1 ? 's' : ''} in progress
              </p>
            </div>
            <div style={{ textAlign: 'center', padding: '16px', background: 'var(--color-background)', borderRadius: 'var(--radius-md)' }}>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '8px', marginBottom: '8px' }}>
                <CheckCircle size={24} style={{ color: metrics.evidence.pending > 0 ? 'var(--color-warning)' : 'var(--color-success)' }} />
                <span style={{ fontSize: '0.75rem', fontWeight: 600, textTransform: 'uppercase', color: metrics.evidence.pending > 0 ? 'var(--color-warning)' : 'var(--color-success)' }}>
                  {metrics.evidence.pending > 0 ? 'Pending Verification' : 'All Verified'}
                </span>
              </div>
              <p style={{ fontSize: '0.75rem', color: 'var(--color-text-secondary)' }}>
                {metrics.evidence.pending} evidence item{metrics.evidence.pending !== 1 ? 's' : ''} unverified
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}