# 04 — CACA Assessment Execution Plan

The architecture defines CACA's 16 gates (index.html §22). This document is how they will
**actually be executed** against this project's artefacts, with evidence per gate.
CACA may not self-approve (spec §22.5) — an independent reviewer is required before P8.

## 1. Execution order & ownership

Gates run in ID order; each gate has an owner, evidence, procedure, pass/fail criteria,
exception rule and approval authority (spec requirement). Exceptions go to the Exception
Registry **with an expiry date** — CI fails the build on expiry.

## 2. Gate-by-gate execution plan

| Gate | Requirement | Procedure (what we do) | Evidence artefact | Pass criteria |
|---|---|---|---|---|
| G01 | Constitutional alignment | Map each of the 10 constitutional rules → mechanism (doc 01 §3); review | `registry/mapping/constitutional.yaml` | All 10 mapped; no rule without mechanism |
| G02 | Context assimilation | Import UCOS/UJIS materials; diff against spec | `docs/context-baseline/` | Every supplied source triaged & registered |
| G03 | Ontology consistency | Validate epistemic states (14) + knowledge states (12) + entity types; no duplicate/ambiguous terms | Ontology Registry files | Zero unresolved term collisions |
| G04 | Requirement completeness | REQ set covers all 36 laws + 35 CAPs + NFRs; template fields complete | REQ Registry | 0 REQs missing a field; 0 laws unmapped |
| G05 | Canonical ownership | `ownership.yaml`; CI uniqueness check | Ownership Registry + CI log | 0 duplicate owners |
| G06 | Duplicate detection | Semantic review of CAP/SVC overlap (e.g. evaluation vs validation) | `docs/caca/duplicates.md` | 0 unresolved duplicates |
| G07 | Responsibility/overlap resolution | For each overlap found in G06: assign one owner, record decision | Decision Registry ADRs | Every overlap has an approved ADR |
| G08 | Dependency completeness | Dependency Registry: UCOS, domains, services; no cycles, no undocumented deps | Dependency Registry | 0 undocumented dependencies |
| G09 | Interface completeness | IF contracts for all 12 SVC families; schema valid; error/retry/idempotency fields | Interface Registry | Every IF has full contract + test |
| G10 | Data/knowledge integrity | Schema + classification + lifecycle state machine validated | Data/Knowledge Registry | State machine complete; 0 unclassified entities |
| G11 | Lifecycle completeness | 14-stage lifecycle + 12 knowledge states + failure taxonomy (§28) all mapped | Lifecycle mapping doc | Every stage/state has owner + failure path |
| G12 | Security & privacy | Threat model incl. AI-specific controls (§17); privacy controls (§18); policy set | `docs/security/threat-model.md` | All §17/§18 controls mapped or excepted |
| G13 | Safety/rights/legal | Safety cases for pilot scope; legal/privacy constraint check | Safety case docs | Pilot-scope safety cases approved |
| G14 | Validation & reproducibility | Run full test suite; reproducibility of results (seeded, deterministic) | Test Registry + CI report | All tests pass; reproducible |
| G15 | Operational readiness | Runbooks, rollback, monitoring plan exercised (rollback drill) | Ops docs + drill log | Drill passes; runbooks exist |
| G16 | Registration & approval | Register baseline; independent review; authorise | Independent review report | Independent sign-off recorded |

## 3. The 15 assessment areas (spec §22.2) — where each is covered

- UCOS constitution/foundations → G01 + context baseline.
- Existing domain systems (UJIS) → G02 + G06 + P6.
- Existing knowledge/theories/taxonomies → G03.
- Architecture/layers/components → G04 + layer mapping.
- Functional & non-functional requirements → G04.
- Business/domain/technical logic → G06/G07.
- Data/schemas/entities/relationships → G10.
- Governance/authority/permissions → G01 + Authority Registry.
- Dependencies → G08.
- APIs/interfaces/protocols → G09.
- Legal/geographic/temporal/environmental constraints → G13.
- Decisions/rejected alternatives/unresolved issues → Decision Registry + Exception Registry.
- Repositories/implementations/configs/tests/docs → G14 + repo review.
- External prior art (scientific/technical/regulatory/patent) → shared with doc 05 (prior-art search).
- Future compatibility/extension → dependency + interface versioning rules.

## 4. Status model in use

`NOT ASSESSED → IN PROGRESS → DEFECTS IDENTIFIED → READY FOR INDEPENDENT REVIEW → APPROVED BASELINE`
(`BLOCKED` at any point). Status lives in `registry/gates/` and is reported by CI.

## 5. Independence requirement

The reviewer of G16 (and of any self-approval attempt) must be independent of the
implementation team. Until such a reviewer is named, the baseline status stays
`NOT ASSESSED` — the page (`index.html`) already says this, and planning must not
contradict it.

## 6. Relationship to patent work

CACA's prior-art area (§22.2, item 14) and the patent strategy (doc 05) share one search.
Run a single prior-art search covering scientific literature + patents + regulatory docs,
and register results in both the Decision Registry (architecture) and the patent docket (doc 05).
