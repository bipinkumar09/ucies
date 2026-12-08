# ADR-004 — Pilot language and accessibility scope (ISS-018 closure)

Date: 2026-12-05 · Status: ACCEPTED (explicit decision, not silence) · Deciders: founder placeholder (ISS-008)

## Context

No i18n or accessibility requirement appears in the spec. Leaving this undefined would
be a silent gap — the exact failure mode this planning suite exists to prevent.

## Decision

1. **Language:** pilot operates in **English only**. All registry content, CLI output,
   audit records and documentation are English. This is recorded here so it is an
   explicit scope decision, not an oversight.
2. **i18n:** deferred to post-pilot. Any future locale support is a new requirement
   through the REQ process with its own registry entries and assessment.
3. **Accessibility:** pilot CLI output must be **plain-text-readable** (no colour-only
   signalling, no screen-dependent formatting). This is the minimum accessibility
   commitment for a CLI pilot: output is pipeable, greppable, and readable without a
   graphical environment. Full accessibility (screen-reader semantics etc.) applies only
   when a UI exists post-pilot.
4. **Number/date formats:** ISO 8601 dates, UTC timestamps, decimal numbers with
   explicit precision (e.g. confidence "0.85" not "~85%"). Deterministic formatting is
   a reproducibility requirement (Law-020), so it is recorded here as binding.

## Consequences

- Positive: no i18n infrastructure cost in pilot; explicit record prevents silent gaps.
- Negative: non-English stakeholders cannot use the pilot; accepted for pilot scope,
  revisable post-pilot.
