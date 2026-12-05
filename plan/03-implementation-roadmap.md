# 03 — Implementation Roadmap (P0–P9 → concrete engineering)

Principle: the architecture's own phases (index.html §30) are the programme phases.
Each phase below = the architectural phase + the engineering that realises it.
Exit criteria are the phase gates; CACA gates (doc 04) are checked in parallel.

## Phase map

| Phase | Architectural goal | Engineering deliverable | Exit criterion |
|---|---|---|---|
| **P0** | Assimilate context | This repo + `plan/` + import of UCOS/UJIS materials when supplied; glossary in Ontology Registry | Context baseline committed; O-01 answered |
| **P1** | Ownership & boundaries | `registry/ownership.yaml`, capability registry with owners/exclusions; CI rule "one owner" passes | Ownership registry approved (CACA G05) |
| **P2** | Requirements, layers, interfaces | REQ baseline v1 (doc 02 §5), IF contracts for the 12 SVC families, layer mapping of all 35 CAPs | Traceable spec approved (G04/G08/G09) |
| **P3** | Security/privacy/safety design | Threat model (AI-specific from §17), authority model (A0–A7), policy set; safety cases for pilot scope | Control architecture approved (G12/G13) |
| **P4** | Foundational services | First code: Evidence + Knowledge + Model registries as **libraries + file-backed stores** (not distributed services yet); epistemic state machine; audit log | Foundational services validated by their own tests |
| **P5** | Bounded pilot | End-to-end pipeline for one domain: 14 stages, minimal UI/CLI, all 10 pilot tests | Pilot verified (G14) |
| **P6** | Domain integration (UJIS) | Domain tenant contract: domain-owned knowledge store, governed UCIES views, decision/execution split demo | Boundaries demonstrated (G10) |
| **P7** | Independent CACA | Doc 04 executed fully; defects remediated; re-assessment | 16 gates passed/excepted (G16 path) |
| **P8** | Controlled release | Deployment: single-node, hardened, monitored; incident runbooks; rollback | Deployment authorised |
| **P9** | Controlled expansion | Second domain tenant; each new domain through the domain contract | New domain independently assessed |

## P4 technical baseline (the first code)

Deliberately minimal, matching "smallest change that solves the task":

- **Language/runtime:** hybrid placement policy is recorded in ADR-006. Actual language,
  OS/container, service runtime, database/event/storage, model hosting, networking and
  secrets technologies remain vendor-neutral until workload, security, cost and sovereignty
  assessments are approved.
- **Stores:** files/SQLite behind repository interfaces → swappable later; append-only
  event log for audit (Law-008).
- **Core objects:** `AcquiredItem` (with mandatory `epistemic_status`), `EvidenceRecord`
  (provenance + integrity hash), `KnowledgeClaim` (state machine: 12 states),
  `Recommendation` (typed advisory — never an authorisation), `EvolutionProposal`.
- **Tests:** every P4 module ships tests; REQ→test mapping enforced by CI (doc 02 §3).

## §4 — The 10 mandatory pilot tests (P5 exit)

| # | Test | Proves |
|---|---|---|
| T1 | Invalid item (no epistemic status) is rejected with audit record | Law-003 enforcement |
| T2 | Contradictory evidence → both preserved, item reopened | §28 row 1 |
| T3 | Uncertainty preserved end-to-end (no false confidence field) | Law-008 |
| T4 | Gap discovery: unknown → flagged, routed to discovery | Law-004 |
| T5 | Validated learning event measured and recorded | Improvement evidence |
| T6 | Improvement test returning "no improvement" is recorded as such | §28.1 honesty |
| T7 | Knowledge correction/supersession keeps history | §10 note |
| T8 | Governed evolution proposal → approval → release → rollback drill | Evolution lifecycle |
| T9 | Unauthorised action blocked by authority separation | Rule 6, §13 |
| T10 | Service failure → safe fallback + graceful degradation | §27 |

T1–T10 must fail on a naive build and pass on the governed build — that is the point of
the pilot (the spec: "tests integrity, not merely a successful demonstration").

## CI/CD & operations (from P4)

- Pre-commit + CI: registry validation, traceability, ownership uniqueness, secret scan.
- Every release: Change Registry entry, rollback path tested, incident runbook updated.
- Monitoring from P8: SLI dashboards for the pilot services; severity ladder + on-call
  runbook per §27 (defined at P3, exercised at P8).

## Resourcing & effort (honest estimate, no false completeness)

| Workstream | Effort shape |
|---|---|
| P0–P2 planning & registries | Heaviest document work; weeks, mostly founder + counsel |
| P3 security design | Needs a security reviewer; external review recommended before P8 |
| P4–P5 build | 1–2 engineers, iterative; pilot is ~6–10 weeks after P2 freeze |
| P7 CACA | Independent reviewer required (spec: CACA cannot self-approve) |
| Patent (doc 05) | Runs parallel to P2–P5; filing deadlines dominate |

## Open items carried from planning

- O-01 actual human/organizational authority assignments and verified identities
  (design classes are in docs/architecture/identity-and-authority.md).
- O-02 deployment-specific technology choices and verified workload baseline (hybrid
  placement policy is recorded in ADR-006; no deployment is authorized).
- O-03 whether UCOS will expose identity/authorisation APIs for P6, or a local stub is
  interim (decision + exception entry with expiry if stubbed).
