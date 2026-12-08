# Architecture Decision Records (ADRs)

Index of all Architecture Decision Records for UCIES Ω∞.

---

## ADR Template

```markdown
# ADR-XXX: <Title>

**Status**: Proposed | Accepted | Superseded | Deprecated
**Date**: YYYY-MM-DD
**Deciders**: <A-level authorities>
**Consulted**: <roles/teams>

## Context
<Problem statement, constraints, assumptions>

## Decision
<Chosen approach, with rationale>

## Consequences
### Positive
- <Benefits>

### Negative
- <Drawbacks, risks>

### Neutral
- <Trade-offs>

## Implementation
<Key implementation details, migration path>

## References
- <Links to issues, PRs, docs>
```

---

## ADR Index

| ID | Title | Status | Date | Supersedes |
|----|-------|--------|------|------------|
| [ADR-001](ADR-001-runtime.md) | Python 3.11+ Runtime with Async Architecture | Accepted | 2025-01-15 | — |
| [ADR-002](ADR-002-ujis.md) | UJIS Integration as Stub with Extension Points | Accepted | 2025-02-01 | — |
| [ADR-003](ADR-003-pilot-interface-cli.md) | CLI-First Pilot Interface with SDK Parity | Accepted | 2025-03-10 | — |
| [ADR-004](ADR-004-language-accessibility.md) | English-Only Core with I18n Extension Points | Accepted | 2025-03-15 | — |
| [ADR-005](ADR-005-licensing-posture.md) | Source-Available License with Commercial Terms | Accepted | 2025-04-01 | — |
| [ADR-006](ADR-006-sqlite-file-stores.md) | SQLite File-Backed Stores per Memory Class | Accepted | 2025-04-15 | — |
| [ADR-007](ADR-007-constitutional-halt.md) | Global Constitutional Halt with A5+ Review Lift | Accepted | 2025-05-01 | — |
| [ADR-008](ADR-008-caca-gate-pipeline.md) | 16-Gate CACA Pipeline with Parallel Execution | Accepted | 2025-05-15 | — |
| [ADR-009](ADR-009-authority-enforcement.md) | API-Layer Authority Enforcement (A0–A7) | Accepted | 2025-06-01 | — |
| [ADR-010](ADR-010-evidence-packages.md) | Cryptographically Signed Evidence Packages | Accepted | 2025-06-15 | — |
| [ADR-011](ADR-011-observability-stack.md) | OpenTelemetry + Prometheus + Grafana Stack | Accepted | 2025-07-01 | — |
| [ADR-012](ADR-012-kubernetes-deployment.md) | Kustomize-Based K8s with Dev/Prod Overlays | Accepted | 2025-07-15 | — |
| [ADR-013](ADR-013-retention-enforcement.md) | Automated Retention with Legal Hold Override | Accepted | 2025-08-01 | — |
| [ADR-014](ADR-014-conditional-pass.md) | Time-Bound Conditional Pass with Auto-Reeval | Accepted | 2025-08-15 | — |
| [ADR-015](ADR-015-cross-domain-isolation.md) | Domain Isolation with Provenance-Gated Transfer | Accepted | 2025-09-01 | — |

---

## Creating New ADRs

1. Copy template above
2. Name file: `ADR-XXX-<kebab-case-title>.md` (next sequential number)
3. Submit PR with **constitutional** type
4. Requires **A6+ approval** (Governance Board)
5. Once accepted, add to index above

---

## ADR Lifecycle

```
Proposed → [A6 Review] → Accepted → [Superseded by newer ADR] → Deprecated
                ↓
            Rejected (with rationale)
```