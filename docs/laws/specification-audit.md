# Constitutional law specification audit (ISS-003)

**Source:** `index.html` §21 states that all 36 laws are proposed until UCOS formally adopts them and lists the required specification fields. `registry/laws.yaml` has 15 entries with initial definitions/control IDs and 21 `principle_only` entries. This audit distinguishes content states; it does not promote a proposal to law.

## Required fields and current evidence

| Required field from index.html §21 | 15 initial entries in `registry/laws.yaml` | 21 remaining entries |
|---|---|---|
| Canonical name/ID | Present in registry; canonical authority still to confirm. | Present in registry and source index. |
| Definition and purpose/applicability | Initial definition present; purpose/scope is not consistently complete. | Candidate draft in `docs/laws/21-proposed-law-specifications.md`; derived from names, not adopted source. |
| Responsible authority | Not fully assigned; UCOS is intended authority but repository/authorized body unverified. | Same; pending source-owner confirmation. |
| Mandatory/prohibited behavior | Partial in existing definitions; not uniform across all 15. | Proposed for all 21 in draft document. |
| Technical/organizational enforcement | Control IDs listed, but implementation/ownership evidence is not attached. | Candidate control descriptions proposed; no canonical EC IDs or approved controls. |
| Evidence/audit requirements | Partial in definitions; must be normalized and linked. | Proposed evidence expectations; no executed evidence. |
| Testable acceptance criteria | `plan/10-pilot-test-specs.md` specifies T1–T10, but not every law has a validated one-to-one mapping; tests have not been run in this task. | Proposed criteria included; no Test Registry IDs or executed tests. |
| Exception/exemption authority | Not consistently specified. | Shared governance proposal only; no exception authority confirmed. |
| Conflict hierarchy | Not consistently specified; actual UCOS hierarchy absent. | Explicitly pending canonical UCOS hierarchy. |
| Violation handling | Partial in controls/threat model; must be standardized by authority. | Proposed fail-safe handling, subject to review. |
| Review/amendment procedure | Not consistently specified; no adoption record. | Shared review/amendment proposal; approval and registry process pending. |

## Initial 15 entries and planned test crosswalk

| Law | Registry control | Closest planned verification in `plan/10-pilot-test-specs.md` | Evidence state |
|---|---|---|---|
| LAW-003 Epistemic Integrity | EC-003 | T1 | Test specified; not executed here. |
| LAW-006 Evidence Integrity | EC-006 | T2 | Test specified; not executed here. |
| LAW-007 Reality Distinction | EC-007 | T1; simulation behavior also touches T3 | Test specified; full coverage needs review. |
| LAW-010 Context Integrity | EC-010 | T8 | Test specified; not executed here. |
| LAW-015 Knowledge Continuity | EC-015 | T6 | Test specified; not executed here. |
| LAW-016 Non-Contamination | EC-016 | T3 and merge/state behavior | Mapping is indirect; needs dedicated acceptance review. |
| LAW-019 Simulation Separation | EC-019 | T1/T3 | Mapping is partial; needs dedicated scope/retrieval test. |
| LAW-020 Reproducibility | EC-020 | T7 | Test specified; training-data lineage needs separate evidence. |
| LAW-021 Reversibility | EC-021 | T8 | Test specified at lifecycle level; compensating action details need review. |
| LAW-024 Accountability | EC-024 | T4 | Test covers some identity/authorization behavior; complete write-path coverage not shown. |
| LAW-030 Constitutional Supremacy | EC-030 | T10 | Test specified; constitutional review/rehabilitation authority needs review. |
| LAW-033 Canonical Uniqueness | EC-033 | T9 | Validator exists; run result not produced here. |
| LAW-034 Responsibility Separation | EC-034 | T4/T5 | Tests specified; not executed here. |
| LAW-035 Registration Integrity | EC-035 | No direct test uniquely named | Coverage gap: define registration gate test. |
| LAW-036 Assessment Supremacy | EC-036 | T10 | Test specified; no gate evidence or pass asserted. |

## Runtime implementation state

`src/ucies/enforce.py` reports two separate facts: `predicate_passed` is the raw local condition; `candidate_passed` is exposed only when the implementation map says a partial or internal control exists; `passed` requires a verified implementation plus adopted law and adopted registry states. No law is currently marked `verified`, and the registry-wide state remains `partially-specified; adoption-pending`.

The implementation map currently marks only LAW-003, LAW-006, and LAW-010 as `partial`; those predicates cover limited local checks and do not authorize operations. LAW-015 has only a helper-level lineage-link predicate; it remains `not_implemented` because the in-memory model cannot establish durable historical retention. Accountability (LAW-024), responsibility separation (LAW-034), and assessment supremacy (LAW-036) are now explicitly `not_implemented`: caller/interface strings, memory-class equality, and gate fields do not authenticate identities, enforce storage authorization, or authenticate reviewer/evidence references. All other laws remain `not_implemented` in the runtime map. A raw predicate match for one of those laws is not evidence of control coverage.

### Legacy helper mapping correction

Only helpers with a clearly corresponding canonical registry definition emit a `LAW-###` result. Legacy checks whose meaning differs from the registry now emit explicitly named `CONTROL-*` results and cannot become candidate or operative law passes. Examples include owner-presence (`LAW-001`), identity-presence (`LAW-002`), status immutability (`LAW-004`), acquisition metadata (`LAW-008`), completeness labels (`LAW-019`), single-owner count (`LAW-033`), and cross-domain helpers (`LAW-031/032`). Cross-class equality alone similarly emits `CONTROL-SAME-CLASS-ACCESS`, not LAW-034. LAW-024 and LAW-036 retain their canonical IDs but fail closed because their current APIs lack authenticated principal, reviewer, and evidence data. Function names remain for source compatibility; the result ID is the authoritative mapping signal. These local checks still require a reviewed control definition and canonical mapping before adoption.

## Acceptance work remaining

1. Review the 21 drafts with the verified constitutional authority and specialist security, privacy, safety, and legal roles.
2. Normalize the full required schema for all 36 laws; separate the proposal text from adopted canonical text.
3. Assign canonical enforcement IDs and owners only after authority confirmation.
4. Map every law to one or more controls, requirements, evidence items, and test IDs; close uncovered cases such as LAW-035 and indirect mappings above.
5. Execute approved tests in a declared environment; record results, scope, limitations, and remediation.
6. Record exception authority, conflict precedence, violation, and amendment procedures from the authoritative UCOS source.
7. Obtain formal adoption and registration evidence separately. Until then the 36 remain proposed and ISS-003 remains open/in progress.
