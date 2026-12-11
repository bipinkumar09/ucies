# UCIES — Universal Compute Intelligence Enforcement System

**Governed reference architecture for domain-independent intelligence infrastructure.**

## Overview

UCIES Ω∞ implements a constitutional governance framework for intelligence systems:
- **36 Constitutional Laws** (LAW-001..036) — 15 mechanism-backed with enforcement controls, 21 principle-only
- **14 Epistemic Statuses** — mandatory status on every acquired item (OBSERVED, REPORTED, SIMULATED, UNKNOWN, etc.)
- **13 Knowledge States** — legal transitions only (NEWLY_ACQUIRED → UNDER_ASSESSMENT → VERIFIED → ACCEPTED_WITHIN_SCOPE → DEPRECATED → SUPERSEDED → RETRACTED, plus DISPUTED, CONTRADICTED, EXPIRED, WITHDRAWN, REJECTED, NOT_APPLICABLE as terminal/alternate paths)
- **7 Memory Classes** — MEM-W, MEM-E, MEM-K, MEM-M, MEM-D, MEM-P, MEM-U with no cross-class joins (LAW-034)
- **16 CACA Gates** (G1..G16) — independent assessment framework before baseline approval
- **35 Capabilities** (CAP-001..035), **12 Service Families** (SVC-001..012), **22 Cross-cutting Controls** (XCTL-001..022)
- **Authority Levels A0–A7** — A4 pilot ceiling = recommendation only

## Phase-Gated Methodology

| Phase | Name | Exit Criterion |
|-------|------|----------------|
| P0 | Context Assimilation | Context baseline committed; ADR-001/002 recorded |
| P1 | Ownership & Boundaries | CACA G05 passed |
| P2 | Requirements, Layers, Interfaces | G04/G08/G09 passed |
| P3 | Security/Privacy/Safety Design | G12/G13 passed |
| P4 | Foundational Services | All P4 module tests pass |
| P5 | Bounded Pilot (10 Tests) | G14 passed (T1–T10 pass) |
| P6 | Domain Integration (UJIS) | G10 passed |
| P7 | Independent CACA Assessment | 16 gates passed/excepted |
| P8 | Controlled Release | Deployment authorised |
| P9 | Controlled Expansion | New domain independently assessed |

## Quick Start

```bash
# Install
pip install -e ".[dev]"

# Run tests
python -m pytest -q

# Validate registries
python scripts/validate_registries.py

# Check conformance
python scripts/check_conformance.py tests/fixtures/

# Task tracker
python scripts/task_tracker.py summary
```

## Project Structure

```
├── contracts/           # JSON Schemas (epistemic-status, knowledge-state, gates, memory-class)
├── docs/                # ADRs, threat model, decisions
├── plan/                # Phase plans, gap analysis, CACA assessment
├── registry/            # YAML registries (laws, gates, capabilities, services, etc.)
├── scripts/             # CI validation, conformance checker, task tracker
├── src/ucies/           # Core package (models, enforce, gates, ujis_stub)
├── tests/               # Test suite + fixtures
└── .github/workflows/   # CI pipeline
```

## Current Status

- **Runtime**: Python 3.12+ (ADR-001 accepted)
- **Tests**: 81/81 passing
- **Registry Validation**: 0 failures
- **Conformance Check**: passing
- **Implementation**: Phase P4 in progress

See [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md) for detailed task breakdown.