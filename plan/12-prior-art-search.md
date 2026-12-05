# 12 — Internal prior-art landscape (ISS-011)

**Status:** Preliminary internal landscape only; not a reproducible search report, formal prior-art search, patentability assessment, or legal opinion. The current repository record contains candidate categories and search ideas but no source-by-source query log, citations, dates, result records, or counsel validation. Do not describe the formal search as completed.

## 1. Candidate scope from `plan/05-patent-strategy.md`

The following are technical concepts proposed for counsel/inventor evaluation, not findings of novelty or patentability:

| Candidate | Proposed mechanism to investigate |
|---|---|
| INV-1 | Epistemic-status enforcement pipeline. |
| INV-2 | Decision/authorization/execution separation with typed authority objects. |
| INV-3 | Cross-domain transfer compatibility gate. |
| INV-4 | Append-only audit with supersession-preserving correction. |
| INV-5 | Registry-as-code traceability with CI-enforced uniqueness/traceability. |

The prior planning request also asks counsel to examine invention-family slots A–H. Those are intake slots in `plan/13-patent-counsel-handoff.md`; the current repository identifies only five candidates and provides no inventor disclosure establishing eight families.

## 2. Prior-art categories to investigate

These categories are leads from the internal planning notes and must be verified with actual references and counsel:

- Data provenance, epistemic status, evidence grading, and knowledge-graph confidence.
- Workflow engines, IAM, access control, and separation of recommendations from execution.
- Event sourcing, append-only ledgers, audit logging, tombstones, and supersession lineage.
- Schema/policy validation, requirements traceability, and registries-as-code in CI.
- Domain adaptation, transfer learning, schema compatibility, and cross-domain governance.

The existing notes mention W3C PROV-O, GRADE, BPMN, RBAC/ABAC, event sourcing, policy-as-code, OpenAPI validation, and Avro/Protobuf as examples. No primary references, versions, query results, or relevance analysis are recorded here; counsel/researcher must verify and cite them.

## 3. Formal search log template

For each query/source record: search ID; candidate family; database/source and access date; exact query and classification codes; date range/jurisdiction; filters; result count; relevant result citation/publication number/URL; publication date; claim/feature mapping; relevance rationale; limitations; reviewer; and saved evidence reference. Preserve negative results and search limitations.

## 4. Counsel-dependent questions

- What search scope covers relevant patent, scientific, standards, open-source, and regulatory material?
- What written search assessment and limitations apply to each inventor-supported family?
- What jurisdiction and disclosure deadlines apply based on verified dates?
- How should Indian Patents Act Section 3(k) be assessed for any proposed software-related claims? This is a question for qualified counsel, not a conclusion here.
- Does the actual disclosure raise unity-of-invention concerns? What should be separated, if anything?
- What should be filed, published defensively, kept confidential, or not pursued?

See `plan/13-patent-counsel-handoff.md` for the intake package. Formal search, legal assessment, filing decisions, and written counsel advice remain external work.
