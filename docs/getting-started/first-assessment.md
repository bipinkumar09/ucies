# First Assessment Walkthrough

Complete end-to-end example of running a constitutional assessment.

## Scenario

Assess a new evidence item `EVD-001` for constitutional compliance across critical gates.

## Prerequisites

- UCIES API running (see [Installation](../installation.md))
- Caller identity header required: `X-Caller-Identity: user:your-name`

---

## Step 1: Create Evidence

```bash
curl -X POST http://localhost:8000/api/v1/evidence \
  -H "Content-Type: application/json" \
  -H "X-Caller-Identity: user:alice" \
  -d '{
    "source": "research-paper",
    "acquisition_method": "peer_review",
    "epistemic_status": "EXPERIMENTALLY_VALIDATED",
    "confidence": 0.95,
    "domain": "physics",
    "scope": "quantum-mechanics",
    "content": {
      "title": "Quantum Entanglement Verification",
      "authors": ["A. Einstein", "B. Podolsky", "N. Rosen"],
      "year": 1935,
      "doi": "10.1103/PhysRev.47.777"
    }
  }'
```

**Response:**
```json
{
  "evidence_id": "EV-0001",
  "status": "created",
  "integrity_hash": "sha256:abc123...",
  "created_at": "2026-12-08T10:00:00Z"
}
```

---

## Step 2: Create Knowledge Claim

```bash
curl -X POST http://localhost:8000/api/v1/knowledge \
  -H "Content-Type: application/json" \
  -H "X-Caller-Identity: user:alice" \
  -d '{
    "claim": "Quantum entanglement violates local realism",
    "state": "PROPOSED",
    "domain": "physics",
    "scope": "quantum-mechanics",
    "owner": "user:alice",
    "evidence_ids": ["EV-0001"]
  }'
```

**Response:**
```json
{
  "knowledge_id": "KN-0001",
  "state": "PROPOSED",
  "created_at": "2026-12-08T10:01:00Z"
}
```

---

## Step 3: Run Full Assessment

```bash
curl -X POST http://localhost:8000/api/v1/assessments \
  -H "Content-Type: application/json" \
  -H "X-Caller-Identity: user:alice" \
  -d '{
    "assessment_type": "FULL",
    "items": ["EV-0001", "KN-0001"],
    "gates": ["G1", "G2", "G5", "G6", "G7", "G11", "G14", "G15", "G16"]
  }'
```

**Response:**
```json
{
  "assessment_id": "ASM-0001",
  "status": "COMPLETED",
  "overall_passed": true,
  "overall_score": 0.94,
  "gates_evaluated": 9,
  "items_assessed": 2,
  "started_at": "2026-12-08T10:02:00Z",
  "completed_at": "2026-12-08T10:02:05Z",
  "gate_results": {
    "G1": {"passed": true, "score": 1.0, "laws": ["LAW-001", "LAW-002", "LAW-003"]},
    "G2": {"passed": true, "score": 0.95, "laws": ["LAW-004", "LAW-005"]},
    "G5": {"passed": true, "score": 1.0, "laws": ["LAW-010", "LAW-011"]},
    "G6": {"passed": true, "score": 1.0, "laws": ["LAW-012", "LAW-013"]},
    "G7": {"passed": true, "score": 1.0, "laws": ["LAW-014", "LAW-015"]},
    "G11": {"passed": true, "score": 0.9, "laws": ["LAW-022", "LAW-023"]},
    "G14": {"passed": true, "score": 0.9, "laws": ["LAW-028", "LAW-029"]},
    "G15": {"passed": true, "score": 1.0, "laws": ["LAW-030", "LAW-031"]},
    "G16": {"passed": true, "score": 1.0, "laws": ["LAW-032", "LAW-033"]}
  }
}
```

---

## Step 4: Generate Report

```bash
# Markdown report
curl -X POST http://localhost:8000/api/v1/reports \
  -H "Content-Type: application/json" \
  -H "X-Caller-Identity: user:alice" \
  -d '{
    "assessment_id": "ASM-0001",
    "report_type": "DETAILED",
    "format": "MARKDOWN"
  }'

# JSON report
curl -X POST http://localhost:8000/api/v1/reports \
  -H "Content-Type: application/json" \
  -H "X-Caller-Identity: user:alice" \
  -d '{
    "assessment_id": "ASM-0001",
    "report_type": "COMPLIANCE",
    "format": "JSON"
  }'
```

---

## Step 5: Check Constitutional Halt Status

```bash
curl http://localhost:8000/api/v1/constitutional-halt \
  -H "X-Caller-Identity: user:alice"
```

**Response (no halt):**
```json
{
  "active": false,
  "last_halt": null,
  "message": "No constitutional halt active"
}
```

---

## Step 6: Using Python SDK

```python
from ucies import UCIESClient, AssessmentType, GateId

client = UCIESClient("http://localhost:8000", caller_identity="user:alice")

# Create evidence
evidence = client.evidence.create(
    source="research-paper",
    acquisition_method="peer_review",
    epistemic_status="EXPERIMENTALLY_VALIDATED",
    confidence=0.95,
    domain="physics",
    scope="quantum-mechanics",
    content={"title": "Test", "year": 2024}
)

# Create knowledge claim
knowledge = client.knowledge.create(
    claim="Test claim",
    state="PROPOSED",
    domain="physics",
    scope="quantum-mechanics",
    owner="user:alice",
    evidence_ids=[evidence.evidence_id]
)

# Run assessment
assessment = client.assessment.run(
    assessment_type=AssessmentType.FULL,
    items=[evidence.evidence_id, knowledge.knowledge_id],
    gates=[GateId.G1, GateId.G5, GateId.G6, GateId.G7]
)

# Generate report
report = client.reports.generate(
    assessment_id=assessment.assessment_id,
    format="MARKDOWN"
)
print(report.content)
```

---

## Step 7: CLI Usage

```bash
# Create evidence
ucies evidence create \
  --source research-paper \
  --method peer_review \
  --status EXPERIMENTALLY_VALIDATED \
  --confidence 0.95 \
  --domain physics \
  --scope quantum-mechanics

# Create knowledge
ucies knowledge create \
  --claim "Quantum entanglement violates local realism" \
  --state PROPOSED \
  --domain physics \
  --scope quantum-mechanics \
  --owner user:alice \
  --evidence EV-0001

# Run assessment
ucies assess \
  --type FULL \
  --items EV-0001,KN-0001 \
  --gates G1,G5,G6,G7,G11,G14,G15,G16

# Generate report
ucies report generate \
  --assessment ASM-0001 \
  --format MARKDOWN \
  --output report.md
```

---

## Understanding Results

### Gate Scores

| Gate | Name | Critical | Pass Threshold |
|------|------|----------|----------------|
| G1 | Provenance Chain | ✅ | 1.0 |
| G2 | Cross-Domain Consistency | ❌ | 0.95 |
| G5 | Epistemic Integrity | ✅ | 1.0 |
| G6 | Minimum Evidence | ✅ | 1.0 |
| G7 | Audit Trail | ✅ | 1.0 |
| G11 | Knowledge State | ✅ | 0.9 |
| G14 | Evidence Sufficiency | ✅ | 0.9 |
| G15 | Governance Compliance | ✅ | 1.0 |
| G16 | Constitutional Alignment | ✅ | 1.0 |

### Assessment Statuses

- `PENDING` - Queued for evaluation
- `COMPLETED` - All gates evaluated
- `FAILED` - One or more critical gates failed
- `HALTED` - Constitutional halt triggered (LAW-030)

---

## Troubleshooting

### Assessment Failed

```bash
# Check specific gate failures
curl http://localhost:8000/api/v1/assessments/ASM-0001/gates/G1

# View violations
curl http://localhost:8000/api/v1/assessments/ASM-0001/violations
```

### Constitutional Halt Triggered

```bash
# Check halt details
curl http://localhost:8000/api/v1/constitutional-halt

# Requires A5+ review - see [Review Workflow](../assessment/review-workflow.md)
# and [Constitutional Halt Runbook](../operations/runbooks/constitutional-halt.md)
```

---

## Next Steps

- [Assessment Pipeline Overview](../assessment/overview.md) - Deep dive into pipeline
- [Gate Reference](../architecture/gates.md) - All 16 gates explained
- [Runbooks](../operations/runbooks/constitutional-halt.md) - Operational procedures
