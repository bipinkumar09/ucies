# Assessment Pipeline Overview

End-to-end assessment workflow in UCIES Ω∞ Constitutional Governance Framework.

## Assessment Types

| Type | Code | Description | Typical Use |
|------|------|-------------|-------------|
| **Full Constitutional** | `FULL` | All 16 gates, full evidence package | Production deployments, critical systems |
| **Targeted** | `TARGETED` | Subset of gates (configurable) | CI/CD, regression checks |
| **Rapid** | `RAPID` | Critical gates only (G1, G5, G6, G7, G11, G14, G15, G16) | Pre-commit, fast feedback |
| **Domain-Specific** | `DOMAIN` | Gates relevant to domain | Cross-domain imports, domain reviews |
| **Remediation Verification** | `REMEDIATION` | Verify remediation plan completion | Post-failure validation |

---

## Assessment Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        ASSESSMENT LIFECYCLE                                  │
└─────────────────────────────────────────────────────────────────────────────┘

  1. REQUEST          2. VALIDATE         3. ORCHESTRATE       4. EVALUATE
  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐
  │ Client sends│    │ Interface   │    │ Orchestrator│    │ Gate Engine │
  │ assessment  │───►│ validates:  │───►│ creates:    │───►│ evaluates   │
  │ request     │    │ • Identity  │    │ • Context   │    │ 16 gates    │
  │             │    │ • Halt check│    │ • Package   │    │ in parallel │
  │             │    │ • Authority │    │ • Evidence  │    │             │
  └─────────────┘    └─────────────┘    └─────────────┘    └──────┬──────┘
                                                                   │
                    8. RESPOND                          5. AGGREGATE
                    ┌─────────────┐                        ┌────────▼────────┐
                    │ Return      │◄───────────────────────│ Results         │
                    │ result +    │                        │ • Pass/Fail   │
                    │ evidence pkg│                        │ • Halt check  │
                    │ + report    │                        │ • Review req  │
                    └─────────────┘                        └────────┬────────┘
                                                                    │
                              7. POST-PROCESS                6. ACTIONS
                              ┌─────────────┐                   ┌────▼────┐
                              │ • Evidence  │                   │ Halt?   │
                              │   package   │                   │ Review? │
                              │ • Report    │                   │ Conditional?│
                              │ • Review    │                   │ Remediation?│
                              │   workflow  │                   └────┬────┘
                              │ • Remediation    │
                              └─────────────┘
```

---

## Core Modules

| Module | File | Responsibility |
|--------|------|----------------|
| **Orchestrator** | `orchestrator.py` | Coordinates full assessment lifecycle |
| **Gate Engine** | `engine.py` | Evaluates 16 gates with law mapping |
| **Evidence Package** | `package.py` | Builds evidence packages with provenance |
| **Cross-Domain** | `cross_domain.py` | Validates G2/G8/G9 cross-domain consistency |
| **Report Generator** | `report.py` | Multi-format reports (JSON/MD/HTML/YAML/TEXT) |
| **Review Workflow** | `workflow.py` | A5+ reviewer assignment, decisions, escalation |
| **Conditional Pass** | `conditional.py` | Conditional passes with conditions/evidence/waivers |
| **Remediation** | `remediation.py` | Plan generation, approval, verification, tracking |

---

## Assessment Context

Every assessment creates an `AssessmentContext`:

```python
@dataclass
class AssessmentContext:
    assessment_id: str              # UUID
    assessment_type: AssessmentType # FULL, TARGETED, RAPID, DOMAIN, REMEDIATION
    caller_identity: CallerIdentity # X-Caller-Identity parsed
    target: AssessmentTarget        # What is being assessed
    gates_to_run: list[GateId]      # Subset for targeted/rapid
    evidence_package: EvidencePackageBuilder
    constitutional_halt_checked: bool
    authority_validated: bool
    created_at: datetime
    metadata: dict                  # Extensible
```

---

## Gate Evaluation Engine

### Parallel Execution
All 16 gates execute in parallel for performance:

```python
async def evaluate_all_gates(context: AssessmentContext) -> GateResults:
    tasks = [
        evaluate_gate(gate_id, context) 
        for gate_id in context.gates_to_run
    ]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    return aggregate_results(results)
```

### Gate Result
```python
@dataclass
class GateResult:
    gate_id: GateId
    passed: bool
    score: float                      # 0.0-1.0
    evidence_ids: list[str]           # Evidence used
    failure_mode: FailureMode | None  # If failed
    law_violations: list[LawId]       # Laws violated
    duration_ms: int
    details: dict                     # Gate-specific details
```

### Critical Gates
Gates that trigger constitutional halt (LAW-030) on failure:
- **G1** Provenance Chain
- **G5** Epistemic Integrity
- **G6** Minimum Evidence
- **G7** Audit Trail
- **G11** Knowledge State
- **G14** Evidence Sufficiency
- **G15** Governance Compliance
- **G16** Constitutional Alignment

---

## Evidence Package Builder

Builds complete evidence package during assessment:

```python
class EvidencePackageBuilder:
    def __init__(self, assessment_id: str):
        self.assessment_id = assessment_id
        self.evidence_items: list[EvidenceItem] = []
        self.gate_results: dict[GateId, GateResult] = {}
        self.cross_domain_results: CrossDomainResult | None = None
    
    def add_evidence(self, item: EvidenceItem):
        self.evidence_items.append(item)
    
    def add_gate_result(self, gate_id: GateId, result: GateResult):
        self.gate_results[gate_id] = result
    
    def build(self) -> EvidencePackage:
        return EvidencePackage(
            assessment_id=self.assessment_id,
            evidence=self.evidence_items,
            gate_results=self.gate_results,
            cross_domain=self.cross_domain_results,
            created_at=datetime.utcnow(),
            hash=self._compute_hash()
        )
```

### Package Contents
| Section | Description |
|---------|-------------|
| `assessment_id` | Unique assessment identifier |
| `evidence` | All evidence items with hashes |
| `gate_results` | Per-gate pass/fail, scores, details |
| `cross_domain` | Cross-domain validation results |
| `provenance` | Full lineage graph |
| `hash` | SHA-256 of entire package |

---

## Constitutional Halt Integration

```python
async def check_constitutional_halt(context: AssessmentContext) -> HaltStatus:
    # Check global halt state (LAW-030)
    if await halt_store.is_active():
        return HaltStatus(
            active=True,
            reason=await halt_store.get_reason(),
            since=await halt_store.get_since()
        )
    
    # Check critical gate failures in this assessment
    critical_failures = [
        r for r in context.gate_results.values()
        if r.gate_id in CRITICAL_GATES and not r.passed
    ]
    
    if critical_failures:
        # Trigger halt (LAW-030)
        await halt_store.activate(
            assessment_id=context.assessment_id,
            reason=f"Critical gate failures: {[f.gate_id for f in critical_failures]}",
            error_type="CRITICAL_GATE_FAILURE"
        )
        return HaltStatus(active=True, reason=..., since=...)
    
    return HaltStatus(active=False)
```

### Halt Response
When halt active, all operations return:
```json
{
  "error": "CONSTITUTIONAL_HALT_ACTIVE",
  "message": "LAW-030: Constitutional halt active. Assessment halted due to critical gate failure.",
  "halt_reason": "Critical gate failures: G5, G11",
  "halt_since": "2026-01-15T10:30:00Z",
  "review_required": true,
  "min_authority_to_lift": "A5"
}
```

---

## Review Workflow Integration

If assessment requires review (failures, conditional pass, or constitutional):

```python
async def initiate_review_if_needed(context: AssessmentContext) -> Review | None:
    if context.constitutional_halt_triggered:
        return await review_workflow.create_review(
            assessment_id=context.assessment_id,
            priority=ReviewPriority.CONSTITUTIONAL,
            required_authority=AuthorityLevel.A5
        )
    
    if context.has_conditional_pass:
        return await review_workflow.create_review(
            assessment_id=context.assessment_id,
            priority=ReviewPriority.HIGH,
            required_authority=AuthorityLevel.A5
        )
    
    if context.has_failures:
        return await review_workflow.create_review(
            assessment_id=context.assessment_id,
            priority=ReviewPriority.STANDARD,
            required_authority=AuthorityLevel.A5
        )
    
    return None
```

---

## Remediation Integration

For failed assessments with remediation path:

```python
async def create_remediation_if_applicable(context: AssessmentContext) -> RemediationPlan | None:
    if not context.has_failures:
        return None
    
    if context.assessment_type == AssessmentType.REMEDIATION:
        return None  # Already a remediation verification
    
    # Generate plan for each failed gate
    plan = await remediation_engine.generate_plan(
        assessment_id=context.assessment_id,
        failed_gates=[
            r.gate_id for r in context.gate_results.values() 
            if not r.passed
        ],
        evidence_package=context.evidence_package.build()
    )
    
    # Requires A4+ approval (LAW-027 ceiling)
    await remediation_workflow.request_approval(plan, AuthorityLevel.A4)
    
    return plan
```

---

## Output: Assessment Result

```python
@dataclass
class AssessmentResult:
    assessment_id: str
    assessment_type: AssessmentType
    overall_passed: bool
    gate_results: dict[GateId, GateResult]
    constitutional_halt: HaltStatus
    review: Review | None
    conditional_pass: ConditionalPass | None
    remediation_plan: RemediationPlan | None
    evidence_package: EvidencePackage
    report: AssessmentReport
    completed_at: datetime
    duration_ms: int
```

---

## API Usage

### REST API
```bash
# Full assessment
curl -X POST /api/v1/assessments \
  -H "X-Caller-Identity: user:A2:ucies:assessment:full" \
  -H "Content-Type: application/json" \
  -d '{
    "type": "FULL",
    "target": {"type": "model", "id": "model-xyz"},
    "gates": ["G1", "G5", "G6", "G7", "G11", "G14", "G15", "G16"]
  }'

# Check status
curl /api/v1/assessments/{assessment_id} \
  -H "X-Caller-Identity: user:A1:ucies:assessment:read"
```

### Python SDK
```python
from ucies import UCIESClient

client = UCIESClient(base_url="https://api.ucies.example.com")

result = await client.assess(
    assessment_type="FULL",
    target={"type": "knowledge", "id": "kn-abc123"},
    caller_identity="analyst:A2:ucies:knowledge:validate"
)

print(f"Passed: {result.overall_passed}")
print(f"Gate results: {result.gate_results}")
print(f"Evidence package: {result.evidence_package.hash}")
```

### CLI
```bash
ucies assess \
  --type FULL \
  --target knowledge:kn-abc123 \
  --identity analyst:A2:ucies:knowledge:validate \
  --output json
```

---

## Metrics

| Metric | Type | Description |
|--------|------|-------------|
| `ucies_assessments_total` | Counter | Total assessments by type/result |
| `ucies_assessment_duration_seconds` | Histogram | End-to-end latency |
| `ucies_gate_evaluations_total` | Counter | Per-gate evaluations |
| `ucies_gate_evaluation_duration_seconds` | Histogram | Per-gate latency |
| `ucies_constitutional_halts_total` | Counter | Halt activations |
| `ucies_review_timeouts_total` | Counter | Review timeouts by priority |
| `ucies_remediation_plans_total` | Counter | Remediation plans by status |
