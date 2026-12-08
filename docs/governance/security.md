# Security Policy

Security governance for UCIES Ω∞ Constitutional Governance Framework.

---

## Reporting Security Vulnerabilities

**Do not open public issues for security vulnerabilities.**

Report via:
- **Email**: security@echelonx-ventures.com
- **PGP**: [Security Team Key](https://keys.openpgp.org/vks/v1/by-fingerprint/...)
- **GitHub Security Advisories**: Private vulnerability reporting

### Response SLA
| Severity | Acknowledgment | Assessment | Fix Target |
|----------|---------------|------------|------------|
| Critical (CVSS ≥9.0) | 1 hour | 4 hours | 24 hours |
| High (CVSS 7.0–8.9) | 4 hours | 24 hours | 72 hours |
| Medium (CVSS 4.0–6.9) | 24 hours | 72 hours | 14 days |
| Low (CVSS <4.0) | 72 hours | 14 days | 30 days |

---

## Constitutional Security Laws

### LAW-029: Security by Design
All components must be designed with security as a primary requirement, not an afterthought.

### LAW-030: Constitutional Halt
Critical security failures trigger immediate global suspension (see [Constitutional Halt Runbook](../operations/runbooks/constitutional-halt.md)).

### LAW-031: Encryption at Rest
All MEM-* databases encrypted with per-class keys (AES-256-GCM).

### LAW-032: Encryption in Transit
All inter-service communication mutual TLS 1.3.

### LAW-033: Identity & Attestation
All actors cryptographically identified; actions signed and auditable.

### LAW-034: Conditional Pass Security
Security-related gates cannot receive conditional pass; only PASS/FAIL.

---

## Threat Model

See [Threat Model](../reference/threat-model.md) for complete STRIDE analysis.

### Key Threats
| Threat | Mitigation |
|--------|------------|
| Evidence tampering | Append-only stores, cryptographic chaining, LAW-001/002 |
| Privilege escalation | Authority enforcement (A0–A7), LAW-025/026 |
| Data exfiltration | Encryption at rest/transit, network policies |
| Supply chain | SBOM, signed images, reproducible builds |
| Insider threat | Audit trails, LAW-011/012, constitutional review |

---

## Secure Configuration

### Required in Production
```yaml
# All secrets via Kubernetes Secrets / Vault
UCIES_DB_ENCRYPTION_KEY_EVIDENCE: <base64-32bytes>
UCIES_DB_ENCRYPTION_KEY_KNOWLEDGE: <base64-32bytes>
UCIES_DB_ENCRYPTION_KEY_DECISIONS: <base64-32bytes>
UCIES_DB_ENCRYPTION_KEY_MODELS: <base64-32bytes>
UCIES_DB_ENCRYPTION_KEY_PROCESSES: <base64-32bytes>
UCIES_DB_ENCRYPTION_KEY_DOMAIN: <base64-32bytes>
UCIES_DB_ENCRYPTION_KEY_WORKING: <base64-32bytes>
UCIES_SIGNING_PRIVATE_KEY: <base64-ed25519>
UCIES_SIGNING_PUBLIC_KEY: <base64-ed25519>
UCIES_IDENTITY_ENCRYPTION_KEY: <base64-32bytes>
```

### Network Policies
- Ingress: Only from authorized namespaces
- Egress: Only to OTEL collector, databases, allowed APIs
- mTLS: Required for all service-to-service

### RBAC
- Service accounts scoped to minimum permissions
- No cluster-admin bindings
- Authority levels enforced at API layer

---

## Cryptographic Standards

| Purpose | Algorithm | Key Size |
|---------|-----------|----------|
| Database encryption | AES-256-GCM | 256-bit |
| Evidence signing | Ed25519 | 256-bit |
| TLS | TLS 1.3 | X25519 + AES-GCM |
| Key derivation | HKDF-SHA256 | 256-bit |
| Password hashing | Argon2id | — |

### Key Rotation
- Database keys: Annual (coordinated with retention)
- Signing keys: Every 2 years
- TLS certs: 90 days (automated via cert-manager)
- Emergency rotation: <4 hours (A5+ authority)

---

## Vulnerability Management

### Scanning
| Tool | Frequency | Scope |
|------|-----------|-------|
| Trivy | Every build | Container images |
| Bandit | Every PR | Python code |
| pip-audit | Daily | Dependencies |
| OWASP ZAP | Weekly | API endpoints |
| CodeQL | Every PR | Source analysis |

### Patch Process
1. **CVE identified** → Security team triage (4h)
2. **Fix developed** → Branch `security/CVE-XXXX-XXXX`
3. **Testing** → Full CI + security regression suite
4. **A5+ review** → Constitutional security review
5. **Release** → Patch version, immediate deploy
6. **Disclosure** → Coordinated (7 days post-fix)

---

## Incident Response

### Phases
1. **Detection** — Alerting, monitoring, reports
2. **Triage** — A5+ assesses severity, constitutional impact
3. **Containment** — Constitutional halt if critical (LAW-030)
4. **Eradication** — Root cause removal, patch deployment
5. **Recovery** — Service restoration, verification
6. **Postmortem** — Blameless, within 5 days, A6 review

### Constitutional Halt Trigger
Automatic on:
- Critical gate failure rate >0.05/s (G1,G5,G6,G7,G11,G14,G15,G16)
- Database integrity violation detected
- Unauthorized identity registry modification
- Evidence chain break detected

Manual by A5+:
- Suspected systemic compromise
- Legal/regulatory order

---

## Compliance

| Standard | Status | Evidence |
|----------|--------|----------|
| SOC 2 Type II | In progress | Audit logs, access controls |
| ISO 27001 | Planned | ISMS documentation |
| GDPR | Compliant | Data subject rights, DPIA |
| NIST CSF | Aligned | Identify, Protect, Detect, Respond, Recover |

---

## Security Contacts

| Role | Contact | Authority |
|------|---------|-----------|
| Security Team | security@echelonx-ventures.com | A5 |
| CISO | ciso@echelonx-ventures.com | A6 |
| Constitutional Authority | constitutional@echelonx-ventures.com | A7 |

---

## Responsible Disclosure

We commit to:
- No legal action against good-faith researchers
- Public acknowledgment (with permission)
- Coordinated disclosure timeline
- Hall of Fame recognition

Out of scope:
- Social engineering
- Physical security
- DoS testing (without prior agreement)
- Third-party services