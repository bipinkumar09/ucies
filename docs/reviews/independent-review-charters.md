# Independent review charters (ISS-013)

**Appointment state:** No reviewer is named, appointed, contracted, or represented as having completed work. Security, architecture, and legal scopes are separate engagements; one review does not substitute for another. Each requires an agreement and verified independence/competence record.

## Required independent technical reviewers (PR #1)

The project owner has requested three separate technical review scopes: (1) the most senior qualified developer available for implementation and test review, (2) the most senior qualified solution architect available for architecture and scalability review, and (3) a qualified CTO for independent technical governance review. These are requested role criteria, not appointments. Each role must be filled by a verified person who did not author or implement the reviewed work, passes the conflict check, and is authorized by the organization to review it. One person may not cover multiple scopes unless the organization documents why independence and competence remain adequate; the default is three distinct reviewers.

### Senior developer reviewer

- **Objective:** Review code correctness, validation boundaries, failure handling, test coverage, maintainability, dependency/supply-chain implications, and whether implementation claims match measured evidence.
- **Required expertise:** The organization's most senior available developer with relevant production engineering experience, verified by the organization.
- **Independence/conflicts:** Must not have authored or implemented the reviewed changes and must declare reporting-line, delivery, financial, and other material conflicts.
- **Deliverable:** Commit/revision and files reviewed; methods; findings with severity; tests/evidence examined; exclusions; remediation and disposition; signed/date-stamped report.

### Solution architect reviewer

- **Objective:** Review product boundaries, domain separation, interfaces, data flows, runtime placement, scaling/extension/configuration design, resilience, and requirement traceability.
- **Required expertise:** The organization's most senior available solution architect with relevant production architecture experience, verified by the organization.
- **Independence/conflicts:** Must be separate from the author and implementation owner, with an organizational conflict disposition.
- **Deliverable:** Architecture revision and diagrams reviewed; tradeoffs and assumptions; gaps and overlaps; scalability/operability findings; decisions required; signed/date-stamped report.

### CTO technical governance reviewer

- **Objective:** Independently assess production feasibility, technical operating model, capacity and cost assumptions, technical risk ownership, and whether required engineering evidence supports the proposed release profile.
- **Required expertise:** A verified CTO or equivalent executive technical authority with relevant production accountability.
- **Independence/conflicts:** Must be separate from the authors and implementation owners for the reviewed work; disclose executive, financial, and delivery conflicts. This review does not itself authorize deployment or replace the product owner's go/no-go.
- **Deliverable:** Scope/revision reviewed; production-readiness findings; unresolved technical risks and accountable owners; decisions required; explicit recommendation; signed/date-stamped report.

## Security reviewer charter

- **Objective:** Assess the bounded pilot threat model, architecture/data flows, identities, controls, test evidence, residual risks, incident/recovery posture, and G12 evidence.
- **Required expertise:** Demonstrable security assessment experience relevant to application, data, identity, AI/model, and infrastructure scope actually present.
- **Independence/conflicts:** Declare employment, financial, authorship, implementation, and other material interests; the organization decides eligibility before access.
- **Deliverable:** Scope/revision reviewed; methods and evidence; findings/severity; assumptions/exclusions; residual risks and risk owner; remediation/conditions; explicit G12 recommendation; signed/date-stamped report.

## Architecture reviewer charter

- **Objective:** Assess bounded architecture completeness; UCOS/domain ownership; requirements-to-capability/layer/interface/test traceability; runtime ADR; failure modes; interoperability; operability; and evolution controls.
- **Required expertise:** Independent architecture experience appropriate to the declared scope and any domain boundary being assessed.
- **Independence/conflicts:** Separately documented conflict declaration and organizational eligibility determination.
- **Deliverable:** Source revisions; evaluated criteria; gaps/conflicts/overlaps; assumptions/exclusions; recommendations and required decisions; architecture baseline recommendation; signed/date-stamped report.

## Legal reviewer / patent counsel charter

- **Objective:** Within the engagement scope, review agreement/data/IP provenance, privacy/data-use and jurisdiction questions, confidentiality/disclosure controls, invention ownership/inventorship records, patent-search scope, and questions referred to counsel.
- **Required expertise:** Qualified legal practitioner/counsel for the relevant jurisdictions and subject matter; credential and engagement verified by the organization.
- **Independence/conflicts:** Conflict check, confidentiality terms, client/party identity and scope documented before disclosure of confidential materials.
- **Deliverable:** Written advice or issue list within the agreed scope, assumptions, jurisdiction, evidence reviewed, limitations, and recommended actions; signed/date-stamped by counsel as applicable.

## Common appointment and closure record

For each reviewer separately record: reviewer identity and organization; qualification evidence; engagement ID; agreement status; conflicts and disposition; scope/version; evidence access; start/end; methods; report reference; findings; response/remediation; residual risk; closure authority; and final disposition. Keep confidential advice/reports in the approved restricted store and expose only controlled references in the public repo.

A draft charter is not an appointment. A reviewer cannot be presumed independent because they are external, and the authors cannot certify their own work as independent.
