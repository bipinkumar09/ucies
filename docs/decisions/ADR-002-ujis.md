# ADR-002 — UJIS Integration Approach (ISS-010 closure)

Date: YYYY-MM-DD · Status: PROPOSED · Deciders: Founder

## Context

UCIES must integrate with UJIS as the first domain tenant (P6). The architecture requires a decision on how UJIS identity/authorisation APIs are accessed:

- **Real UJIS APIs**: UCOS/UJIS repositories supply actual identity/authorisation services
- **Local Stub**: Interim stub implementation with Exception Registry entry + expiry date

Per spec §13, the authority model (A0–A7) requires UCOS-governed identity/authorisation layer. If real APIs are not available by P0 close, a stub with explicit exception is required.

## Decision

**TBD — Founder to decide**

Options:
- [ ] Real UJIS APIs (requires ISS-021: UCOS/UJIS repos supplied)
- [ ] Local stub + Exception Registry entry (expiry: ___________)

If stub: Exception Registry entry ID: ___________

## Consequences

- Positive: ___________
- Negative: ___________
- Reversal: ___________

## Compliance

- ADR recorded in Decision Registry
- Exception Registry entry created if stubbed (with expiry)
- CI fails build on exception expiry
- G02 (Context assimilation) blocked until resolved