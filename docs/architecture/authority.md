# Authority Levels Reference

The 8 Authority Levels (A0–A7) of UCIES Ω∞ Constitutional Governance Framework.

## Authority Hierarchy

```
A7 SOVEREIGN          ← Constitutional amendment, law creation
    ↑
A6 ARCHITECT          ← Law/gate/ontology modification, A7 escalation target
    ↑
A5 GOVERNOR           ← Constitutional halt lift, review decisions, A6 escalation target
    ↑
A4 STEWARD      ◄────── RECOMMENDATION CEILING (LAW-027)
    ↑
A3 ENGINEER           ← Process/model modification, evidence creation
    ↑
A2 ANALYST            ← Knowledge management, assessment execution
    ↑
A1 OPERATOR           ← Assessment execution, read access
    ↑
A0 OBSERVER           ← Read-only access
```

## Level Definitions

### A0: Observer
**Capabilities**:
- Read-only access to all memory classes
- View assessments, reports, evidence packages
- No write operations

**Typical Roles**: Auditors, compliance reviewers, external stakeholders

**Gate Access**: All gates (read-only)

---

### A1: Operator
**Capabilities**:
- Execute assessments via orchestrators
- Submit evidence for validation
- Trigger gate evaluations
- Read all memory classes

**Typical Roles**: CI/CD pipelines, automated assessment runners, junior engineers

**Gate Access**: All gates (execute)

**Restrictions**:
- Cannot approve recommendations (LAW-027)
- Cannot modify processes or models
- Cannot lift constitutional halts

---

### A2: Analyst
**Capabilities**:
- All A1 capabilities
- Create and manage evidence (MEM-E)
- Manage knowledge items (MEM-K) — DRAFT through VALIDATED
- Define process workflows (MEM-P)
- Register models (MEM-M) — TRAINING state

**Typical Roles**: Data scientists, knowledge engineers, assessment analysts

**Gate Access**: All gates (execute + evidence submission)

**Restrictions**:
- Cannot publish knowledge (requires A4+)
- Cannot deploy models (requires A3+)
- Cannot approve recommendations

---

### A3: Engineer
**Capabilities**:
- All A2 capabilities
- Modify process definitions (MEM-P)
- Deploy models (MEM-M) — VALIDATING → DEPLOYED
- Manage domain synchronization (MEM-U)
- Configure gate parameters (within bounds)

**Typical Roles**: ML engineers, platform engineers, DevOps

**Gate Access**: All gates (full)

**Restrictions**:
- Cannot approve recommendations (LAW-027 ceiling)
- Cannot lift constitutional halts
- Cannot modify laws, gates, or ontology

---

### A4: Steward (RECOMMENDATION CEILING — LAW-027)
**Capabilities**:
- All A3 capabilities
- **Approve recommendations** — Maximum authority for this (LAW-027)
- Publish knowledge (VALIDATED → PUBLISHED)
- Deprecate knowledge (PUBLISHED → DEPRECATED)
- Approve remediation plans
- Authorize process executions
- Manage reviewer assignments

**Typical Roles**: Tech leads, architecture review board, product owners

**Gate Access**: All gates (full + approval authority)

**Critical Restriction (LAW-027)**:
> "A4 is the maximum authority for recommendations. Binding decisions require A5+."

---

### A5: Governor
**Capabilities**:
- All A4 capabilities
- **Lift constitutional halts** (LAW-030, LAW-036)
- Conduct constitutional reviews (CONSTITUTIONAL priority)
- Make binding decisions: APPROVE, CONDITIONAL_PASS, REJECT, ESCALATE
- Escalate to A6 (Architect)
- Authorize knowledge retraction (PUBLISHED → RETRACTED)

**Typical Roles**: Governance board, chief architects, security officers

**Gate Access**: All gates (full + halt authority)

**Review Authority (LAW-036)**:
| Review Priority | Authority | Decisions |
|----------------|-----------|-----------|
| CONSTITUTIONAL | A7 | All |
| HIGH | A6 | APPROVE, CONDITIONAL_PASS, REJECT, ESCALATE |
| STANDARD | A5 | APPROVE, CONDITIONAL_PASS, REJECT, ESCALATE |

---

### A6: Architect
**Capabilities**:
- All A5 capabilities
- **Modify laws, gates, ontology** (registry changes)
- Approve constitutional amendments (propose to A7)
- Modify authority level definitions
- Define new memory classes (with A7)
- Override gate criticality (emergency)

**Typical Roles**: Chief architect, constitutional council, platform architects

**Gate Access**: All gates (full + modification authority)

**Escalation Target**: A7 (Sovereign)

---

### A7: Sovereign
**Capabilities**:
- All A6 capabilities
- **Constitutional amendment** — Create/modify/revoke laws
- Create new gates
- Define new epistemic statuses / knowledge states
- Modify authority level hierarchy
- Emergency suspension of framework
- Final escalation target

**Typical Roles**: Organization leadership, board of directors, legal counsel

**Gate Access**: All gates (unrestricted)

---

## Authority in Caller Identity

Every request must include `X-Caller-Identity` header (LAW-024):

```
X-Caller-Identity: <identity>:<authority>:<scope>
```

### Format
| Component | Format | Example |
|-----------|--------|---------|
| `identity` | UUID or registered name | `assessment-runner-01` |
| `authority` | `A0`–`A7` | `A3` |
| `scope` | Domain/scope string | `ucies:assessment:full` |

### Examples
```
X-Caller-Identity: ci-pipeline:1:A1:ucies:assessment:execute
X-Caller-Identity: alice.analyst:A2:ucies:knowledge:domain-ml
X-Caller-Identity: bob.engineer:A3:ucies:model:deploy
X-Caller-Identity: carol.steward:A4:ucies:governance:approve
X-Caller-Identity: david.governor:A5:ucies:governance:halt-lift
X-Caller-Identity: eve.architect:A6:ucies:constitution:modify
X-Caller-Identity: frank.sovereign:A7:ucies:constitution:amend
```

---

## Authority Validation Logic

```python
# Pseudocode for authority validation
def validate_authority(required: AuthorityLevel, caller: CallerIdentity) -> bool:
    # Constitutional halt check (LAW-030)
    if constitutional_halt_active() and required < AuthorityLevel.A5:
        raise ConstitutionalHaltError("Halt active: A5+ required")
    
    # Authority ceiling for recommendations (LAW-027)
    if operation == "approve_recommendation" and caller.authority > AuthorityLevel.A4:
        raise AuthorityError("A4 ceiling: use A4 for recommendations, A5+ for binding decisions")
    
    # Level check
    if caller.authority < required:
        raise AuthorityError(f"Requires {required}, caller has {caller.authority}")
    
    # Scope check (LAW-021)
    if not scope_allows(caller.scope, operation):
        raise ScopeError(f"Scope {caller.scope} doesn't allow {operation}")
    
    return True
```

---

## Authority Requirements by Operation

| Operation | Minimum Authority | Law |
|-----------|-------------------|-----|
| Read any memory class | A0 | — |
| Execute assessment | A1 | — |
| Submit evidence | A2 | LAW-006 |
| Create knowledge (DRAFT) | A2 | LAW-014 |
| Validate knowledge | A2 | LAW-014 |
| Publish knowledge | A4 | LAW-014 |
| Deprecate knowledge | A4 | LAW-014 |
| Retract knowledge | A5 | LAW-014 |
| Deploy model | A3 | LAW-007 |
| Modify process | A3 | LAW-026 |
| Approve recommendation | A4 | **LAW-027 (CEILING)** |
| Lift constitutional halt | A5 | **LAW-030, LAW-036** |
| Conduct constitutional review | A5 (STANDARD), A6 (HIGH), A7 (CONSTITUTIONAL) | LAW-036 |
| Modify laws/gates/ontology | A6 | LAW-036 |
| Constitutional amendment | A7 | LAW-036 |

---

## Escalation Matrix

```
┌────────────────────────────────────────────────────────────────┐
│                    ESCALATION PATH                             │
├────────────────────────────────────────────────────────────────┤
│                                                                │
│  A1/A2/A3  ──►  A4 (Steward)  ──►  A5 (Governor)             │
│    │              │                  │                         │
│    │              │                  ▼                         │
│    │              │           ┌─────────────┐                 │
│    │              │           │  REVIEW     │                 │
│    │              │           │  DECISION   │                 │
│    │              │           └──────┬──────┘                 │
│    │              │                  │                         │
│    │              │     ┌────────────┼────────────┐           │
│    │              │     ▼            ▼            ▼           │
│    │              │  APPROVE   CONDITIONAL    REJECT          │
│    │              │     │         PASS        │               │
│    │              │     │            │        │               │
│    │              │     ▼            ▼        ▼               │
│    │              │  Done      Remediation  Quarantine       │
│    │              │                     │                     │
│    │              │                     ▼                     │
│    │              │              ESCALATE ──► A6 (Architect) │
│    │              │                                   │       │
│    │              │                                   ▼       │
│    │              │                              ESCALATE ──► A7
│    │              │                                   │       │
│    │              │                                   ▼       │
│    │              │                              AMENDMENT   │
│    │              │                                   │       │
│    └──────────────┴───────────────────────────────────┘       │
│                                                                │
└────────────────────────────────────────────────────────────────┘
```

---

## Authority Assignment & Management

### Assignment
- Authority levels assigned by A6+ (Architect)
- Recorded in identity registry (MEM-D)
- Changes require A6+ approval with audit trail

### Verification
```bash
# Check caller authority
curl -H "X-Caller-Identity: user:A3:scope" /api/v1/auth/verify

# Response
{
  "identity": "user",
  "authority": "A3",
  "scope": "scope",
  "valid": true,
  "permissions": ["assessment:execute", "evidence:submit", ...]
}
```

### Rotation & Revocation
- Credentials rotated per organizational policy
- Revocation immediate on role change
- A6+ can emergency-revoke any identity

---

## Compliance Checklist

- [ ] All callers provide `X-Caller-Identity` header
- [ ] Authority validated at every governed interface entry point
- [ ] A4 ceiling enforced for recommendations (LAW-027)
- [ ] Constitutional halt blocks < A5 (LAW-030)
- [ ] Halt lift requires A5+ review (LAW-036)
- [ ] Law modifications require A6+ (LAW-036)
- [ ] Constitutional amendments require A7 (LAW-036)
- [ ] Scope validation on every operation (LAW-021)
- [ ] Audit trail for all authority exercises (LAW-026)
