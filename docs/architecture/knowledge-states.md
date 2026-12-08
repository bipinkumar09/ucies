# Knowledge States Reference

The 13 Knowledge States of UCIES Ω∞ Constitutional Governance Framework.

## Overview

Knowledge in UCIES progresses through a strict 13-state machine (LAW-014). Only legal transitions are permitted. Each state represents a lifecycle stage with specific entry/exit criteria and authority requirements.

## The 13 States

| State | Code | Category | Description |
|-------|------|----------|-------------|
| **DRAFT** | `DRAFT` | Authoring | Initial creation, author-only |
| **PROPOSED** | `PROPOSED` | Submission | Submitted for validation |
| **VALIDATING** | `VALIDATING` | Evaluation | Gates executing |
| **VALIDATED** | `VALIDATED` | Passed | All gates passed, awaiting publication |
| **PUBLISHED** | `PUBLISHED` | Active | Canonical, usable in assessments |
| **SUPERSEDED** | `SUPERSEDED` | Replaced | Newer version published |
| **DEPRECATED** | `DEPRECATED` | Discouraged | Still valid but not recommended |
| **RETRACTED** | `RETRACTED` | Withdrawn | Formally withdrawn (A5+) |
| **QUARANTINED** | `QUARANTINED` | Isolated | Gate failure, under review |
| **ARCHIVED** | `ARCHIVED` | Terminal | Historical, read-only |
| **EXTERNAL** | `EXTERNAL` | Imported | From external domain (MEM-U) |
| **INTERNAL** | `INTERNAL` | Native | Produced within UCIES |
| **SYNTHETIC** | `SYNTHETIC` | Generated | AI/ML synthesized, requires validation |

---

## State Machine Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         KNOWLEDGE STATE MACHINE                             │
│                              (LAW-014)                                      │
└─────────────────────────────────────────────────────────────────────────────┘

    ┌──────┐
    │DRAFT │──────────────────┐
    └──────┘                  │
       │                      ▼
       │                 ┌──────────┐
       │                 │PROPOSED  │
       │                 └────┬─────┘
       │                      │
       │                 ┌────▼────────┐
       │                 │ VALIDATING  │
       │                 └────┬────┬───┘
       │                      │    │
       │         ┌────────────┘    └────────────┐
       │         ▼                             ▼
       │  ┌─────────────┐               ┌──────────────┐
       │  │  VALIDATED  │               │ QUARANTINED  │
       │  └──────┬──────┘               └──────┬───────┘
       │         │                             │
       │         │              ┌──────────────┘
       │         │              ▼
       │         │       ┌─────────────┐
       │         │       │  RETRACTED  │◄──── A5+ decision
       │         │       └──────┬──────┘
       │         │              │
       ▼         ▼              ▼
  ┌─────────────────────┐ ┌─────────────┐
  │      PUBLISHED      │ │  SUPERSEDED │
  └──────────┬──────────┘ └──────┬──────┘
             │                   │
             │         ┌─────────┴─────────┐
             │         ▼                   ▼
             │  ┌───────────┐         ┌───────────┐
             │  │DEPRECATED │         │  ARCHIVED │
             │  └─────┬─────┘         └─────┬─────┘
             │        │                     │
             │        └──────────┬──────────┘
             │                   ▼
             │              ┌───────────┐
             └─────────────►│  ARCHIVED │
                            └───────────┘

    ┌────────────┐         ┌────────────┐
    │  EXTERNAL  │◄───────►│  INTERNAL  │
    └──────┬─────┘         └────────────┘
           │
           ▼
    ┌────────────┐
    │ SYNTHETIC  │
    └──────┬─────┘
           │
           ▼
    ┌────────────┐
    │  INTERNAL  │
    └────────────┘
```

---

## Legal Transitions Only (LAW-014)

| From | To | Trigger | Authority | Conditions |
|------|-----|---------|-----------|------------|
| `DRAFT` | `PROPOSED` | Author submits | A2+ (author) | Complete draft |
| `PROPOSED` | `VALIDATING` | Validator assigned | A2+ (validator) | Gates queued |
| `VALIDATING` | `VALIDATED` | All gates PASS | Auto | Gate results recorded |
| `VALIDATING` | `QUARANTINED` | Any gate FAIL | Auto | Failure recorded |
| `VALIDATED` | `PUBLISHED` | A4+ approval | A4+ (Steward) | Recommendation approved |
| `VALIDATED` | `SUPERSEDED` | New version created | A3+ (Engineer) | Supersession link created |
| `PUBLISHED` | `SUPERSEDED` | New version published | A4+ | Supersession chain |
| `PUBLISHED` | `DEPRECATED` | A4+ decision | A4+ | Rationale recorded |
| `PUBLISHED` | `RETRACTED` | A5+ decision | **A5+** (Governor) | Formal withdrawal |
| `SUPERSEDED` | `ARCHIVED` | Auto (after grace) | Auto | Retention policy |
| `DEPRECATED` | `ARCHIVED` | Auto (after grace) | Auto | Retention policy |
| `RETRACTED` | `ARCHIVED` | Auto (immediate) | Auto | Permanent |
| `QUARANTINED` | `RETRACTED` | A5+ decision | **A5+** | No remediation |
| `QUARANTINED` | `VALIDATING` | Remediation complete | A4+ | All gates re-pass |
| `EXTERNAL` | `INTERNAL` | Import validated (G8/G9) | A3+ | Contamination check passed |
| `INTERNAL` | `EXTERNAL` | Export | A2+ | Scope allows |
| `SYNTHETIC` | `INTERNAL` | Synthesis validated | A3+ | G5/G6 passed |

---

## State Descriptions

### DRAFT
**Entry**: Knowledge creation  
**Exit**: Author submits (`PROPOSED`) or abandons (delete)  
**Authority**: A2+ (author)  
**Mutability**: Full — author can edit freely  
**Visibility**: Author only  
**Use Case**: Initial hypothesis, model design, evidence collection plan

### PROPOSED
**Entry**: `DRAFT` → `PROPOSED` (submit for validation)  
**Exit**: Validator assigned (`VALIDATING`) or withdrawn (`DRAFT`)  
**Authority**: A2+ (validator assignment)  
**Mutability**: Frozen — no content changes  
**Visibility**: Author, assigned validator  
**Use Case**: Ready for gate evaluation

### VALIDATING
**Entry**: `PROPOSED` → `VALIDATING` (gates queued)  
**Exit**: All gates pass (`VALIDATED`) or any gate fails (`QUARANTINED`)  
**Authority**: Auto (orchestrator)  
**Mutability**: Frozen  
**Visibility**: All stakeholders  
**Use Case**: Active gate evaluation

### VALIDATED
**Entry**: All 16 gates PASS  
**Exit**: A4+ approves (`PUBLISHED`) or new version supersedes (`SUPERSEDED`)  
**Authority**: A4+ for publication  
**Mutability**: Frozen  
**Visibility**: All  
**Use Case**: Gates passed, awaiting steward approval

### PUBLISHED (Canonical State)
**Entry**: `VALIDATED` → `PUBLISHED` (A4+ approval)  
**Exit**: `SUPERSEDED`, `DEPRECATED`, `RETRACTED`  
**Authority**: A4+ for changes  
**Mutability**: Immutable — new version required for changes  
**Visibility**: All — usable in assessments  
**Use Case**: Active canonical knowledge

**Critical**: LAW-032 — One canonical version per scope. `PUBLISHED` items are the canonical reference.

### SUPERSEDED
**Entry**: New version published (`PUBLISHED` → `SUPERSEDED`) or validated (`VALIDATED` → `SUPERSEDED`)  
**Exit**: `ARCHIVED` (auto after grace period)  
**Authority**: Auto archival  
**Mutability**: Immutable  
**Visibility**: All — historical reference  
**Use Case**: Replaced by newer version, supersession chain maintained (LAW-015)

### DEPRECATED
**Entry**: `PUBLISHED` → `DEPRECATED` (A4+ decision)  
**Exit**: `ARCHIVED` (auto after grace period)  
**Authority**: A4+ to deprecate  
**Mutability**: Immutable  
**Visibility**: All — flagged as discouraged  
**Use Case**: Still valid but not recommended for new use

### RETRACTED
**Entry**: `PUBLISHED` → `RETRACTED` (A5+ decision) or `QUARANTINED` → `RETRACTED` (A5+)  
**Exit**: `ARCHIVED` (immediate auto)  
**Authority**: **A5+ required** (Governor)  
**Mutability**: Immutable  
**Visibility**: All — formally withdrawn  
**Use Case**: Found fundamentally flawed, withdrawn from use

### QUARANTINED
**Entry**: `VALIDATING` → `QUARANTINED` (gate failure)  
**Exit**: `VALIDATING` (remediation) or `RETRACTED` (A5+)  
**Authority**: A4+ for remediation, A5+ for retraction  
**Mutability**: Frozen during quarantine  
**Visibility**: Reviewers, governors  
**Use Case**: Gate failure isolated, under remediation review

### ARCHIVED (Terminal)
**Entry**: From `SUPERSEDED`, `DEPRECATED`, `RETRACTED` (auto)  
**Exit**: None — terminal state  
**Authority**: Auto  
**Mutability**: Immutable  
**Visibility**: Read-only historical  
**Use Case**: Long-term retention (10 years per LAW-035)

### EXTERNAL
**Entry**: Import from MEM-U (domain memory)  
**Exit**: `INTERNAL` (G8/G9 validation passed)  
**Authority**: A3+ for import validation  
**Mutability**: Read-only (mirror of external)  
**Visibility**: Domain-specific  
**Use Case**: External standards, regulations, ontologies

### INTERNAL
**Entry**: Native creation or `EXTERNAL` → `INTERNAL` import  
**Exit**: `EXTERNAL` (export)  
**Authority**: A2+ for export  
**Mutability**: Per state machine above  
**Visibility**: Per scope  
**Use Case**: Native UCIES knowledge

### SYNTHETIC
**Entry**: AI/ML generation (LLM, synthesis pipeline)  
**Exit**: `INTERNAL` (validation passed)  
**Authority**: A3+ for validation  
**Mutability**: Frozen until validated  
**Visibility**: Validation team  
**Use Case**: Generated hypotheses, synthesized knowledge

---

## Authority Requirements by Transition

| Transition | Min Authority | Law |
|------------|---------------|-----|
| DRAFT → PROPOSED | A2 (author) | LAW-014 |
| PROPOSED → VALIDATING | A2 (validator) | LAW-014 |
| VALIDATING → VALIDATED | Auto | LAW-014 |
| VALIDATING → QUARANTINED | Auto | LAW-014 |
| VALIDATED → PUBLISHED | **A4** (Steward) | LAW-014, LAW-027 |
| VALIDATED → SUPERSEDED | A3 (Engineer) | LAW-015 |
| PUBLISHED → SUPERSEDED | A4 (Steward) | LAW-015 |
| PUBLISHED → DEPRECATED | **A4** (Steward) | LAW-014 |
| PUBLISHED → RETRACTED | **A5** (Governor) | LAW-014, LAW-027 |
| QUARANTINED → VALIDATING | **A4** (Steward) | LAW-014 |
| QUARANTINED → RETRACTED | **A5** (Governor) | LAW-014 |
| EXTERNAL → INTERNAL | **A3** (Engineer) | LAW-016, LAW-023 |
| SYNTHETIC → INTERNAL | **A3** (Engineer) | LAW-003, LAW-014 |

---

## State in Practice

### Knowledge Item Record
```json
{
  "knowledge_id": "kn-abc123",
  "canonical_key": "ucies:cooling:threshold",
  "title": "Server Room Cooling Threshold",
  "content": "Temperature must not exceed 25°C",
  "state": "PUBLISHED",
  "epistemic_status": "measured",
  "domain": "infrastructure",
  "scope": "ucies:datacenter:cooling",
  "evidence_ids": ["ev-001", "ev-002"],
  "supersedes": "kn-old456",
  "superseded_by": null,
  "provenance_graph": {...},
  "context_snapshot": {...},
  "created_at": "2026-01-10T08:00:00Z",
  "updated_at": "2026-01-15T10:30:00Z",
  "retained_until": "2036-01-10T08:00:00Z"
}
```

### Transition Audit (MEM-D)
Every transition creates a decision record:
```json
{
  "decision_id": "dec-xyz789",
  "type": "REVIEW",
  "assessment_id": "asm-001",
  "reviewer_identity": "carol.steward:A4:ucies:governance:approve",
  "authority_level": 4,
  "decision": "APPROVE",
  "rationale": "All 16 gates passed, evidence sufficient",
  "previous_decision_id": "dec-prev",
  "created_at": "2026-01-15T10:30:00Z"
}
```

---

## Gate Interactions

| Gate | Validates State | Transition Triggered |
|------|-----------------|---------------------|
| G5 (Epistemic Integrity) | VALIDATING | → VALIDATED or → QUARANTINED |
| G6 (Minimum Evidence) | VALIDATING | → VALIDATED or → QUARANTINED |
| G11 (Knowledge State) | All | Validates legal transitions |
| G14 (Evidence Sufficiency) | VALIDATING | → VALIDATED or → QUARANTINED |
| G15 (Governance) | All | Constitutional halt on critical failure |

---

## Common Patterns

### Standard Publication Flow
```
DRAFT → PROPOSED → VALIDATING → VALIDATED → PUBLISHED
    (A2)     (A2)       (Auto)       (Auto)      (A4)
```

### Supersession Flow
```
PUBLISHED (v1) → SUPERSEDED (v1)
    │
    └─► VALIDATED (v2) → PUBLISHED (v2) → SUPERSEDED (v2) → ARCHIVED
```

### Quarantine & Remediation
```
VALIDATING → QUARANTINED (G5 fail)
    │
    ├─► Remediation plan (A4) → VALIDATING (re-eval) → VALIDATED → PUBLISHED
    │
    └─► A5+ review → RETRACTED → ARCHIVED
```

### External Import
```
EXTERNAL (MEM-U) → G8/G9 validation → INTERNAL (VALIDATING) → ...
```

### Synthetic Generation
```
SYNTHETIC (generated) → G5/G6 validation → INTERNAL (VALIDATING) → ...
```

---

## Compliance Checklist

- [ ] Only legal transitions used (LAW-014)
- [ ] Authority requirements met for each transition
- [ ] Supersession links maintained (LAW-015)
- [ ] Provenance graph preserved (LAW-017)
- [ ] Context snapshot on publication (LAW-018)
- [ ] Canonical uniqueness enforced (LAW-032) — one PUBLISHED per scope
- [ ] Retention policies applied (LAW-035) — 10 years
- [ ] Cross-domain imports gated (G8/G9) — LAW-016, LAW-023
- [ ] Audit trail for all transitions (LAW-026) — MEM-D
