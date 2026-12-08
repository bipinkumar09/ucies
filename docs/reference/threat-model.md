# Threat Model

STRIDE threat model for UCIES Ω∞ Constitutional Governance Framework.

---

## System Overview

UCIES is a constitutional governance framework with:
- **API Layer**: FastAPI REST/gRPC with authority enforcement
- **Assessment Pipeline**: 16-gate CACA orchestrator
- **Storage**: 7 SQLite databases (MEM-W/E/K/M/D/P/U) with encryption
- **Governance**: Constitutional halt, review workflow, remediation
- **Observability**: OTEL, Prometheus, Grafana
- **Deployment**: Kubernetes with network policies, RBAC, mTLS

---

## Trust Boundaries

```
┌─────────────────────────────────────────────────────────────┐
│                    EXTERNAL ACTORS                          │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │  User    │  │  Admin   │  │ Auditor  │  │ Attacker │   │
│  │ (A0-A2)  │  │ (A3-A7)  │  │  (A0)    │  │ (Network)│   │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬─────┘   │
└───────┼─────────────┼─────────────┼─────────────┼──────────┘
        │             │             │             │
        ▼             ▼             ▼             ▼
┌─────────────────────────────────────────────────────────────┐
│                    API GATEWAY (mTLS)                       │
│         Rate Limit │ AuthN │ AuthZ │ Audit Log              │
└───────┬─────────────┬─────────────┬─────────────┬──────────┘
        │             │             │             │
        ▼             ▼             ▼             ▼
┌─────────────────────────────────────────────────────────────┐
│                  GOVERNED INTERFACE LAYER                   │
│  ┌────────────┐ ┌────────────┐ ┌────────────┐              │
│  │  Evidence  │ │ Assessment │ │  Review    │              │
│  │  Ingestion │ │ Pipeline   │ │ Workflow   │              │
│  └─────┬──────┘ └─────┬──────┘ └─────┬──────┘              │
└────────┼──────────────┼──────────────┼─────────────────────┘
         │              │              │
         ▼              ▼              ▼
┌─────────────────────────────────────────────────────────────┐
│                      STORAGE LAYER                          │
│  ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐   │
│  │ MEM-E  │ │ MEM-K  │ │ MEM-D  │ │ MEM-M  │ │ MEM-P  │   │
│  │Evidence│ │Knowledge│ │Decisions│ │ Models │ │Processes│  │
│  └────────┘ └────────┘ └────────┘ └────────┘ └────────┘   │
│  ┌────────┐ ┌────────┐                                    │
│  │ MEM-U  │ │ MEM-W  │                                    │
│  │ Domain │ │ Working│                                    │
│  └────────┘ └────────┘                                    │
└─────────────────────────────────────────────────────────────┘
```

---

## STRIDE Analysis

### Spoofing

| Threat | Target | Likelihood | Impact | Mitigation |
|--------|--------|------------|--------|------------|
| API key theft | Authentication | Medium | High | mTLS, short-lived tokens, rotation |
| Identity impersonation | Identity Registry (MEM-D) | Low | Critical | Ed25519 signing, A5+ for registry writes |
| Pod identity spoofing | K8s ServiceAccount | Low | High | SPIFFE/SPIRE, mTLS |
| Evidence package forgery | Evidence verification | Low | Critical | COSE_Sign1/Ed25519, key rotation |

### Tampering

| Threat | Target | Likelihood | Impact | Mitigation |
|--------|--------|------------|--------|------------|
| Evidence modification | MEM-E (SQLite) | Low | Critical | Append-only, WAL, Merkle tree, encryption |
| Gate result alteration | Assessment pipeline | Low | Critical | In-memory computation, signed packages |
| Constitutional halt bypass | Halt flag in MEM-D | Low | Critical | A5+ required, K8s admission policy |
| Database encryption key theft | K8s Secrets/Vault | Low | Critical | SealedSecrets, Vault, key rotation |
| Audit log deletion | MEM-P | Low | Critical | Append-only, immutable, A5+ for legal hold |
| Configuration tampering | ConfigMap | Low | High | GitOps, read-only ConfigMap |

### Repudiation

| Threat | Target | Likelihood | Impact | Mitigation |
|--------|--------|------------|--------|------------|
| Deny assessment trigger | API audit log | Low | Medium | Signed audit entries, immutable logs |
| Deny review decision | Review records (MEM-D) | Low | High | COSE-signed review records |
| Deny constitutional halt lift | Halt lift record (MEM-D) | Low | Critical | A5+ signature, immutable log |
| Deny evidence submission | Evidence package | Low | High | Submitter signature in package |

### Information Disclosure

| Threat | Target | Likelihood | Impact | Mitigation |
|--------|--------|------------|--------|------------|
| Evidence data leak | MEM-E PVC | Medium | High | Encryption at rest, network policies |
| Knowledge cross-domain leak | MEM-U isolation | Low | High | Physical DB separation, G2/G8 gates |
| Identity registry exposure | MEM-D | Low | Critical | Encryption, A5+ access only |
| Metrics/trace data leak | Prometheus/Grafana | Low | Medium | RBAC, network policies |
| Configuration secrets | ConfigMap/Secrets | Low | High | SealedSecrets, Vault, no secrets in ConfigMap |

### Denial of Service

| Threat | Target | Likelihood | Impact | Mitigation |
|--------|--------|------------|--------|------------|
| Assessment flood | API / Pipeline | Medium | High | Rate limiting, max concurrent assessments |
| Database lock contention | SQLite WAL | Medium | Medium | Connection pooling, read replicas (future) |
| PVC exhaustion | Storage | Low | High | Disk alerts, retention enforcement, quotas |
| Constitutional halt abuse | Halt trigger | Low | Critical | A5+ only, audit, rate alert |
| K8s resource exhaustion | Pods/Nodes | Low | High | Resource limits, HPA, PDB, quotas |

### Elevation of Privilege

| Threat | Target | Likelihood | Impact | Mitigation |
|--------|--------|------------|--------|------------|
| Authority bypass | API authorization | Low | Critical | Service-layer validators, A4 ceiling |
| A4→A5 escalation | Review workflow | Low | Critical | Explicit A5+ check for constitutional actions |
| Pod privilege escalation | Container runtime | Low | High | Non-root, seccomp, drop capabilities |
| RBAC misconfiguration | K8s RBAC | Low | High | Least privilege, audit, PodSecurity Standards |
| Legal hold bypass | Retention engine | Low | High | MEM-D check before deletion, A5+ for holds |

---

## Attack Trees

### Constitutional Halt Bypass
```
Constitutional Halt Bypass
├── Spoof A5 identity
│   ├── Steal A5 credentials
│   ├── Compromise identity registry (MEM-D)
│   └── MITM mTLS
├── Direct MEM-D write
│   ├── Compromise PVC
│   ├── SQL injection in retention engine
│   └── Backup/restore tampering
├── K8s admission policy bypass
│   ├── Compromise admission controller
│   ├── Create pods in different namespace
│   └── Mutating webhook bypass
└── Application logic bug
    ├── Race condition in halt check
    ├── Cache staleness
    └── Fail-open on error
```

### Evidence Tampering
```
Evidence Tampering
├── Modify SQLite file directly
│   ├── Compromise PVC mount
│   ├── Exploit backup process
│   └── Compromise node
├── Forge evidence package
│   ├── Steal signing key
│   ├── Break Ed25519
│   └── Replay attack
├── Modify in-flight
│   ├── MITM assessment pipeline
│   ├── Compromise gate engine
│   └── Memory injection
└── Merkle tree collision
    ├── Break BLAKE3
    └── Preimage attack
```

---

## Security Controls Matrix

| Control | Spoofing | Tampering | Repudiation | Info Disc. | DoS | Elev. Priv. |
|---------|----------|-----------|-------------|------------|-----|-------------|
| mTLS 1.3 | ✓ | ✓ | | ✓ | | |
| Ed25519 Signatures | ✓ | ✓ | ✓ | | | |
| AES-256-GCM Encryption | | ✓ | | ✓ | | |
| Append-only WAL | | ✓ | ✓ | | | |
| Merkle Tree Integrity | | ✓ | ✓ | | | |
| Authority Enforcement (A0-A7) | ✓ | | ✓ | | | ✓ |
| Constitutional Halt (LAW-030) | | ✓ | | | ✓ | ✓ |
| Network Policies | | | | ✓ | ✓ | |
| RBAC / PodSecurity | ✓ | | | | ✓ | ✓ |
| Rate Limiting | | | | | ✓ | |
| SealedSecrets / Vault | ✓ | ✓ | | ✓ | | |
| Audit Logging (LAW-011/012) | | ✓ | ✓ | | | |
| Legal Hold Override | | ✓ | | | | ✓ |
| Key Rotation | ✓ | ✓ | | ✓ | | |

---

## Residual Risks

| Risk | Likelihood | Impact | Acceptance | Monitoring |
|------|------------|--------|------------|------------|
| SQLite zero-day | Low | High | Accepted | CVE scanning, updates |
| BLAKE3 collision | Negligible | Critical | Accepted | Cryptographic review |
| Ed25519 break | Negligible | Critical | Accepted | Post-quantum roadmap |
| Insider threat (A5+) | Low | Critical | Mitigated | Dual-control, audit |
| Supply chain attack | Medium | High | Mitigated | SBOM, signed images |
| K8s zero-day | Low | High | Accepted | Cluster updates, PSAs |

---

## Incident Response Integration

See [Security Incident Runbook](../governance/security.md#incident-response) and [Constitutional Halt Runbook](../operations/runbooks/constitutional-halt.md).

---

## References
- [Security Policy](../governance/security.md)
- [Architecture Overview](../architecture/overview.md)
- [ADR-007: Constitutional Halt](../governance/adrs/ADR-007-constitutional-halt.md)
- [ADR-009: Authority Enforcement](../governance/adrs/ADR-009-authority-enforcement.md)
- [ADR-013: Retention Enforcement](../governance/adrs/ADR-013-retention-enforcement.md)