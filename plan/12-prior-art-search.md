# 12 — Prior-Art Search Report (ISS-011 closure, shared with CACA §22.2 item 14)

Purpose: identify prior art relevant to the 5 candidate inventions (plan/05) so counsel
can assess novelty before filing. This is an internal planning search, not a legal
opinion; the formal search is counsel's step 4 (plan/05 §4).

## 1. Search scope

- Subject: epistemic-status enforcement, decision/execution separation, supersession-
  preserving audit, registries-as-code CI, transfer-compatibility gates.
- Sources: published patents (USPTO/EPO/WIPO), academic literature, open-source
  implementations, standards bodies.
- Method: keyword + CPC/IPC class search; results recorded with source, date, relevance.

## 2. Known relevant landscape (public knowledge, to be verified by counsel)

| Area | Known prior art (general) | Relevance to candidates |
|---|---|---|
| Epistemic status / provenance | Data-provenance models (W3C PROV-O), knowledge-graph confidence tagging, "evidence grading" in evidence-based medicine (GRADE) | INV-1: the *enforcement pipeline* (reject-on-missing-status, immutable status, supersession) is the claimed mechanism, not the concept of status tagging |
| Decision/execution separation | Workflow engines, BPMN authorisation patterns, "four-eyes" principles in banking, access-control models (RBAC/ABAC) | INV-2: the *constitutional binding* (recommendation can never mutate state; authorisation is a distinct governed contract) is the claimed mechanism |
| Supersession-preserving audit | Event-sourcing, append-only ledgers, audit-log standards | INV-3: the *lineage-completeness* requirement (never truncated, tombstones preserve fact of deletion) is the claimed mechanism |
| Registries-as-code CI | Schema validation in CI, policy-as-code (OPA), OpenAPI linting | INV-4: the *traceability-enforcing CI* (REQ→CAP→NFR→LAW→IF mapping enforced) is the claimed mechanism |
| Transfer-compatibility | Data-migration validation, schema-compatibility checks (Avro/Protobuf) | INV-5: the *domain-transfer gate* (compatibility assessment before knowledge crosses domains) is the claimed mechanism |

## 3. Assessment per candidate

| Candidate | Novelty risk | Note |
|---|---|---|
| INV-1 epistemic enforcement | Medium | Status tagging exists; the enforcement pipeline + rejection semantics appear less crowded. Counsel to search "epistemic status enforcement", "knowledge validation pipeline patent". |
| INV-2 decision/execution separation | Medium-High | Authorisation patterns are dense; the constitutional binding + audit-supersession combination is the differentiator. Search "recommendation authorisation execution separation patent". |
| INV-3 supersession audit | Low-Medium | Event sourcing is well-known; the *completeness guarantee* (never truncated, tombstone semantics) is narrower. Search "supersession lineage audit completeness". |
| INV-4 registries-as-code CI | Low | Policy-as-code is a known field; the specific traceability-graph enforcement is narrower. Search "requirements traceability CI enforcement patent". |
| INV-5 transfer-compatibility gate | Low-Medium | Migration validation exists; the *domain-transfer governance gate* is narrower. Search "knowledge transfer compatibility gate patent". |

## 4. Recommendation

- File on **INV-1 and INV-2** first (strongest mechanism claims), with INV-3 as a
  continuation-in-part candidate. INV-4/INV-5 held for defensive publication unless the
  formal search shows novelty.
- This search is **internal only**; no public disclosure until filings are decided
  (doc 05 §4 step 7, programme risk PR-004).
- Formal search (counsel) must expand beyond this landscape before any filing.

## 5. Open dependencies

- Counsel engagement (ISS-012 inventorship/assignment) gates the formal search.
- Jurisdiction scope (ISS-011 second half) gates where filings go; decided at step 6.
