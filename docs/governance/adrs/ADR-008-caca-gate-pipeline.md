# ADR-008: 16-Gate CACA Pipeline with Parallel Execution

**Status**: Accepted
**Date**: 2025-05-15
**Deciders**: A6 Governance Board
**Consulted**: A4 Lead Reviewers, Gate Engine Team, Platform Team

## Context

CACA (Constitutional Assessment & Compliance Audit) requires 16 gates (G1–G16) evaluating constitutional compliance. Requirements:
- **Deterministic ordering**: Some gates depend on others
- **Parallel execution**: Independent gates run concurrently
- **Fail-fast**: Critical gate failure → immediate constitutional halt (LAW-030)
- **Evidence collection**: Each gate produces signed evidence
- **Assessment types**: FULL (16), RAPID (8), TARGETED (subset), DOMAIN, REMEDIATION

Options considered:
1. **Sequential pipeline** (simple, slow)
2. **DAG-based orchestrator** with topological sort (flexible, complex)
3. **Fixed phase groups** (balance of simplicity and parallelism)
4. **Actor model** (over-engineered)

## Decision

Use **fixed-phase DAG orchestrator** with 4 execution phases:

```
Phase 1 (Parallel): G1, G5, G6, G7, G11, G14, G15, G16  ← RAPID gates
Phase 2 (Parallel): G2, G8, G9, G10                       ← Cross-domain
Phase 3 (Sequential): G3, G4                              ← Repro/Falsifiability
Phase 4 (Sequential): G12, G13                            ← Uncertainty/Temporal
```

### Rationale

| Factor | Fixed-Phase DAG | Full DAG | Sequential | Actor Model |
|--------|-----------------|----------|------------|-------------|
| **Determinism** | High (fixed) | High | High | Medium |
| **Parallelism** | 8/4/1/1 | Optimal | None | High |
| **Complexity** | Low | Medium | Low | High |
| **Fail-fast** | Per-phase | Per-node | Global | Per-actor |
| **Constitutional audit** | Phase logs | Node logs | Single log | Distributed |
| **RAPID subset** | Phase 1 only | Subgraph | First 8 | First 8 actors |

Phase 1 = RAPID assessment gates (critical constitutional gates).

## Consequences

### Positive
- **RAPID = Phase 1 only** (8 gates, ~30s target)
- **FULL = All phases** (~3min target)
- **Clear failure domains**: Phase failure = phase result
- **Observable**: Phase metrics, gate metrics
- **Testable**: Each phase independently testable

### Negative
- **Suboptimal for FULL**: G3/G4 could run earlier
- **Fixed coupling**: Gate changes may require phase restructuring

### Neutral
- **Gate interface**: Uniform `GateResult evaluate(EvidenceContext)`
- **Evidence passing**: Immutable context passed between phases

## Implementation

### Orchestrator
```python
# src/ucies/assessment/orchestrator.py
class CACAOrchestrator:
    PHASES = [
        # Phase 1: Critical constitutional gates (RAPID)
        ["G1", "G5", "G6", "G7", "G11", "G14", "G15", "G16"],
        # Phase 2: Cross-domain coherence
        ["G2", "G8", "G9", "G10"],
        # Phase 3: Reproducibility & Falsifiability
        ["G3", "G4"],
        # Phase 4: Uncertainty & Temporal
        ["G12", "G13"],
    ]
    
    CRITICAL_GATES = {"G1", "G5", "G6", "G7", "G11", "G14", "G15", "G16"}
    
    async def execute(self, assessment: Assessment, evidence_ctx: EvidenceContext) -> AssessmentResult:
        all_results = {}
        
        for phase_idx, gate_ids in enumerate(self.PHASES):
            if assessment.type == AssessmentType.RAPID and phase_idx > 0:
                break
            
            # Parallel execution within phase
            phase_results = await asyncio.gather(*[
                self.gate_engine.run(gate_id, evidence_ctx) 
                for gate_id in gate_ids
            ], return_exceptions=True)
            
            # Collect results
            for gate_id, result in zip(gate_ids, phase_results):
                all_results[gate_id] = result
                
                # Fail-fast on critical gate failure
                if (gate_id in self.CRITICAL_GATES 
                    and isinstance(result, GateResult) 
                    and result.status == GateStatus.FAILED):
                    await self.constitutional_halt.trigger(
                        HaltReason.CRITICAL_GATE_FAILURE,
                        assessment.id,
                        gate_id
                    )
                    return AssessmentResult.halted(assessment.id, all_results)
        
        return AssessmentResult.complete(assessment.id, all_results)
```

### Gate Interface
```python
# src/ucies/assessment/gates/base.py
@dataclass
class GateResult:
    gate_id: str
    status: GateStatus  # PASSED, FAILED, CONDITIONAL, SKIPPED
    evidence_refs: list[str]
    metrics: dict[str, float]
    details: str
    evaluated_at: datetime
    evaluator_version: str

class Gate(Protocol):
    async def evaluate(self, ctx: EvidenceContext) -> GateResult: ...
    def required_evidence_types(self) -> set[EvidenceType]: ...
    def depends_on(self) -> set[str]: ...  # Gate IDs
```

## References
- [Gate Engine Documentation](../../assessment/gate-engine.md)
- [Gates Reference](../../architecture/gates.md)
- LAW-001 through LAW-028 (gate-to-law mapping)
- [Registry: gates.yaml](../../../registry/gates.yaml)