# Independent security review package (ISS-006)

**Status:** Internal preparation. The threat model is a draft. The repository contains 12 STRIDE-mapped threats and 4 AI-specific threats; this package does not assert that controls passed tests or that G12 passed.

## Scope and evidence index

The reviewer should assess the bounded pilot described in `docs/security/threat-model.md`: CLI; evidence, knowledge, and model registries; memory classes; pipeline stages; audit trail; and CI validation. Confirm this scope against the current architecture and actual planned implementation before review.

Required evidence:

1. Approved/current architecture and trust-boundary/data-flow diagrams.
2. Data classification, source rights, tenancy/domain boundaries, and retention/deletion rules.
3. Identity/authority model and authentication/authorization design.
4. Threat register, likelihood/impact method, control owner roles, residual risk, exception authority, and links to law/control/test IDs.
5. Secure development, dependency/model supply-chain, secret handling, vulnerability, monitoring, incident, backup, recovery, and deployment evidence applicable to pilot scope.
6. Test specifications and actual executed results, with revision, environment, command/tool, date, output, limitations, and remediation. Planned tests are not passing evidence.
7. Open assumptions, exclusions, accepted risks, and unresolved design questions.

## Threat/control/test evidence map

The threat model currently references these planned test IDs. “Specified” means the plan names a test; it does not mean the test exists or passed.

| Threat IDs | Current mapping in threat model | Evidence state / review note |
|---|---|---|
| TH-01, AI-01 | T1 and T3 related to epistemic status, simulation, and knowledge state. | Test specifications exist; execution evidence not supplied. Verify state/label behavior. |
| TH-02 | T2 and T6 evidence completeness and supersession. | Planned only; verify immutability and correction workflow. |
| TH-03 | T3 knowledge state machine. | Planned only; confirm contamination paths and quarantine semantics. |
| TH-04, AI-04 | T4 decision/authorization/execution separation. | Planned only; verify authority boundaries and identity. |
| TH-05 | T6 audit lineage. | Planned only; verify retention and deletion constraints against legal requirements. |
| TH-06 | T5 memory class isolation. | Planned only; verify at storage and interface layers. |
| TH-07 | T9 canonical uniqueness. | Planned only; validator exists, result not run here. |
| TH-08 | T10 gate mapping/halt. | Planned only; confirm runtime gate semantics are implementable and safe. |
| TH-09 | T8 context inheritance. | Planned only; verify context cannot be detached or reused out of scope. |
| TH-10, AI-03 | T7 reproducibility and model/run metadata. | Planned only; verify training-data lineage, not merely model version. |
| TH-11 | No dedicated spoofing test in T1–T10; T4 covers only part of caller/authorizer identity. | Coverage gap: specify identity impersonation/delegation/revocation tests before review closure. |
| TH-12 | Threat model mentions CI secret scanning; no CI workflow is present in this checkout. | Coverage gap: verify actual secret scanning and logging controls before claiming enforcement. |
| AI-02 | No dedicated confidence-inflation test in T1–T10. | Coverage gap: specify stage-to-stage confidence/provenance test. |

## Preliminary residual risk register

Likelihood and impact remain **not rated** because the threat model has no approved scoring method or implementation evidence. The independent reviewer must validate or replace these entries and rate residual risk using the agreed method.

| Risk | Current condition | Required decision/evidence |
|---|---|---|
| R-SEC-01 | Trust boundaries/data flows are not included in the checked-in threat model. | Produce diagrams and validate attack paths. |
| R-SEC-02 | Controls are described, but tests are specifications only; no result evidence is present. | Execute tests in identified environment and record outputs. |
| R-SEC-03 | Identity spoofing has no dedicated acceptance test. | Add and execute spoofing/delegation/revocation tests. |
| R-SEC-04 | AI confidence inflation and training provenance coverage is incomplete. | Add explicit evaluation tests and data lineage evidence. |
| R-SEC-05 | Secret scanning is claimed in prose, but CI configuration is absent from repository. | Establish and verify the actual scanning workflow before relying on it. |
| R-SEC-06 | Privacy, safety cases, and legal controls are out of scope or described as future dependencies. | Define pilot data and hazard scope; obtain separate qualified review. |
| R-SEC-07 | External reviewer and risk acceptance authorities are not appointed/identified. | Organization appoints reviewer and risk owners under formal agreement. |

## Reviewer independence and deliverable

The organization must separately appoint and contract a qualified reviewer independent of authorship/implementation. Record competence evidence, conflicts, scope, access, dates, limitations, findings, severity, remediation, residual risk, and authorized disposition. The report must explicitly state whether G12 criteria are met and what remains excluded. No sign-off is supplied by this package.

## G12 acceptance boundary

Per `registry/gates.yaml` and `plan/04-caca-assessment-plan.md`, G12 remains `NOT_ASSESSED` until security/privacy controls are mapped, evidence is produced, required tests/CI checks actually pass, and the independent review and authorized disposition are recorded. This document does not change the gate status.
