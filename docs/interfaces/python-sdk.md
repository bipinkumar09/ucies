# Python SDK

Python client library for UCIES Ω∞ Constitutional Governance Framework.

## Installation

```bash
pip install ucies-sdk

# With async support
pip install ucies-sdk[async]

# Development
pip install -e ./sdk
```

## Quick Start

```python
from ucies import UCIESClient, AssessmentType, AuthorityLevel

# Sync client
client = UCIESClient(
    base_url="https://api.ucies.example.com",
    caller_identity="analyst:A2:ucies:assessment:execute"
)

# Run assessment
result = client.assess(
    assessment_type=AssessmentType.FULL,
    target={"type": "knowledge", "id": "kn-abc123"}
)

print(f"Passed: {result.overall_passed}")
print(f"Gates: {result.gate_results}")
```

## Async Client

```python
from ucies import AsyncUCIESClient

async def main():
    async with AsyncUCIESClient(
        base_url="https://api.ucies.example.com",
        caller_identity="analyst:A2:ucies:assessment:execute"
    ) as client:
        result = await client.assess(
            assessment_type=AssessmentType.FULL,
            target={"type": "knowledge", "id": "kn-abc123"}
        )
        print(f"Passed: {result.overall_passed}")

import asyncio
asyncio.run(main())
```

## Configuration

```python
from ucies import UCIESClient, UCIESConfig

config = UCIESConfig(
    base_url="https://api.ucies.example.com",
    caller_identity="user:A2:ucies:assessment:execute",
    timeout=30.0,
    max_retries=3,
    retry_backoff=1.0,
    verify_ssl=True,
    # Auth (alternative to caller_identity)
    # api_key="ucies_key_...",
    # jwt_token="eyJ...",
)

client = UCIESClient(config=config)
```

### Environment Variables

```bash
export UCIES_BASE_URL="https://api.ucies.example.com"
export UCIES_CALLER_IDENTITY="analyst:A2:ucies:assessment:execute"
export UCIES_TIMEOUT="30"
```

```python
# Auto-loads from env
client = UCIESClient.from_env()
```

---

## Assessment API

### Run Assessment

```python
from ucies import AssessmentType, AssessmentTarget

# Simple
result = client.assess(
    assessment_type=AssessmentType.FULL,
    target=AssessmentTarget(type="knowledge", id="kn-abc123")
)

# Advanced
result = client.assess(
    assessment_type=AssessmentType.TARGETED,
    target=AssessmentTarget(type="model", id="model-v1"),
    gates=["G1", "G5", "G6", "G7", "G11", "G14", "G15", "G16"],
    metadata={"ticket": "JIRA-123", "environment": "staging"},
    wait=True,  # Wait for completion
    poll_interval=5.0,
    timeout=300.0,
)
```

### Assessment Result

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

# Check results
if result.overall_passed:
    print("✅ Assessment passed")
else:
    print("❌ Assessment failed")
    for gate_id, gate_result in result.gate_results.items():
        if not gate_result.passed:
            print(f"  {gate_id}: {gate_result.failure_mode}")
            print(f"    Laws: {gate_result.law_violations}")

# Constitutional halt
if result.constitutional_halt.active:
    print(f"🔴 HALT: {result.constitutional_halt.reason}")
    print(f"   Min authority to lift: {result.constitutional_halt.min_authority}")

# Evidence package
print(f"Evidence hash: {result.evidence_package.package_hash}")
print(f"Evidence count: {len(result.evidence_package.evidence)}")
```

### Check Status

```python
# Get status without waiting
status = client.get_assessment_status("asm-abc123")
print(f"Status: {status.status}")  # PENDING, RUNNING, COMPLETED, FAILED

# Wait for completion
result = client.wait_for_assessment("asm-abc123", timeout=300, poll_interval=5)
```

### List Assessments

```python
from ucies import AssessmentFilter

assessments = client.list_assessments(
    filter=AssessmentFilter(
        type=AssessmentType.FULL,
        status="COMPLETED",
        from_date="2026-01-01",
        to_date="2026-01-31",
        limit=50,
    )
)
```

### Get Report

```python
from ucies import ReportFormat

# Get markdown report
report = client.get_report("asm-abc123", format=ReportFormat.MARKDOWN)
print(report.content)

# Get JSON report
report = client.get_report("asm-abc123", format=ReportFormat.JSON)
print(report.summary.overall_passed)
```

---

## Evidence API

### Submit Evidence

```python
from ucies import EvidenceItem, EpistemicStatus

evidence = client.submit_evidence(
    content=b"measurement data",
    epistemic_status=EpistemicStatus.MEASURED,
    domain="ml",
    tags=["training", "validation"],
    assessment_id="asm-abc123",
    derived_from=["ev-parent1", "ev-parent2"],
    assumptions=["sensor calibrated", "environment stable"],
)

print(f"Evidence ID: {evidence.evidence_id}")
print(f"Hash: {evidence.content_hash}")
```

### Get Evidence

```python
evidence = client.get_evidence("ev-abc123")
print(f"Content: {evidence.content}")
print(f"Status: {evidence.epistemic_status}")
print(f"Verified: {evidence.verified}")
```

### Verify Evidence

```python
# Single
result = client.verify_evidence("ev-abc123")
print(f"Valid: {result.valid}")

# All for assessment
results = client.verify_assessment_evidence("asm-abc123")
print(f"All valid: {all(r.valid for r in results)}")

# Full store scan
report = client.verify_all_evidence()
print(f"Total: {report.total_items}, Valid: {report.valid}")
```

### List Evidence

```python
from ucies import EvidenceFilter

evidence_list = client.list_evidence(
    filter=EvidenceFilter(
        domain="ml",
        epistemic_status=EpistemicStatus.MEASURED,
        assessment_id="asm-abc123",
        from_date="2026-01-01",
        limit=100,
    )
)
```

---

## Knowledge API

### Create Knowledge

```python
from ucies import KnowledgeItem, KnowledgeState, EpistemicStatus

knowledge = client.create_knowledge(
    title="Model Accuracy Threshold",
    content="Model must achieve >95% accuracy on test set",
    domain="ml",
    scope="ucies:ml:model:accuracy",
    epistemic_status=EpistemicStatus.MEASURED,
    evidence_ids=["ev-1", "ev-2"],
    canonical_key="ucies:ml:accuracy:threshold",
)

print(f"Knowledge ID: {knowledge.knowledge_id}")
print(f"State: {knowledge.state}")  # DRAFT
```

### Transition State

```python
# Submit for validation
knowledge = client.transition_knowledge(
    knowledge_id="kn-abc123",
    new_state=KnowledgeState.PROPOSED,
    rationale="Ready for gate evaluation"
)

# After gates pass, publish
knowledge = client.transition_knowledge(
    knowledge_id="kn-abc123",
    new_state=KnowledgeState.PUBLISHED,
    rationale="A4 approval granted"
)
```

### Get Knowledge

```python
knowledge = client.get_knowledge("kn-abc123", include_lineage=True)
print(f"State: {knowledge.state}")
print(f"Epistemic Status: {knowledge.epistemic_status}")
print(f"Evidence: {knowledge.evidence_ids}")
print(f"Supersedes: {knowledge.supersedes}")
print(f"Lineage: {knowledge.provenance_graph}")
```

### Query Knowledge

```python
from ucies import KnowledgeFilter

results = client.query_knowledge(
    filter=KnowledgeFilter(
        state=KnowledgeState.PUBLISHED,
        domain="ml",
        scope="ucies:ml:*",
        canonical_key="ucies:ml:accuracy:*",
        limit=50,
    )
)
```

---

## Gate API

### Evaluate Single Gate

```python
result = client.evaluate_gate(
    gate_id="G5",
    assessment_id="asm-abc123",
    evidence_ids=["ev-1", "ev-2", "ev-3"],
)

print(f"Passed: {result.passed}")
print(f"Score: {result.score}")
print(f"Failure: {result.failure_mode}")
```

### List Gates

```python
gates = client.list_gates()
for gate in gates:
    print(f"{gate.id}: {gate.name} (Critical: {gate.critical})")
    print(f"  Laws: {gate.laws}")
```

---

## Review API

### Create Review

```python
from ucies import ReviewPriority

review = client.create_review(
    assessment_id="asm-abc123",
    priority=ReviewPriority.CONSTITUTIONAL,
)
```

### Record Decision

```python
from ucies import ReviewDecision, Condition, Waiver

decision = client.record_decision(
    review_id="rev-xyz789",
    decision=ReviewDecision.CONDITIONAL_PASS,
    rationale="Fix epistemic status propagation in G5",
    conditions=[
        Condition(
            description="Fix G5 propagation for ev-15",
            gate_id="G5",
            verification_method="GATE_RE_EVALUATION",
            success_criteria={"gate": "G5", "evidence_id": "ev-15"},
            deadline="2026-01-22T10:00:00Z",
        )
    ],
    waivers=[
        Waiver(
            type=WaiverType.THRESHOLD_WAIVER,
            target="LAW-012",
            rationale="Temporary threshold reduction for legacy data",
            expires_at="2026-02-15T10:00:00Z",
        )
    ],
)
```

### Examine Evidence

```python
examination = client.examine_review_evidence("rev-xyz789")
print(f"Evidence count: {len(examination.evidence_package.evidence)}")
print(f"Gate results: {examination.gate_results}")
```

---

## Remediation API

### Generate Plan

```python
plan = client.generate_remediation_plan(
    assessment_id="asm-abc123",
    failed_gates=["G5", "G11", "G14"],
)
```

### Execute Action

```python
result = client.execute_remediation_action(
    plan_id="rem-abc123",
    action_id="act-1",
    result_evidence_ids=["ev-new1", "ev-new2"],
)
```

### Verify Plan

```python
result = client.verify_remediation_plan("rem-abc123")
if result.passed:
    print("✅ Remediation verified")
else:
    print(f"❌ Failed gates: {result.failed_gates}")
```

---

## Constitutional Halt API

### Check Status

```python
halt = client.get_halt_status()
if halt.active:
    print(f"🔴 HALT ACTIVE: {halt.reason}")
    print(f"Since: {halt.since}")
    print(f"Min authority to lift: {halt.min_authority}")
```

### Lift Halt

```python
# Requires A5+
result = client.lift_halt(
    assessment_id="asm-abc123",
    reason="Critical gates re-evaluated and passed",
    review_id="rev-xyz789",
)
```

---

## Domain API

### Sync Domain

```python
result = client.sync_domain(
    domain="ml",
    source="https://ontology.example.com/ml-ontology.ttl",
    concept="accuracy_metric",
)
```

### Import to Knowledge

```python
result = client.import_domain_knowledge(
    domain="ml",
    concept="accuracy_metric",
)
```

---

## Health API

```python
# Liveness
health = client.health_live()
print(f"Alive: {health.alive}")

# Readiness
health = client.health_ready()
print(f"Ready: {health.ready}")
print(f"Halt active: {health.constitutional_halt_active}")
print(f"Components: {health.components}")

# Detailed
health = client.health_detailed()
print(f"Version: {health.version}")
print(f"Uptime: {health.uptime_seconds}s")
print(f"Memory: {health.memory_usage_mb}MB")
print(f"DB sizes: {health.database_sizes}")
```

---

## Error Handling

```python
from ucies import (
    UCIESError,
    AuthenticationError,
    AuthorizationError,
    ConstitutionalHaltError,
    ValidationError,
    NotFoundError,
    TimeoutError,
)

try:
    result = client.assess(...)
except ConstitutionalHaltError as e:
    print(f"Halt active: {e.reason}")
    print(f"Min authority: {e.min_authority}")
except AuthorizationError as e:
    print(f"Insufficient authority: {e.required} (has {e.actual})")
except AuthenticationError:
    print("Invalid caller identity")
except ValidationError as e:
    print(f"Validation failed: {e.details}")
except NotFoundError as e:
    print(f"Resource not found: {e.resource}")
except TimeoutError:
    print("Request timed out")
except UCIESError as e:
    print(f"UCIES error: {e.message}")
```

---

## Models Reference

### Core Models

```python
from ucies.models import (
    AssessmentType,
    AssessmentTarget,
    AssessmentResult,
    GateId,
    GateResult,
    EvidenceItem,
    EpistemicStatus,
    KnowledgeItem,
    KnowledgeState,
    Review,
    ReviewDecision,
    ConditionalPass,
    RemediationPlan,
    HaltStatus,
    CallerIdentity,
    AuthorityLevel,
)
```

### Enums

```python
# Assessment Types
class AssessmentType(Enum):
    FULL = "FULL"
    TARGETED = "TARGETED"
    RAPID = "RAPID"
    DOMAIN = "DOMAIN"
    REMEDIATION = "REMEDIATION"

# Gate IDs
class GateId(Enum):
    G1 = "G1"
    G2 = "G2"
    # ... G16

# Epistemic Statuses (14)
class EpistemicStatus(Enum):
    ASSERTED = "asserted"
    INFERRED = "inferred"
    HYPOTHESIZED = "hypothesized"
    SIMULATED = "simulated"
    REMEMBERED = "remembered"
    OBSERVED = "observed"
    MEASURED = "measured"
    COMPUTED = "computed"
    DERIVED = "derived"
    PROJECTED = "projected"
    EXTRAPOLATED = "extrapolated"
    INTERPOLATED = "interpolated"
    HALLUCINATED = "hallucinated"
    UNKNOWN = "unknown"

# Knowledge States (13)
class KnowledgeState(Enum):
    DRAFT = "DRAFT"
    PROPOSED = "PROPOSED"
    VALIDATING = "VALIDATING"
    VALIDATED = "VALIDATED"
    PUBLISHED = "PUBLISHED"
    SUPERSEDED = "SUPERSEDED"
    DEPRECATED = "DEPRECATED"
    RETRACTED = "RETRACTED"
    QUARANTINED = "QUARANTINED"
    ARCHIVED = "ARCHIVED"
    EXTERNAL = "EXTERNAL"
    INTERNAL = "INTERNAL"
    SYNTHETIC = "SYNTHETIC"

# Authority Levels (8)
class AuthorityLevel(Enum):
    A0 = 0  # Observer
    A1 = 1  # Operator
    A2 = 2  # Analyst
    A3 = 3  # Engineer
    A4 = 4  # Steward (ceiling for recommendations)
    A5 = 5  # Governor
    A6 = 6  # Architect
    A7 = 7  # Sovereign
```

---

## Async Patterns

```python
import asyncio
from ucies import AsyncUCIESClient

async def run_multiple_assessments():
    async with AsyncUCIESClient.from_env() as client:
        # Run in parallel
        tasks = [
            client.assess(AssessmentType.RAPID, AssessmentTarget("model", f"model-{i}"))
            for i in range(10)
        ]
        results = await asyncio.gather(*tasks)
        
        for result in results:
            print(f"{result.assessment_id}: {'PASS' if result.overall_passed else 'FAIL'}")

async def poll_with_callback():
    async with AsyncUCIESClient.from_env() as client:
        assessment_id = (await client.assess(...)).assessment_id
        
        while True:
            status = await client.get_assessment_status(assessment_id)
            if status.status in {"COMPLETED", "FAILED"}:
                break
            await asyncio.sleep(5)
        
        result = await client.get_assessment_result(assessment_id)
        return result
```

---

## Testing

```python
from ucies.testing import MockUCIESClient

# Unit tests with mock
def test_assessment():
    mock = MockUCIESClient()
    mock.mock_assessment_result("asm-test", overall_passed=True)
    
    result = mock.assess(AssessmentType.FULL, AssessmentTarget("knowledge", "kn-1"))
    assert result.overall_passed

# Integration tests
@pytest.mark.integration
async def test_full_assessment():
    async with AsyncUCIESClient.from_env() as client:
        result = await client.assess(
            AssessmentType.RAPID,
            AssessmentTarget("knowledge", "kn-test-1")
        )
        assert result.assessment_id is not None
```
