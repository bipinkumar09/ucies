# 07 — Timeline & Budget (ISS-014 closure)

Honest planning artefact: dates are **relative to a declared start** (T0), not calendar
dates, because T0 depends on ISS-008/009/021 (blocked on founder input). Budget figures
are planning envelopes, not commitments; actual spend is decided at each phase gate.

## 1. Phase timeline (relative to T0)

| Phase | Window | Key deliverable | Gate |
|---|---|---|---|
| P0 | T0 → T0+2w | Context baseline, ADRs DEC-001/002, ownership.yaml seeded | ISS-008/009/021 answered |
| P1 | T0+2w → T0+6w | Capability/service/law registries enumerated; ownership CI green | G05 |
| P2 | T0+6w → T0+12w | REQ baseline v1, IF contracts, layer mapping | G04/G08/G09 |
| P3 | T0+12w → T0+16w | Threat model, safety cases, policy set, patent disclosures | G12/G13 |
| P4 | T0+16w → T0+24w | Foundational services (evidence/knowledge/model), tests | G14 partial |
| P5 | T0+24w → T0+32w | Pilot: 14-stage pipeline, T1–T10 automated | G14 |
| P6 | T0+32w → T0+38w | UJIS domain integration (or stub per ISS-010) | G10 |
| P7 | T0+38w → T0+44w | Full CACA execution, independent review | G16 |
| P8 | T0+44w → T0+48w | Controlled release, rollback drill | Deployment authorised |
| P9 | T0+48w → | Second domain tenant | New domain assessed |

**Critical path:** source/context and ownership decisions → P1→P2→P4→P5→P7. The hybrid
placement policy is a planning default (ADR-006); P0 still depends on actual identity
assignments and canonical UCOS/UJIS sources. Patent filings (doc 05) run parallel P2–P3 and
must complete **before any public disclosure** (P8 gate includes a disclosure check).

## 2. Budget envelopes (planning only)

| Workstream | Envelope | Notes |
|---|---|---|
| Planning & registries (P0–P2) | Founder time + 1 architect | Docs-as-code; no runtime spend |
| Security review (P3) | External reviewer, ~1–2 wks | Required before P8 per doc 04 §5 |
| Pilot build (P4–P5) | 1–2 engineers, 8 wks | Minimal stack; no cloud spend in pilot |
| CACA independent review (P7) | External reviewer, ~2 wks | Independence rule (spec §22.5) |
| Patent (P2–P3 filings) | Counsel: drafting + filing, 3 inventions | Jurisdiction scope decided at step 6 (ISS-011) |
| Infrastructure (P8+) | Single-node hardened deployment | Cost decided at P8 gate, not before |

## 3. Resourcing roles (named roles, identities = ISS-008)

| Role | Count | Phase span |
|---|---|---|
| Founder / product owner | 1 | All |
| Architect | 1 | P0–P7 |
| Engineers | 1–2 | P4–P9 |
| Security reviewer (external) | 1 | P3, P8 |
| CACA independent reviewer (external) | 1 | P7 |
| Patent counsel (external) | 1 | P2–P3, then as needed |

## 4. Schedule risks

- **T0 remains unconfirmed** until actual ISS-008 authorities are assigned and ISS-021
  canonical sources are supplied. ISS-009 has a hybrid design default, but no approved
  workload/deployment baseline exists.
- **ISS-001 (full spec)** gates P1; if the untruncated spec is not supplied, P1 cannot
  enumerate the 35 capabilities and the critical path stalls at T0+6w.
- Patent filings are deadline-driven (12-month priority year); slippage in P2 delays
  filings, which delays any public activity.
