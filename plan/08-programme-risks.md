# 08 — Programme Risk Register (ISS-020 closure)

Programme-level risks (project execution), distinct from the capability Risk Registry
(registry/risk/, which tracks per-capability hazards). Same honesty rule: every risk has
an owner, a mitigation, and a trigger that forces action.

| ID | Risk | Likelihood | Impact | Mitigation | Trigger → action | Owner |
|---|---|---|---|---|---|---|
| PR-001 | T0 never starts (ISS-008/009/021 unanswered) | High | Programme stalls entirely | Escalate to founder weekly until answered | No answer in 2 wks → pause all P-track work, replan | Founder |
| PR-002 | Full spec (ISS-001) never supplied | Medium | P1 stalls; capabilities stay names-only | Request in writing; proceed with framework-only registries as interim | 4 wks without spec → mark ISS-001 BLOCKED-EXTERNAL, proceed with partial | Founder |
| PR-003 | Scope creep ("add more capabilities") | High |violates Law-036 assessment supremacy; dilutes pilot | CACA gate G04 freezes REQ baseline; new ideas go to Exception Registry with expiry | Any new REQ after P2 freeze → exception process only | Architect |
| PR-004 | Patent disclosure before filing | Medium | Loses patent rights in most jurisdictions | Disclosure check is a P8 gate item; repo stays internal until filings | Any public talk/release before P8 → stop, assess, file first | Founder + counsel |
| PR-005 | No independent CACA reviewer (ISS-013) | Medium | G16 blocked; baseline stays NOT ASSESSED | Name reviewer at P3, not P7 | P3 ends without reviewer → escalate, delay P7 | Founder |
| PR-006 | Security review skipped to save time | Medium | Unreviewed controls reach P8 | Security review is a P3 exit criterion, not optional | P3 ends without review → P8 blocked | Security reviewer |
| PR-007 | Pilot tests T1–T10 become happy-path-only | Medium | Pilot proves nothing about integrity (spec §30.1) | Each test must fail on a naive build; CI enforces failure-injection | Any T-test passing without its failure case → reject | Engineer |
| PR-008 | UJIS stub (ISS-010) becomes permanent | Medium | Domain boundary never truly validated | Exception Registry entry with expiry; P6 must re-run against real APIs | Expiry reached without real APIs → P6 marked incomplete | Architect |
| PR-009 | Budget overrun at P8 infrastructure | Low | Spend beyond envelope | Cost decided at P8 gate with a written estimate | Estimate > envelope → founder decision required | Founder |
| PR-010 | Solo-founder bottleneck (all decisions) | High | Decisions queue behind one person | Delegate within delegated authority (Authority Registry); document delegation | Any decision waiting > 1 wk → escalate or delegate | Founder |

## Review cadence

- Weekly during P0–P2 (the highest-uncertainty phase).
- At each phase gate thereafter.
- Any PR trigger firing is recorded in the Change Registry (registry/change/).

## Relation to other registers

- Capability hazards → `registry/risk/` (P2+, per doc 02 §3.12).
- Gate exceptions → `registry/exception/` (doc 04 §2).
- Decisions taken here → `docs/decisions/` ADRs (doc 02 §3.16).
