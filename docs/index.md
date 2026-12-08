# UCIES Ω∞ Constitutional Governance Framework

**Production-ready constitutional governance for intelligence systems**

---

## What is UCIES?

UCIES (Universal Constitutional Intelligence Enforcement System) Ω∞ is a **constitutional governance framework** that enforces 36 constitutional laws across intelligence systems through 16 CACA (Constitutional Assessment & Compliance Automation) gates. It provides:

- **Constitutional Compliance**: 15 mechanism-backed laws enforced at every entry point
- **Governed Operations**: All operations pass through CACA gates with law mapping
- **Audit Trail**: Complete provenance chain with append-only evidence stores
- **Assessment Supremacy**: Constitutional halt (LAW-030) + review lift (LAW-036)
- **Authority Boundaries**: A0-A7 levels with A4 recommendation ceiling

## Key Features

| Feature | Description |
|---------|-------------|
| **36 Constitutional Laws** | 15 mechanism-backed, 21 principle-only |
| **16 CACA Gates** | G1-G16 with law mappings per `registry/gates.yaml` |
| **7 Memory Classes** | MEM-W/E/K/M/D/P/U with isolation guarantees |
| **14 Epistemic Statuses** | EXPERIMENTALLY_VALIDATED, THEORETICAL, SPECULATIVE, etc. |
| **13 Knowledge States** | PROPOSED, VALIDATED, ACCEPTED, REJECTED, etc. |
| **Authority Levels A0-A7** | A4 = recommendation ceiling; A5+ required for reviews |

## Quick Links

- [Quickstart Guide](getting-started/quickstart.md) - Get running in 5 minutes
- [Architecture Overview](architecture/overview.md) - System design and concepts
- [Assessment Pipeline](assessment/overview.md) - CACA gates and evaluation
- [REST API Reference](interfaces/rest-api.md) - OpenAPI specification
- [Runbooks](operations/runbooks/constitutional-halt.md) - Operational procedures

## Installation

```bash
# Docker (recommended)
docker run -d -p 8000:8000 ghcr.io/echelonx-ventures/ucies:latest

# Kubernetes
kubectl apply -k k8s/overlays/prod

# Python SDK
pip install ucies
```

## Constitutional Guarantees

```mermaid
graph TD
    A[Operation Request] --> B{Governed Interface}
    B --> C[CACA Gate Evaluation]
    C --> D{All Gates Pass?}
    D -->|Yes| E[Execute Operation]
    D -->|No| F[Constitutional Halt - LAW-030]
    F --> G[A5+ Review Required]
    G --> H{Review Decision}
    H -->|APPROVE| E
    H -->|CONDITIONAL| I[Remediation Plan]
    H -->|REJECT| J[Operation Denied]
```

## Project Status

| Phase | Status | Description |
|-------|--------|-------------|
| P0-P3 | ✅ Complete | Specification, Ontology, Requirements, Test Harness |
| P4 | ✅ Complete | Foundational Services (Stores, Enforcement, Gates, CLI) |
| P5 | ✅ Complete | Pilot Interfaces (REST API, SDK, UJIS Stub) |
| P6 | ✅ Complete | CACA Assessment Pipeline (8 modules) |
| P7 | 🟡 In Progress | Legal Framework & Patent |
| **P8** | **✅ Complete** | **Production Infrastructure (K8s, Observability, CI/CD)** |
| P9 | 🟡 Next | Go-to-Market & Ops |

## License

Dual license: AGPL-3.0-or-later (open source) + Commercial license available.

---

*Built with zero patches, zero shortcuts, zero bypasses — production-grade from day one.*
