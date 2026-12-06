# 02 — Requirements Engineering & Registries

## 1. Repository layout (target, before any code)

```
ucies/
├── index.html                  # architecture reference (exists)
├── plan/                       # this planning suite (exists)
├── registry/                   # machine-readable registries (doc §3) — the source of truth
│   ├── requirements/           # one YAML per REQ, named REQ-###.yaml
│   ├── capabilities.yaml       # proposed CAP-001..035 catalogue
│   ├── services.yaml           # proposed 12 service families
│   ├── cross-cutting-controls.yaml # proposed 22 controls
│   ├── laws.yaml               # LAW-001..036; adoption/evidence state explicit
│   ├── gates.yaml              # CACA G01..G16
│   ├── ownership.yaml          # role/identity classes; actual assignments may be pending
│   ├── external-agreements.csv # agreement register; empty until parties are identified
│   └── interfaces/             # API/event contracts
├── docs/
│   ├── specs/                  # per-capability specification files (template §4)
│   └── decisions/              # ADRs, incl. rejected alternatives
├── src/                        # implementation (P4+; nothing here until then)
├── tests/                      # test suite mirroring registry IDs
└── ci/                         # registry validation + traceability checks
```

Registries live **in the repository** (docs-as-code): every entry is a reviewed file,
every change is a commit — satisfying Law-008 (traceability) without inventing a new
runtime service before the pilot needs one. Runtime registry *services* are a P4 decision,
not a P0 dependency.

## 2. Identifier scheme (namespaced, collision-resistant — per spec §"identifiers")

| Namespace | Example | Registry file |
|---|---|---|
| `UCIES-FND-###` | FND-001..008 | foundations |
| `UCIES-CAP-###` | CAP-001..035 | capabilities/ |
| `UCIES-SVC-###` | SVC families | services/ |
| `UCIES-XCTL-###` | 22 cross-cutting controls | cross-cutting/ |
| `UCIES-LAW-###` | LAW-001..036 | laws/ |
| `UCIES-REQ-###` | REQ-001… (derived) | requirements/ |
| `UCIES-L###` | L0..L19 layers | architecture |
| `CACA-G##` | G01..G16 | gates/ |
| `UCIES-IF-###` | interface contracts | interfaces/ |
| `UCIES-DEC-###` | decisions/ADRs | docs/decisions/ |
| `UCIES-ISS-###` | open issues | issues/ |
| Record IDs | `AIT-<UUIDv4>`, `EV-<UUIDv4>`, `KNO-<UUIDv4>`, `AUD-<UUIDv4>` | runtime records |

Rule: an identifier is never reused, even after retirement; retired entries get
`status: retired` + superseding ID.

Record UUIDs are collision-resistant provisional identifiers for independent
processes. A canonical registry service must still enforce uniqueness at persistence
time; UUIDs alone do not establish ownership or record authenticity.

## 3. The 18 mandatory registries — initial contents

All 18 are required by the architecture (§24 of index.html). Seed plan:

1. **Architecture Registry** — the 20 layers, boundaries, which CAPs live in which layer.
2. **Capability Registry** — 35 entries with owner, exclusions, primary/supporting layers.
3. **Requirement Registry** — derived from every CAP/SVC/LAW entry (§2).
4. **Ontology Registry** — epistemic statuses (14), knowledge states (12), core entity types.
5. **Data Registry** — entity schemas + classification levels.
6. **Knowledge Registry** — state machine definition (states, transitions, owners).
7. **Evidence Registry** — provenance record schema (source, method, timestamp, integrity hash).
8. **Model Registry** — model cards (identity, version, lineage, evaluation, limits).
9. **Interface Registry** — every IF contract.
10. **Authority Registry** — the 5 authority types + A0–A7 levels, who may grant.
11. **Policy Registry** — the 36 laws mapped to enforceable controls (or `principle_only`).
12. **Risk Registry** — hazards per capability; pilot failure tests map here.
13. **Dependency Registry** — UCIES→UCOS, domain→UCIES, service→service.
14. **Test Registry** — test ID ↔ REQ ID ↔ evidence.
15. **Change Registry** — release/change log (git history is the substrate).
16. **Decision Registry** — ADRs incl. rejected alternatives (the spec demands them).
17. **Exception Registry** — gate exceptions with expiry date; CI fails on expired exceptions.
18. **Incident Registry** — failure taxonomy from §28 (14 failure conditions).

Product requirements are stored in `registry/requirements/*.json` with stable IDs,
product scope, canonical capability/law mappings, acceptance criteria, a verification
plan/state, owner role, approving authority and evidence references. Draft requirements
are intentionally not treated as approved or verified. `scripts/validate_registries.py`
checks JSON shape, reference integrity, unique IDs and evidence/status consistency.

**CI enforcement (doc `ci/`)** — four checks run on every commit:
1. Every REQ traces to ≥1 CAP or LAW and ≥1 planned test.
2. Ownership: each CAP/SVC/LAW has exactly one verified canonical owner; unassigned entries are reported, not treated as approved.
3. Interface schema validity (JSON Schema per contract).
4. Exception expiry + `principle_only` laws are listed in a report (never silently pass).

## 4. Requirement template (mandatory fields per architecture §23)

```yaml
id: REQ-042
statement: "The system shall reject any acquired item lacking an epistemic status."
rationale: "Enforces Law-003 Epistemic Integrity."
source: "UCIES Ω∞ spec §9; LAW-003"
type: functional          # functional | non-functional
priority: must            # must | should | could
criticality: high         # low | medium | high | critical
owner: <single owner>     # per Rule 4
approving_authority: Architecture authority
acceptance_criteria:
  - "Acquisition service rejects item without epistemic_status field (test T-REQ-042-1)"
  - "Audit record emitted for every rejection"
dependencies: [FND-004, SVC-EVIDENCE]
affected: [CAP-006, CAP-007, L5]
verification: automated test
status: approved          # draft | approved | implemented | verified | retired
version: 1
```

## 5. Sequencing of requirements work (P2 deliverables)

1. Derive REQ set from the 36 laws (each law → ≥1 enforceable REQ or marked `principle_only`).
2. Derive REQ set from the 35 capabilities (each CAP → input/output/authority REQs + exclusion REQs).
3. Derive NFRs: security (§17), privacy (§18), operational (§27), reproducibility (§20),
   cross-domain transfer (§11.2), failure handling (§28).
4. Every REQ gets a verification method **before** approval — no unverifiable REQ is approved.
5. Freeze v1 REQ baseline → this is what CACA P2 and the patent draftsmen both consume.
