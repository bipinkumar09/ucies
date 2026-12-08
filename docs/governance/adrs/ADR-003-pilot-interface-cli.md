# ADR-003 — Pilot interface is CLI-first (ISS-016 closure)

Date: 2026-12-05 · Status: ACCEPTED (provisional, revisable at P5) · Deciders: founder placeholder (ISS-008)

## Context

Spec requires governed, auditable operation but does not mandate a UI. A pilot UI would
add a presentation layer that must itself be registered, owned, assessed — cost without
pilot value. The pilot's purpose (plan/03 §5) is to prove integrity mechanisms, not UX.

## Decision

The pilot operates through a **CLI interface** with structured (JSON) output:

1. CLI commands map 1:1 to governed interface calls (each command = one interface call
   with caller identity, authorisation check, audit record).
2. No web UI, no dashboard, no presentation layer in pilot scope.
3. CLI is registered as an element in the Interface Registry with its own owner.
4. All CLI actions produce the same audit records as any other interface — no special
   path.

## Consequences

- Positive: zero UI surface to assess; CLI is testable in CI; satisfies T-tests directly.
- Negative: no visual demonstration for stakeholders; mitigated by JSON export of audit
  records (export_for_audit contract, plan/09 §3).
- Reversal: a pilot UI may be added post-pilot as a new capability through the full
  registration process (never as a bolt-on).

## Alternatives rejected

- Web UI in pilot: adds unregistered surface, delays P4, violates scope discipline.
- No interface at all (library-only): fails "operable element" requirement; every element
  must be exercisable through a governed contract.
