# Architecture Overview

System architecture for UCIES Ω∞ Constitutional Governance Framework.

## High-Level Architecture

```mermaid
graph TB
    subgraph "Clients"
        CLI[CLI Interface]
        SDK[Python SDK]
        REST[REST API]
    end

    subgraph "Governed Interface Layer"
        GW[API Gateway]
        AUTH[Auth Middleware]
        HALT[Constitutional Halt Middleware]
        ID[Caller Identity Middleware]
    end

    subgraph "Core Services"
        ORCH[Assessment Orchestrator]
        ENGINE[Gate Evaluation Engine]
        PKG[Evidence Package Builder]
        XDOM[Cross-Domain Validator]
        RPT[Report Generator]
        WF[Reviewer Workflow]
        CP[Conditional Pass Handler]
        REM[Remediation Engine]
    end

    subgraph "Enforcement Engine"
        ENF[Law Enforcement]
        GATES[16 CACA Gates]
        LAWS[36 Constitutional Laws]
    end

    subgraph "Memory Layer (7 Classes)"
        MEMW[(MEM-W Working)]
        MEME[(MEM-E Evidence)]
        MEMK[(MEM-K Knowledge)]
        MEMM[(MEM-M Models)]
        MEMD[(MEM-D Decisions)]
        MEMP[(MEM-P Processes)]
        MEMU[(MEM-U Domain)]
    end

    subgraph "Observability"
        MET[Prometheus Metrics]
        LOG[Structured Logging]
        TRC[OpenTelemetry Tracing]
        ALT[Alerting Rules]
    end

    CLI --> GW
    SDK --> GW
    REST --> GW
    GW --> AUTH
    GW --> HALT
    GW --> ID
    AUTH --> ORCH
    HALT --> ORCH
    ID --> ORCH
    ORCH --> ENGINE
    ORCH --> PKG
    ORCH --> XDOM
    ORCH --> RPT
    ORCH --> WF
    ORCH --> CP
    ORCH --> REM
    ENGINE --> GATES
    GATES --> LAWS
    ENGINE --> ENF
    PKG --> MEME
    XDOM --> MEMK
    XDOM --> MEMU
    WF --> MEMD
    CP --> MEMD
    REM --> MEME
    REM --> MEMK
    ORCH --> MET
    ORCH --> LOG
    ORCH --> TRC
    MET --> ALT
```

## Component Responsibilities

### Governed Interface Layer
Every entry point (CLI, SDK, REST) passes through:
1. **Caller Identity** - `X-Caller-Identity` header required (LAW-024)
2. **Constitutional Halt Check** - Blocks all ops if halt active (LAW-030)
3. **Authority Validation** - A0-A7 level enforcement (LAW-033)

### Assessment Pipeline (Phase 6)
| Module | Responsibility |
|--------|----------------|
| `orchestrator.py` | Coordinates assessment flow, constitutional halt integration |
| `engine.py` | Evaluates all 16 gates with law mapping |
| `package.py` | Builds evidence packages with provenance |
| `cross_domain.py` | Validates G2/G8/G9 cross-domain consistency |
| `report.py` | Generates multi-format reports (JSON/MD/HTML/YAML/TEXT) |
| `workflow.py` | A5+ reviewer assignment, decisions, escalation |
| `conditional.py` | Conditional passes with conditions/evidence/waivers |
| `remediation.py` | Plan generation, approval, verification, tracking |

### Enforcement Engine (Phase 4)
| Law | Description | Gate |
|-----|-------------|------|
| LAW-001 | Sovereign purpose | G1, G16 |
| LAW-002 | Identity continuity | G1, G16 |
| LAW-003/004 | Epistemic status (14 statuses) | G5 |
| LAW-006 | Evidence integrity | G1, G14 |
| LAW-010 | Context independence | G2, G10 |
| LAW-014 | Knowledge state (13 states) | G11 |
| LAW-015 | Supersession links | G10 |
| LAW-016 | Contamination check | G11 |
| LAW-019 | No false completeness | G5 |
| LAW-020 | Reproducibility | G3 |
| LAW-024 | Accountability | All |
| LAW-030 | Constitutional halt | G15 |
| LAW-033 | Canonical uniqueness | G5 |
| LAW-034 | Responsibility separation | G7 |
| LAW-036 | Assessment supremacy | G15 |

### Memory Layer (7 Classes)

| Class | Purpose | Store | Key Features |
|-------|---------|-------|--------------|
| **MEM-W** | Working memory | `WorkingMemoryStore` | Session-scoped, prefix clear |
| **MEM-E** | Evidence | `EvidenceMemoryStore` | Append-only, tombstones, integrity hash |
| **MEM-K** | Knowledge | `KnowledgeMemoryStore` | 13-state machine, legal transitions |
| **MEM-M** | Models | `ModelMemoryStore` | Versioned, supersession chain |
| **MEM-D** | Decisions | `DecisionMemoryStore` | Audit append-only, A4 ceiling |
| **MEM-P** | Processes | `ProcessMemoryStore` | Step DAG, execution tracking |
| **MEM-U** | Domain | `DomainMemoryStore` | External mirror, refresh |

**Isolation Guarantee (LAW-034)**: No cross-class operations at storage layer.

### Observability Stack (Phase 8)

| Component | Technology | Purpose |
|-----------|------------|---------|
| Metrics | Prometheus | 30+ custom metrics |
| Logging | Structured JSON | Audit trail compatible |
| Tracing | OpenTelemetry | Distributed tracing |
| Dashboards | Grafana | 2 dashboards |
| Alerting | PrometheusRule | 21 rules (3 P1) |

## Data Flow

### Assessment Request Flow

```
1. Client Request (REST/CLI/SDK)
    ↓
2. Governed Interface
   - Caller Identity validation
   - Constitutional halt check
   - Authority level check
    ↓
3. Assessment Orchestrator
   - Create AssessmentContext
   - Initialize EvidencePackageBuilder
    ↓
4. Gate Evaluation Engine (Parallel)
   - G1: Provenance Chain → LAW-001,002,003
   - G2: Cross-Domain Consistency → LAW-004,005
   - G3: Reproducibility → LAW-006,007
   - G4: Falsifiability → LAW-008,009
   - G5: Epistemic Integrity → LAW-010,011
   - G6: Minimum Evidence → LAW-012,013
   - G7: Audit Trail → LAW-014,015
   - G8: Cross-Domain Coherence → LAW-016,017
   - G9: Context Preservation → LAW-018,019
   - G10: Domain/Scope Enforcement → LAW-020,021
   - G11: Knowledge State → LAW-022,023
   - G12: Uncertainty Quantification → LAW-024,025
   - G13: Temporal Consistency → LAW-026,027
   - G14: Evidence Sufficiency → LAW-028,029
   - G15: Governance Compliance → LAW-030,031
   - G16: Constitutional Alignment → LAW-032,033
    ↓
5. Results Aggregation
   - Overall pass/fail
   - Constitutional halt check
   - Review requirement
    ↓
6. Post-Assessment
   - Evidence package creation
   - Report generation
   - Review workflow (if needed)
   - Conditional pass (if applicable)
   - Remediation plan (if failed)
```

### Constitutional Halt Flow

```
Critical Gate Failure (G1, G5, G6, G7, G11, G14, G15, G16)
    ↓
LAW-030 Triggered
    ↓
Global Halt Activated
    ↓
All Operations Blocked (503)
    ↓
A5+ Review Required (LAW-036)
    ↓
Review Decision:
  - APPROVE → Halt lifted, operations resume
  - CONDITIONAL_PASS → Remediation plan created
  - REJECT → Halt permanent, items quarantined
  - ESCALATE → A6/A7 review
```

## Deployment Architecture

### Kubernetes (Production)

```mermaid
graph TB
    subgraph "Ingress"
        ING[NGINX Ingress]
    end

    subgraph "UCIES Namespace"
        SVC[Service: ucies-api]
        DEP[Deployment: ucies-api x3]
        HPA[HPA: 3-20 replicas]
        PDB[PDB: minAvailable=1]
    end

    subgraph "Storage (7 PVCs)"
        PVC_E[(evidence)]
        PVC_K[(knowledge)]
        PVC_D[(decisions)]
        PVC_M[(models)]
        PVC_P[(processes)]
        PVC_U[(domain)]
        PVC_W[(working)]
    end

    subgraph "Observability"
        SM[ServiceMonitor]
        PR[PrometheusRule]
        GD[Grafana Dashboards]
    end

    subgraph "Security"
        NP[NetworkPolicy]
        RBAC[RBAC]
        PSP[PodSecurityPolicy]
    end

    ING --> SVC
    SVC --> DEP
    DEP --> HPA
    DEP --> PDB
    DEP --> PVC_E
    DEP --> PVC_K
    DEP --> PVC_D
    DEP --> PVC_M
    DEP --> PVC_P
    DEP --> PVC_U
    DEP --> PVC_W
    SVC --> SM
    PR --> SM
    GD --> SM
    DEP --> NP
    DEP --> RBAC
    DEP --> PSP
```

## Security Boundaries

| Boundary | Enforcement |
|----------|-------------|
| Network | NetworkPolicy (ingress/egress) |
| Runtime | Non-root, read-only FS, dropped caps |
| RBAC | ServiceAccount, Roles, ClusterRoles |
| Pod Security | PSP: privileged=false, no escalation |
| Data | PVC per memory class (LAW-034) |
| API | Caller identity, authority levels |

## Scaling Considerations

| Component | Scaling Strategy |
|-----------|-----------------|
| API Pods | HPA: CPU 70%, Memory 80%, Gate eval rate |
| SQLite | Vertical (PVC resize) → PostgreSQL migration planned |
| Metrics | Prometheus federation |
| Logs | Loki/Grafana Loki |
| Traces | Tempo/Jaeger |

---

## Next Steps

- [Constitutional Laws](laws.md) - All 36 laws detailed
- [CACA Gates](gates.md) - All 16 gates with law mappings
- [Memory Classes](memory-classes.md) - 7 classes deep dive
- [Authority Levels](authority.md) - A0-A7 hierarchy
