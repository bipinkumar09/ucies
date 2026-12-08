# Contributing to UCIES Ω∞

Thank you for contributing to the UCIES Constitutional Governance Framework. This document outlines the contribution process, standards, and constitutional requirements for all contributors.

---

## Constitutional Contribution Requirements

**All contributions must comply with UCIES Constitutional Laws.** Before submitting:

1. **LAW-001/LAW-002**: All code changes must have complete provenance — signed commits, traceable to issue/PR
2. **LAW-003/LAW-004**: Changes must be reproducible — CI must pass, tests must be deterministic
3. **LAW-007/LAW-008**: No epistemic shortcuts — no AI-generated code without human review
4. **LAW-011/LAW-012**: Full audit trail — conventional commits, descriptive PRs
5. **LAW-025/LAW-026**: Governance compliance — follow the process below

---

## Contribution Process

### 1. Issue First
- Open an issue for any non-trivial change
- Use issue templates: `bug_report`, `feature_request`, `constitutional_change`
- Constitutional changes (laws, gates, authority) require **A6+ approval** before implementation

### 2. Branch & Develop
```bash
# Branch naming
git checkout -b <type>/<issue-number>-<short-description>
# Types: feat, fix, docs, refactor, chore, constitutional
```

### 3. Code Standards
- **Python**: Black (88 char), Ruff, mypy strict, 90%+ coverage
- **Type hints**: Required on all public APIs
- **Tests**: Unit + integration for new features
- **Documentation**: Update relevant docs in same PR

### 4. Constitutional Gates (Pre-Merge)
Every PR must pass:

| Gate | Check |
|------|-------|
| G1 | Provenance — signed commits, DCO |
| G3 | Reproducibility — CI passes on clean checkout |
| G6 | Evidence — tests cover new code |
| G7 | Audit trail — conventional commits |
| G11 | Knowledge state — types valid, mypy clean |
| G14 | Evidence sufficiency — coverage ≥90% |
| G15 | Governance — process followed |
| G16 | Constitutional alignment — no law violations |

### 5. Review Requirements
- **A3+ Reviewer** required for all PRs
- **A4+ Lead Reviewer** for: constitutional changes, new gates, authority changes
- **A5+ Constitutional Officer** for: law modifications, halt logic changes

### 6. Merge & Release
- Squash merge with conventional commit message
- Version bump follows semantic versioning
- Changelog updated automatically from commits

---

## Commit Convention

```
<type>(<scope>): <subject>

<body>

<footer>
```

### Types
| Type | Description |
|------|-------------|
| `feat` | New feature |
| `fix` | Bug fix |
| `docs` | Documentation only |
| `refactor` | Code restructuring |
| `perf` | Performance improvement |
| `test` | Test additions/changes |
| `chore` | Maintenance, deps, config |
| `constitutional` | Law/gate/authority changes |

### Scopes
`api`, `cli`, `sdk`, `orchestrator`, `gate-engine`, `storage`, `observability`, `k8s`, `docs`, `governance`

### Examples
```
feat(gate-engine): add G8 cross-domain coherence evaluation

Implements LAW-013/LAW-014 coherence checks between domains.
Adds domain alignment scoring and violation detection.

Closes #142
```

```
constitutional(laws): add LAW-037 emergency suspension

New law for emergency constitutional suspension by A7.
Requires 2/3 Governance Board quorum.

Approved-by: A6-reviewer
Reviewed-by: A5-officer
```

---

## Development Setup

```bash
# Clone
git clone https://github.com/echelonx-ventures/ucies.git
cd ucies

# Install
pip install -e ".[dev,docs,observability]"

# Pre-commit
pre-commit install

# Run tests
pytest -xvs --cov=src/ucies --cov-report=term-missing

# Build docs
mkdocs serve
```

---

## Constitutional Change Process

For changes to laws, gates, authority levels, or epistemic statuses:

1. **Proposal** — Open `constitutional_change` issue with full rationale
2. **A6 Review** — Governance Board reviews (7-day minimum)
3. **Public Comment** — 14-day community comment period
4. **A6 Vote** — 2/3 majority required
5. **Implementation** — Behind feature flag, phased rollout
6. **Ratification** — A7 Constitutional Authority sign-off

---

## Code of Conduct

- **Respect constitutional authority** — A5+ decisions are binding
- **No shortcuts** — Zero patch, zero bypass, zero overlap
- **Provenance first** — Every change traceable to human decision
- **Epistemic honesty** — Speculative code marked, not presented as validated

---

## Recognition

Contributors recognized in:
- `CONTRIBUTORS.md` (all contributors)
- Release notes (significant contributions)
- Governance log (constitutional contributors)

---

## Questions?

- Process questions: `#ucies-governance` Slack
- Technical questions: `#ucies-dev` Slack
- Constitutional questions: A4+ reviewer or A5+ officer