# Identity and authority model (ISS-008)

**Status:** Proposed design baseline based on the owner's approved identity classes. No named person, organisation, service principal, AI agent, reviewer, or counsel is assigned by this document. The actual constitutional and identity authorities must be reconciled against UCOS before approval.

## Identity classes

| Class | Represents | Canonical registration | Required authority controls |
|---|---|---|---|
| Named human owner | A real person accountable for a role or decision. | Verified human identity reference; name is added only after formal assignment. | Strong authentication; role and scope; separation of duties; approval record; succession; joiner/mover/leaver; emergency revocation. |
| Organisational owner | A legal or organizational entity accountable for an asset, service, obligation, or risk. | Verified entity identifier and authority evidence. | Delegation to accountable human roles; contract/signatory authority; scope; audit; entity lifecycle. |
| Service identity | A workload or machine principal. | Unique workload/environment principal; never a human name. | Least privilege; managed credentials; rotation; workload binding; limited delegation; monitoring; immediate revocation. |
| AI-agent identity | A governed agent acting under explicit delegation. | Unique agent principal and immutable model/agent version reference. | Sponsoring human role and organisational owner; purpose, resource and time bounds; tool/data allowlist; human approval for consequential actions; auditable tool calls; stop and revoke control; no self-granted authority. |

## Role register (assignments intentionally blank)

| Role | Identity class | Assignment state | Scope |
|---|---|---|---|
| Constitutional authority | Organisation | Unverified | Constitutional rules, hierarchy, adoption, amendments and exceptions (canonical UCOS source required). |
| Product owner | Human + organizational sponsor | Unassigned | Product purpose, scope and prioritization within delegated authority. |
| Architecture authority | Human/organization | Unassigned | Architecture baseline and interface decisions within constitutional boundaries. |
| Capability owner | Human/organization | Unassigned per capability | Capability definition, exclusions, requirements and tests. |
| Service owner | Human/organization | Unassigned per service | Service contract, operation and retirement. |
| Domain owner | Organization + accountable human role | Unverified | Canonical domain knowledge, logic, acceptance and decision authority. |
| Security authority | Human/organization | Unassigned | Security policy and residual-risk acceptance. |
| Independent security reviewer | External human/organization | Not appointed | Independent security assessment under separate agreement. |
| Independent architecture reviewer | External human/organization | Not appointed | Independent architecture assessment under separate agreement. |
| Senior developer reviewer | Human independent from authors/implementers | Requested; not appointed | Independent code, test, and implementation-evidence review; seniority and conflicts verified by organization. |
| Solution architect reviewer | Human independent from authors/implementers | Requested; not appointed | Independent architecture, scalability, and operability review; seniority and conflicts verified by organization. |
| CTO technical governance reviewer | Human executive independent from authors/implementers | Requested; not appointed | Independent production-feasibility and technical-risk review; does not itself authorize release. |
| Independent legal reviewer / patent counsel | External human/organization | Not appointed | Legal scope and advice under separate agreement. |
| Service principals | Service | None registered | Workload-specific scopes only after implementation design. |
| AI-agent principals | AI agent | None registered | Task-specific, delegated scope only after model and tool controls are approved. |

## Authorization model

Every authorization decision is recorded as `principal + action + resource + purpose + context + delegation chain + policy version + decision evidence`. Authentication proves the principal presented a credential; it does not prove that the principal has authority. Recommendations remain advisory. Decision, authorization, and execution are separate permissions and records. Deny by default when authority, context, purpose, or policy is missing.

## Lifecycle and emergency access

Create, activate, review, suspend, revoke, and retire each identity through an auditable lifecycle. Changes in role or affiliation require permission review. Delegations are purpose-limited, time-limited, and revocable. Emergency access requires a defined trigger, short expiry, explicit approver where feasible, complete audit, and after-action review. Succession changes the accountable identity only through an authorized transfer; it does not silently transfer historical accountability.

## Required evidence before ISS-008 acceptance

- Canonical UCOS identity and authority rules with revision reference.
- Confirmed organizational owner and accountable human role assignments.
- Identity IDs and verification evidence for assigned principals (kept in the approved protected system).
- Role/action/resource policy and segregation-of-duties review.
- Lifecycle, credential, delegation, revocation, succession, and emergency-access test evidence.
- Approval by the designated authority.

No actual identity or appointment is asserted here.
