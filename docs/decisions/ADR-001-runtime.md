# ADR-001 — Runtime / Language Choice (ISS-009 closure)

Date: 2026-12-07 · Status: ACCEPTED · Deciders: Founder + Engineer

## Context

The UCIES P4 foundational services require a runtime decision before implementation can begin. The architecture (plan/03 §22) lists candidates:

- **Python 3.12+**: Research velocity, rich ecosystem, matches current prototype
- **UCOS runtime**: If UCOS declares a mandated runtime (per ISS-008)
- **Other**: Go, Rust, TypeScript — only if justified by specific capability requirements

This decision affects: packaging, CI/CD, type checking, dependency management, team hiring, and all P4+ code.

## Decision

**Python 3.12+** (pilot velocity; matches existing prototype)

Rationale: Existing prototype and test suite already use Python 3.12+. UCOS has not declared a mandated runtime (ISS-008 open). Python ecosystem provides rapid iteration for pilot phase; can be revisited for production hardening if UCOS mandates otherwise.

## Consequences

- Positive: Immediate P4 start; zero migration cost; rich typing/linting ecosystem (ruff, mypy, pytest); aligns with current CI
- Negative: If UCOS later mandates different runtime, migration required (mitigated: UCIES is language-agnostic at contract layer)
- Reversal: Re-evaluate at G15 (deployment authorisation) if UCOS runtime declared

## Alternatives Rejected

- UCOS-mandated runtime: Not declared (ISS-008 open)
- Go/Rust/TypeScript: No capability-specific justification for pilot; adds complexity without benefit

## Compliance

- ADR recorded in Decision Registry
- CI/CD configured for Python 3.12+
- All P4 code uses Python 3.12+