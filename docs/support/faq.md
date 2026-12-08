# Frequently Asked Questions

Common questions about UCIES Ω∞ Constitutional Governance Framework.

---

## General

### What is UCIES Ω∞?
UCIES (Universal Constitutional Intelligence Evaluation System) Ω∞ is a constitutional governance framework for intelligence systems. It enforces 36 constitutional laws through a 16-gate assessment pipeline (CACA) with cryptographic evidence, authority-based access control, and constitutional halt mechanisms.

### What does Ω∞ mean?
- **Ω (Omega)**: Finality, completeness — the framework is the final governance layer
- **∞ (Infinity)**: Continuous, eternal — governance never ends, always evaluates

### Who is this for?
Organizations deploying AI/ML systems requiring:
- Regulatory compliance (EU AI Act, GDPR, HIPAA, SOX)
- Auditability and provenance
- Constitutional governance with human oversight
- Cross-domain knowledge isolation

### Is this open source?
**Source-available** with commercial terms. See [Licensing Posture](../governance/adrs/ADR-005-licensing-posture.md).

---

## Constitutional Laws

### How many laws are there?
36 constitutional laws (LAW-001 through LAW-036):
- **15 mechanism-backed**: Enforced by gates (LAW-001–028)
- **21 principle-only**: Governed by review workflow (LAW-029–036)

### Can laws be changed?
Yes, through **constitutional amendment process**:
1. A6 Governance Board proposal (2/3 majority)
2. 14-day public comment period
3. A7 Constitutional Authority ratification
4. Phased rollout behind feature flag

### What happens when a law is violated?
- **Mechanism-backed**: Gate failure → conditional pass or constitutional halt (LAW-030)
- **Principle-only**: Reviewer flags → remediation plan → constitutional review

### What is a constitutional halt?
**Global suspension of all operations** triggered by critical gate failure (LAW-030). Requires A5+ Constitutional Officer to lift (LAW-036). All pods, all domains, all assessments stop immediately.

---

## CACA Gates

### What is CACA?
**Constitutional Assessment & Compliance Audit** — the 16-gate evaluation pipeline.

### What are the 16 gates?

| Gate | Name | Critical? |
|------|------|-----------|
| G1 | Provenance Chain Integrity | Yes |
| G2 | Cross-Domain Consistency | No |
| G3 | Reproducibility | No |
| G4 | Falsifiability | No |
| G5 | Epistemic Integrity | Yes |
| G6 | Minimum Evidence Threshold | Yes |
| G7 | Audit Trail Completeness | Yes |
| G8 | Cross-Domain Coherence | No |
| G9 | Context Preservation | No |
| G10 | Domain/Scope Enforcement | No |
| G11 | Knowledge State Validation | Yes |
| G12 | Uncertainty Quantification | No |
| G13 | Temporal Consistency | No |
| G14 | Evidence Sufficiency | Yes |
| G15 | Governance Compliance | Yes |
| G16 | Constitutional Alignment | Yes |

**Critical gates (8)**: G1, G5, G6, G7, G11, G14, G15, G16 — failure = constitutional halt.

### What assessment types exist?
- **FULL**: All 16 gates (~3 minutes)
- **RAPID**: 8 critical gates only (~30 seconds)
- **TARGETED**: Specific gate subset
- **DOMAIN**: Single domain gates
- **REMEDIATION**: Verification of remediation plan

### Can I skip gates?
**No.** Gate execution is mandatory per assessment type. Conditional pass (LAW-034) allows provisional progression with time-bound remediation, but gate still executes.

---

## Authority Levels (A0–A7)

### What are the authority levels?

| Level | Title | Capabilities |
|-------|-------|--------------|
| A0 | Observer | Read reports only |
| A1 | Contributor | Submit evidence, trigger assessments |
| A2 | Analyst | Execute assessments, write evidence packages |
| A3 | Reviewer | Approve/conditional pass/remediate |
| A4 | Lead Reviewer | **Recommend constitutional decisions** (ceiling) |
| A5 | Constitutional Officer | Lift halts, approve remediation, legal holds |
| A6 | Governance Board | Policy changes, law amendments |
| A7 | Constitutional Authority | Final arbiter, emergency powers |

### Why is A4 the recommendation ceiling?
**LAW-027**: No authority below A5 may make binding constitutional decisions. A4 can *recommend* but not *decide*. This ensures constitutional decisions require explicit constitutional authority.

### How do I get authority?
Authority is assigned in the **Identity Registry (MEM-D)** by A5+ Constitutional Officers. Request via your organization's governance process.

---

## Memory Classes (MEM-W/E/K/M/D/P/U)

### Why seven separate databases?
Each memory class has different:
- **Retention** (session → permanent)
- **Encryption** (independent keys)
- **Access pattern** (append-only vs read-heavy)
- **Compliance** (different regulations)

Physical isolation = constitutional guarantee (LAW-016, LAW-031, LAW-035).

### What is MEM-W (Working)?
Ephemeral session data. Cleared on session end. No retention.

### What is MEM-D (Decisions)?
**Permanent** storage for:
- Governance decisions
- Review records
- Remediation plans
- Identity registry
- Legal holds
- Constitutional halt log

Never purged. Highest encryption.

### How does retention work?
Automated **Kubernetes CronJobs** per memory class:
- Daily scan of file age
- Checks MEM-D `legal_holds` table before deletion
- Logs every deletion to MEM-P (processes)
- A5+ can create/remove legal holds

---

## Evidence Packages

### What is an evidence package?
Cryptographically signed (COSE_Sign1/Ed25519), immutable artifact containing:
- All gate evaluation results
- Evidence references (content-addressed: blake3-256)
- Assessment metadata
- Governance decision
- Review records
- Constitutional halt status

### Can I verify offline?
**Yes.** Verification requires only:
1. Public key (distributed out-of-band)
2. COSE_Sign1 structure
3. CBOR payload

No service dependency. Valid for 10+ years.

### What if signing key is compromised?
1. A5+ triggers **emergency key rotation** (<4 hours)
2. All packages re-signed with new key
3. Old key added to revocation list
4. Audit log records rotation with authority

---

## Cross-Domain

### What is cross-domain contamination?
Knowledge from one domain improperly influencing another without provenance-gated transfer. Violates **LAW-016**.

### How do I transfer knowledge between domains?
1. **Request transfer** via API (A2+)
2. **G2/G8 gates run** automatically (consistency + coherence)
3. **A3+ approves** execution
4. **Transfer executes** with full provenance chain
5. **Recorded** in both domains' MEM-U

### Can domains share a database?
**No.** Each domain has isolated MEM-U (separate SQLite file, separate PVC). Physical isolation is constitutional requirement.

---

## Deployment

### What are the requirements?
- **Kubernetes** 1.28+
- **Persistent Volumes** (7 per deployment, one per memory class)
- **Prometheus Operator** (for ServiceMonitor, PrometheusRule)
- **Grafana** (for dashboards)
- **OTEL Collector** (for traces)
- **Cert-manager** (for mTLS)
- **SealedSecrets/Vault** (for encryption keys)

### Can I run without Kubernetes?
**Development only**: Docker Compose (`docker-compose.yml`) for local development.
**Production requires Kubernetes** for constitutional guarantees (network policies, RBAC, admission policies).

### How do I configure for production?
Set all required environment variables (see [Environment Variables](../reference/environment-variables.md)):
- Database encryption keys (7 keys, base64-32bytes)
- Signing keys (Ed25519, base64)
- Identity encryption key
- OTEL endpoint
- All `UCIES_*` vars

### What about secrets management?
**Never commit secrets.** Use:
- **Kubernetes Secrets** (sealed via SealedSecrets)
- **HashiCorp Vault** (recommended)
- **AWS Secrets Manager / GCP Secret Manager**

---

## Operations

### How do I know if constitutional halt is active?
```bash
# CLI
ucies halt status

# API
GET /api/v1/constitutional-halt

# Prometheus
ucies_constitutional_halt_active == 1
```

### How do I lift a constitutional halt?
**A5+ only:**
```bash
# CLI
ucies halt lift --reason "Root cause resolved, remediation verified" --authority A5

# API
POST /api/v1/constitutional-halt/lift
```

### How do I check gate results?
```bash
# CLI
ucies assessment get <assessment-id> --gates

# API
GET /api/v1/assessments/<assessment-id>/gates
```

### How do I trigger an assessment?
```bash
# CLI
ucies assessment trigger --type FULL --domain my-domain --evidence ./evidence/

# API
POST /api/v1/assessments
```

### How do I view review queue?
```bash
# CLI
ucies review queue --status PENDING

# API
GET /api/v1/reviews?status=PENDING
```

---

## Troubleshooting

### Assessment stuck in RUNNING
1. Check pod logs: `kubectl logs -n ucies -l app.kubernetes.io/component=api`
2. Check gate engine metrics: `ucies_gate_evaluations_total`
3. Check for constitutional halt: `ucies halt status`
4. If gate timeout: increase `UCIES_GATE_TIMEOUT_Gx` env vars

### High API latency
1. Check database size: `ucies_database_size_bytes`
2. Check WAL mode: `PRAGMA journal_mode=WAL` on all DBs
3. Check PVC latency: `kubelet_volume_stats_available_bytes`
4. Consider read replicas (future feature)

### Review backlog growing
1. Check reviewer capacity: `ucies_reviewers_total{available="true"}`
2. Check reviewer authority distribution
3. Escalate to A4 for reassignment
4. Consider adding reviewers

### Database encryption errors
1. Verify all 7 encryption keys set correctly
2. Check key format: base64, 32 bytes decoded
3. Verify SQLCipher compiled in Python package
4. Check PVC permissions (uid/gid 1000)

---

## Development

### How do I run tests?
```bash
# All tests
pytest -xvs --cov=src/ucies --cov-report=term-missing

# Specific module
pytest -xvs tests/unit/test_gate_engine.py

# With coverage report
pytest --cov=src/ucies --cov-report=html
```

### How do I add a new gate?
1. Implement `Gate` protocol in `src/ucies/assessment/gates/`
2. Register in `registry/gates.yaml`
3. Add law mapping
4. Add tests (unit + integration)
5. Update documentation
6. Requires A6 approval (constitutional change)

### How do I run locally?
```bash
# Docker Compose (full stack)
docker-compose up -d

# SDK only
pip install -e ".[dev]"
python -m ucies.cli --help
```

### Code style?
- **Black**: 88 char line length
- **Ruff**: Linting
- **mypy**: Strict mode
- **Conventional commits**: Required
- **Pre-commit**: Enforced

---

## Security

### How is data encrypted?
- **At rest**: AES-256-GCM (SQLCipher) per memory class
- **In transit**: mTLS 1.3 (all service-to-service)
- **Evidence packages**: Ed25519 signatures (COSE_Sign1)

### How do I rotate keys?
```bash
# Database keys (annual)
ucies key rotate --class evidence --new-key <base64>

# Signing keys (biennial)
ucies key rotate --signing --new-private <base64> --new-public <base64>

# TLS certs (automated via cert-manager, 90 days)
```

### Where do I report vulnerabilities?
**security@echelonx-ventures.com** — Do not open public issues.

---

## Support

### Where do I get help?
- **Documentation**: This site
- **Slack**: #ucies-support (L1/L2)
- **Email**: support@echelonx-ventures.com
- **GitHub**: Issues for bugs/features

### What are support hours?
- **L1/L2**: Business hours (UTC)
- **L3/L4**: 24/7 on-call rotation
- **L5/L6**: Business hours + emergency

### Is there an SLA?
See [SLO/SLA Definitions](slo-sla.md) for details.

---

## Related Resources
- [Architecture Overview](../architecture/overview.md)
- [Getting Started: Quickstart](../getting-started/quickstart.md)
- [API Reference](../reference/api-reference.md)
- [Runbooks](../operations/runbooks/)
- [ADRs](../governance/adrs/)