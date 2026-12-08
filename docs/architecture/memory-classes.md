# Memory Classes Reference

The 7 Memory Classes (MEM-*) of UCIES Ω∞ Constitutional Governance Framework.

## Overview

| Class | Name | Store | Purpose | Retention | PVC |
|-------|------|-------|---------|-----------|-----|
| **MEM-W** | Working | `WorkingMemoryStore` | Session-scoped transient data | Session | `ucies-data-working` |
| **MEM-E** | Evidence | `EvidenceMemoryStore` | Immutable evidence with integrity | 7 years | `ucies-data-evidence` |
| **MEM-K** | Knowledge | `KnowledgeMemoryStore` | Validated knowledge (13 states) | 10 years | `ucies-data-knowledge` |
| **MEM-M** | Models | `ModelMemoryStore` | Versioned models with supersession | 5 years | `ucies-data-models` |
| **MEM-D** | Decisions | `DecisionMemoryStore` | Audit trail, reviews, decisions | Permanent | `ucies-data-decisions` |
| **MEM-P** | Processes | `ProcessMemoryStore` | Process definitions, executions | 3 years | `ucies-data-processes` |
| **MEM-U** | Domain | `DomainMemoryStore` | External domain knowledge mirror | 1 year | `ucies-data-domain` |

---

## Isolation Guarantee (LAW-034)

**The 7 memory classes are physically and logically isolated:**

1. **Separate SQLite databases** — Each class has its own `.db` file
2. **Separate Kubernetes PVCs** — Each class mounts a dedicated persistent volume
3. **No cross-class transactions** — Storage layer prevents joins across classes
4. **Separate store classes** — Each has distinct Python class with class-specific API
5. **Domain import gates** — MEM-U → MEM-K requires G8/G9 validation

```
┌─────────────────────────────────────────────────────────────────┐
│                    Memory Layer Architecture                    │
├─────────────┬─────────────┬─────────────┬─────────────┬────────┤
│   MEM-W     │   MEM-E     │   MEM-K     │   MEM-M     │ MEM-D  │
│  Working    │  Evidence   │  Knowledge  │  Models     │Decisions│
│  (session)  │ (append-only│ (13 states) │ (versioned) │(audit) │
│             │  +hash)     │             │             │        │
├─────────────┼─────────────┼─────────────┼─────────────┼────────┤
│   MEM-P     │   MEM-U     │             │             │        │
│  Processes  │  Domain     │             │             │        │
│  (DAG)      │  (mirror)   │             │             │        │
└─────────────┴─────────────┴─────────────┴─────────────┴────────┘
        │           │           │           │           │
        ▼           ▼           ▼           ▼           ▼
   PVC:working  PVC:evidence PVC:knowledge PVC:models PVC:decisions
                                                             PVC:processes
                                                             PVC:domain
```

---

## MEM-W: Working Memory

**Store**: `WorkingMemoryStore` (`src/ucies/memory/working.py`)  
**Database**: `working.db`  
**PVC**: `ucies-data-working`  
**Retention**: Session-only (cleared on restart)  

### Purpose
Transient session-scoped data: assessment contexts, temporary computations, cache.

### Schema
```sql
CREATE TABLE working_memory (
    key TEXT PRIMARY KEY,
    value BLOB NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP,
    session_id TEXT NOT NULL
);
CREATE INDEX idx_working_session ON working_memory(session_id);
CREATE INDEX idx_working_expires ON working_memory(expires_at);
```

### Operations
| Operation | Method | Description |
|-----------|--------|-------------|
| `put(key, value, ttl)` | Store with TTL | Auto-expires |
| `get(key)` | Retrieve | Returns None if expired |
| `delete(key)` | Remove | Immediate |
| `clear_session(session_id)` | Bulk clear | All keys for session |
| `cleanup_expired()` | Maintenance | Removes expired entries |

### Constitutional Compliance
- **LAW-034**: Isolated — no other class accesses this store
- **No retention** — Session data not subject to retention policies
- **No audit** — Working memory operations not audited (LAW-026 exception)

---

## MEM-E: Evidence Memory

**Store**: `EvidenceMemoryStore` (`src/ucies/memory/evidence.py`)  
**Database**: `evidence.db`  
**PVC**: `ucies-data-evidence`  
**Retention**: 7 years (LAW-035)  

### Purpose
Immutable evidence storage with cryptographic integrity. Append-only with tombstones.

### Schema
```sql
CREATE TABLE evidence (
    evidence_id TEXT PRIMARY KEY,
    content_hash TEXT NOT NULL,           -- SHA-256
    content BLOB NOT NULL,
    epistemic_status TEXT NOT NULL,       -- 14 statuses
    source_identity TEXT NOT NULL,        -- Caller identity
    domain TEXT NOT NULL,
    tags TEXT,                            -- JSON array
    supersedes_id TEXT,                   -- Supersession link
    tombstone BOOLEAN DEFAULT FALSE,      -- Soft delete
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    retained_until TIMESTAMP NOT NULL     -- 7 years from creation
);
CREATE INDEX idx_evidence_hash ON evidence(content_hash);
CREATE INDEX idx_evidence_domain ON evidence(domain);
CREATE INDEX idx_evidence_status ON evidence(epistemic_status);
CREATE INDEX idx_evidence_retained ON evidence(retained_until);
```

### Integrity Features
- **SHA-256 hash** on every insert — `content_hash = sha256(content)`
- **Merkle tree** — Root hash stored for batch verification
- **Append-only** — UPDATE/DELETE prohibited at application level
- **Tombstones** — Logical deletion via `tombstone=TRUE`
- **Integrity verification** — `verify_integrity()` scans all hashes

### Operations
| Operation | Method | Description |
|-----------|--------|-------------|
| `store(content, status, source, domain, tags)` | Insert | Returns evidence_id |
| `get(evidence_id)` | Retrieve | Returns content + metadata |
| `verify(evidence_id)` | Verify | Hash match check |
| `supersede(old_id, new_content, reason)` | Supersede | Links old→new |
| `tombstone(evidence_id, reason)` | Soft delete | Marks tombstone |
| `query(domain, status, tags)` | Search | Filtered retrieval |
| `verify_all()` | Full scan | Merkle root verification |

### Constitutional Compliance
- **LAW-006**: Evidence integrity — cryptographic hashing
- **LAW-005**: Status immutability — append-only, no upgrades
- **LAW-009**: Counter-evidence tracking — separate entries, linked via tags
- **LAW-034**: Isolation — separate PVC, no cross-class access
- **LAW-035**: Retention — 7 years enforced by `retained_until`

---

## MEM-K: Knowledge Memory

**Store**: `KnowledgeMemoryStore` (`src/ucies/memory/knowledge.py`)  
**Database**: `knowledge.db`  
**PVC**: `ucies-data-knowledge`  
**Retention**: 10 years (LAW-035)  

### Purpose
Validated knowledge items progressing through 13-state machine (LAW-014).

### Schema
```sql
CREATE TABLE knowledge (
    knowledge_id TEXT PRIMARY KEY,
    canonical_key TEXT NOT NULL,        -- Scope + concept for uniqueness
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    state TEXT NOT NULL,                -- 13 states
    epistemic_status TEXT NOT NULL,     -- 14 statuses
    domain TEXT NOT NULL,
    scope TEXT NOT NULL,
    evidence_ids TEXT NOT NULL,         -- JSON array of evidence_ids
    superseded_by TEXT,                 -- Supersession link (LAW-015)
    supersedes TEXT,                    -- Reverse link
    provenance_graph TEXT,              -- JSON lineage
    context_snapshot TEXT,              -- JSON context (LAW-018)
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    retained_until TIMESTAMP NOT NULL,  -- 10 years
    UNIQUE(canonical_key, scope)        -- LAW-032 canonical uniqueness
);
CREATE INDEX idx_knowledge_state ON knowledge(state);
CREATE INDEX idx_knowledge_domain ON knowledge(domain);
CREATE INDEX idx_knowledge_canonical ON knowledge(canonical_key, scope);
CREATE INDEX idx_knowledge_retained ON knowledge(retained_until);
```

### State Machine (LAW-014)
```
DRAFT → PROPOSED → VALIDATING → VALIDATED → PUBLISHED
                              ↓              ↓
                          QUARANTINED    SUPERSEDED → ARCHIVED
                                                ↓
                                           DEPRECATED → ARCHIVED
                                                ↓
                                           RETRACTED → ARCHIVED
QUARANTINED → RETRACTED | VALIDATING
EXTERNAL ↔ INTERNAL
SYNTHETIC → INTERNAL
```

### Legal Transitions Only
| From | To | Condition |
|------|-----|-----------|
| DRAFT | PROPOSED | Author submits |
| PROPOSED | VALIDATING | Validator assigned |
| VALIDATING | VALIDATED | All gates pass |
| VALIDATING | QUARANTINED | Gate failure |
| VALIDATED | PUBLISHED | A4+ approval |
| VALIDATED | SUPERSEDED | New version created |
| PUBLISHED | SUPERSEDED | New version published |
| PUBLISHED | DEPRECATED | A4+ decision |
| PUBLISHED | RETRACTED | A5+ decision |
| SUPERSEDED | ARCHIVED | Automatic |
| DEPRECATED | ARCHIVED | Automatic |
| RETRACTED | ARCHIVED | Automatic |
| QUARANTINED | RETRACTED | A5+ decision |
| QUARANTINED | VALIDATING | Remediation complete |
| EXTERNAL | INTERNAL | Import validated (G8/G9) |
| INTERNAL | EXTERNAL | Export |
| SYNTHETIC | INTERNAL | Synthesis validated |

### Operations
| Operation | Method | Description |
|-----------|--------|-------------|
| `create(draft)` | Insert | State=DRAFT |
| `propose(id)` | Transition | DRAFT→PROPOSED |
| `validate(id, result)` | Transition | PROPOSED→VALIDATING→VALIDATED/QUARANTINED |
| `publish(id)` | Transition | VALIDATED→PUBLISHED |
| `supersede(old_id, new)` | Transition | Creates supersession chain |
| `deprecate(id)` | Transition | PUBLISHED→DEPRECATED |
| `retract(id)` | Transition | PUBLISHED→RETRACTED (A5+) |
| `quarantine(id)` | Transition | VALIDATING→QUARANTINED |
| `get(id)` | Retrieve | Full knowledge item |
| `query(state, domain, scope)` | Search | Filtered |
| `get_lineage(id)` | Provenance | Full ancestry chain |

### Constitutional Compliance
- **LAW-014**: State machine — enforced transitions only
- **LAW-015**: Supersession links — bidirectional links
- **LAW-017**: Provenance — full graph stored
- **LAW-018**: Context preservation — snapshot stored
- **LAW-019**: No false completeness — explicit UNKNOWN status
- **LAW-022**: Cross-domain consistency — G8 validation on import
- **LAW-023**: Domain isolation — MEM-U separate, import gated
- **LAW-032**: Canonical uniqueness — UNIQUE constraint
- **LAW-034**: Isolation — separate PVC
- **LAW-035**: Retention — 10 years

---

## MEM-M: Model Memory

**Store**: `ModelMemoryStore` (`src/ucies/memory/models.py`)  
**Database**: `models.db`  
**PVC**: `ucies-data-models`  
**Retention**: 5 years (LAW-035)  

### Purpose
Versioned computational models with supersession chains.

### Schema
```sql
CREATE TABLE models (
    model_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    version TEXT NOT NULL,
    framework TEXT NOT NULL,            -- pytorch, tensorflow, sklearn, etc.
    artifact_hash TEXT NOT NULL,        -- SHA-256 of model artifact
    artifact_path TEXT NOT NULL,        -- Path in PVC
    hyperparameters TEXT,               -- JSON
    training_evidence_ids TEXT,         -- JSON array
    supersedes_id TEXT,                 -- Previous version
    superseded_by_id TEXT,              -- Next version
    state TEXT NOT NULL,                -- TRAINING, VALIDATING, DEPLOYED, DEPRECATED, ARCHIVED
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    deployed_at TIMESTAMP,
    retained_until TIMESTAMP NOT NULL,  -- 5 years
    UNIQUE(name, version)
);
CREATE INDEX idx_models_name ON models(name);
CREATE INDEX idx_models_state ON models(state);
CREATE INDEX idx_models_supersedes ON models(supersedes_id);
```

### Operations
| Operation | Method | Description |
|-----------|--------|-------------|
| `register(name, version, framework, artifact, params, evidence)` | Insert | State=TRAINING |
| `validate(model_id, result)` | Transition | TRAINING→VALIDATING→DEPLOYED |
| `deprecate(model_id)` | Transition | DEPLOYED→DEPRECATED |
| `get(model_id)` | Retrieve | Full model metadata |
| `get_latest(name)` | Query | Highest version DEPLOYED |
| `get_chain(name)` | Lineage | Full supersession chain |

### Constitutional Compliance
- **LAW-015**: Supersession links — version chain
- **LAW-007**: Reproducibility — artifact hash + hyperparameters
- **LAW-017**: Provenance — training evidence links
- **LAW-034**: Isolation — separate PVC
- **LAW-035**: Retention — 5 years

---

## MEM-D: Decision Memory

**Store**: `DecisionMemoryStore` (`src/ucies/memory/decisions.py`)  
**Database**: `decisions.db`  
**PVC**: `ucies-data-decisions`  
**Retention**: Permanent (LAW-035)  

### Purpose
Immutable audit trail for all governance decisions: reviews, approvals, halts, escalations.

### Schema
```sql
CREATE TABLE decisions (
    decision_id TEXT PRIMARY KEY,
    type TEXT NOT NULL,                 -- REVIEW, APPROVAL, HALT, ESCALATION, REMEDIATION
    assessment_id TEXT NOT NULL,
    reviewer_identity TEXT NOT NULL,    -- Caller identity
    authority_level INTEGER NOT NULL,   -- A0-A7
    decision TEXT NOT NULL,             -- APPROVE, CONDITIONAL_PASS, REJECT, ESCALATE
    rationale TEXT NOT NULL,
    conditions TEXT,                    -- JSON for CONDITIONAL_PASS
    evidence_package_id TEXT,
    previous_decision_id TEXT,          -- Chain
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    -- No retained_until — permanent retention
);
CREATE INDEX idx_decisions_assessment ON decisions(assessment_id);
CREATE INDEX idx_decisions_type ON decisions(type);
CREATE INDEX idx_decisions_authority ON decisions(authority_level);
CREATE INDEX idx_decisions_created ON decisions(created_at);
```

### Decision Types
| Type | Authority | Description |
|------|-----------|-------------|
| REVIEW | A5+ | Assessment review outcome |
| APPROVAL | A4+ | Recommendation approval (ceiling) |
| HALT | A5+ | Constitutional halt lift |
| ESCALATION | A6+ | Law/gate/ontology amendment |
| REMEDIATION | A4+ | Remediation plan approval |

### Operations
| Operation | Method | Description |
|-----------|--------|-------------|
| `record(decision)` | Insert | Append-only |
| `get(decision_id)` | Retrieve | Full decision |
| `get_chain(assessment_id)` | History | All decisions for assessment |
| `get_by_type(type)` | Query | Filter by type |

### Constitutional Compliance
- **LAW-026**: Audit trail — append-only, immutable
- **LAW-027**: Authority ceiling — A4 max for recommendations
- **LAW-028**: Responsibility separation — reviewer ≠ proposer
- **LAW-029**: Escalation path — recorded in chain
- **LAW-030**: Halt decisions — A5+ lift only
- **LAW-036**: Review supremacy — A5+ review lifts halt
- **LAW-034**: Isolation — separate PVC
- **LAW-035**: Retention — permanent (no `retained_until`)

---

## MEM-P: Process Memory

**Store**: `ProcessMemoryStore` (`src/ucies/memory/processes.py`)  
**Database**: `processes.db`  
**PVC**: `ucies-data-processes`  
**Retention**: 3 years (LAW-035)  

### Purpose
Process definitions and execution tracking as DAGs.

### Schema
```sql
CREATE TABLE processes (
    process_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    version TEXT NOT NULL,
    definition TEXT NOT NULL,           -- JSON: steps, dependencies, DAG
    state TEXT NOT NULL,                -- DEFINED, EXECUTING, COMPLETED, FAILED, CANCELLED
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    retained_until TIMESTAMP NOT NULL,  -- 3 years
    UNIQUE(name, version)
);
CREATE INDEX idx_processes_state ON processes(state);
CREATE INDEX idx_processes_name ON processes(name);

CREATE TABLE process_executions (
    execution_id TEXT PRIMARY KEY,
    process_id TEXT NOT NULL,
    step_id TEXT NOT NULL,
    status TEXT NOT NULL,               -- PENDING, RUNNING, COMPLETED, FAILED, SKIPPED
    input_hash TEXT,                    -- Input evidence hash
    output_hash TEXT,                   -- Output evidence hash
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    error TEXT,
    FOREIGN KEY(process_id) REFERENCES processes(process_id)
);
CREATE INDEX idx_executions_process ON process_executions(process_id);
CREATE INDEX idx_executions_step ON process_executions(step_id);
```

### Operations
| Operation | Method | Description |
|-----------|--------|-------------|
| `define(name, version, dag)` | Insert | State=DEFINED |
| `execute(process_id, inputs)` | Run | Creates execution record |
| `step_complete(execution_id, step_id, output)` | Update | Step done |
| `step_fail(execution_id, step_id, error)` | Update | Step failed |
| `get_execution(execution_id)` | Retrieve | Full execution trace |
| `get_dag(process_id)` | Query | Process definition |

### Constitutional Compliance
- **LAW-007**: Reproducibility — input/output hashes
- **LAW-026**: Audit trail — execution log
- **LAW-034**: Isolation — separate PVC
- **LAW-035**: Retention — 3 years

---

## MEM-U: Domain Memory

**Store**: `DomainMemoryStore` (`src/ucies/memory/domain.py`)  
**Database**: `domain.db`  
**PVC**: `ucies-data-domain`  
**Retention**: 1 year (LAW-035)  

### Purpose
External domain knowledge mirror — read-only reflection of external sources.

### Schema
```sql
CREATE TABLE domain_knowledge (
    domain_id TEXT PRIMARY KEY,
    external_source TEXT NOT NULL,      -- URI of source
    external_id TEXT NOT NULL,          -- Source's identifier
    concept TEXT NOT NULL,
    definition TEXT NOT NULL,
    domain TEXT NOT NULL,               -- Domain name
    last_synced TIMESTAMP NOT NULL,
    sync_hash TEXT NOT NULL,            -- Hash of external content
    confidence REAL DEFAULT 1.0,        -- Import confidence
    retained_until TIMESTAMP NOT NULL,  -- 1 year
    UNIQUE(external_source, external_id)
);
CREATE INDEX idx_domain_concept ON domain_knowledge(concept);
CREATE INDEX idx_domain_domain ON domain_knowledge(domain);
CREATE INDEX idx_domain_synced ON domain_knowledge(last_synced);
```

### Import Process (Gated by G8/G9)
```
External Source → Domain Adapter → G8 Validation → G9 Context Check → MEM-U
                                                   ↓
                                            Contamination?
                                                   ↓
                                            If clean → MEM-K import
                                            If contaminated → QUARANTINE
```

### Operations
| Operation | Method | Description |
|-----------|--------|-------------|
| `sync(source, concept, definition)` | Insert/Update | With sync_hash |
| `get(domain_id)` | Retrieve | Domain item |
| `query(domain, concept)` | Search | Filtered |
| `check_contamination(concept)` | Validate | G8/G9 pre-check |
| `import_to_knowledge(domain_id)` | Transfer | G8/G9 validated → MEM-K |

### Constitutional Compliance
- **LAW-016**: Contamination check — required before MEM-K import
- **LAW-020**: Domain boundary — MEM-U separate from MEM-K
- **LAW-022**: Cross-domain consistency — G8 validates
- **LAW-023**: Domain isolation — physical separation
- **LAW-034**: Isolation — separate PVC
- **LAW-035**: Retention — 1 year (short, mirrors external)

---

## Cross-Class Operations (Gated)

| Operation | From | To | Gate | Law |
|-----------|------|-----|------|-----|
| Evidence → Knowledge | MEM-E | MEM-K | G5, G6, G14 | LAW-003,012,013 |
| Knowledge → Model Training | MEM-K | MEM-M | G3, G7 | LAW-007,014 |
| Domain → Knowledge Import | MEM-U | MEM-K | G8, G9 | LAW-016,018 |
| Assessment → Decision | (orchestrator) | MEM-D | G7, G15 | LAW-026,030 |
| Remediation → Evidence | MEM-D | MEM-E | G14 | LAW-028,029 |

**No direct cross-class access at storage layer** — all mediated by assessment orchestrator with gate validation.

---

## Operational Procedures

### Backup & Restore
```bash
# Each PVC backed up independently
kubectl exec ucies-api-xxx -- sqlite3 /data/evidence/evidence.db ".backup /backup/evidence.db"
# Point-in-time recovery via PVC snapshots
```

### Integrity Verification
```bash
# MEM-E: Full Merkle verification
python -m ucies.memory.evidence verify-all

# MEM-K: State machine integrity
python -m ucies.memory.knowledge verify-transitions

# All: Cross-class isolation check
python -m ucies.memory verify-isolation
```

### Retention Enforcement (CronJob)
```yaml
# Runs daily, deletes tombstoned items past retention
# MEM-D (decisions) excluded — permanent
```

---

## Summary: Memory Class Guarantees

| Guarantee | MEM-W | MEM-E | MEM-K | MEM-M | MEM-D | MEM-P | MEM-U |
|-----------|-------|-------|-------|-------|-------|-------|-------|
| Append-only | | ✓ | ✓* | ✓* | ✓ | ✓* | ✓* |
| Cryptographic integrity | | ✓ | | ✓ | | ✓ | ✓ |
| State machine | | | ✓ | | | | |
| Supersession chains | | ✓ | ✓ | ✓ | ✓ | | |
| Provenance graph | | | ✓ | ✓ | ✓ | ✓ | |
| Retention policy | Session | 7y | 10y | 5y | ∞ | 3y | 1y |
| Separate PVC | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Audit logged | | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

*Append-only for primary records; supersession creates new records rather than updates.
