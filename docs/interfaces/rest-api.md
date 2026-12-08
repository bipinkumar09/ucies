# REST API Reference

Complete REST API specification for UCIES Ω∞ Constitutional Governance Framework.

## Base URL

```
Production:  https://api.ucies.example.com/api/v1
Staging:     https://staging-api.ucies.example.com/api/v1
Development: http://localhost:8000/api/v1
```

## Authentication

All requests require `X-Caller-Identity` header:

```
X-Caller-Identity: <identity>:<authority>:<scope>
```

Example:
```
X-Caller-Identity: analyst-01:A2:ucies:assessment:execute
```

## Content Type

```
Content-Type: application/json
Accept: application/json
```

## Error Responses

```json
{
  "error": "ERROR_CODE",
  "message": "Human-readable description",
  "details": {}
}
```

### HTTP Status Codes

| Code | Error | Description |
|------|-------|-------------|
| 400 | `VALIDATION_ERROR` | Request validation failed |
| 401 | `AUTHENTICATION_FAILED` | Missing/invalid caller identity |
| 403 | `AUTHORIZATION_FAILED` | Insufficient authority/scope |
| 404 | `NOT_FOUND` | Resource not found |
| 409 | `CONFLICT` | Resource conflict |
| 500 | `INTERNAL_ERROR` | Server error |
| 503 | `CONSTITUTIONAL_HALT` | Constitutional halt active |

### Constitutional Halt Response (503)

```json
{
  "error": "CONSTITUTIONAL_HALT_ACTIVE",
  "message": "LAW-030: Constitutional halt active. All operations suspended.",
  "details": {
    "halt_reason": "Critical gate failures: G5, G11",
    "halt_since": "2026-01-15T10:30:00Z",
    "min_authority_to_lift": "A5",
    "review_required": true
  }
}
```

---

## Assessment Endpoints

### Run Assessment

```http
POST /assessments
```

**Request:**
```json
{
  "type": "FULL",
  "target": {
    "type": "knowledge",
    "id": "kn-abc123"
  },
  "gates": ["G1", "G5", "G6", "G7", "G11", "G14", "G15", "G16"],
  "metadata": {
    "ticket": "JIRA-123",
    "environment": "staging"
  }
}
```

**Response (202 Accepted):**
```json
{
  "assessment_id": "asm-abc123def456",
  "status": "PENDING",
  "created_at": "2026-01-15T10:30:00Z",
  "_links": {
    "self": "/assessments/asm-abc123def456",
    "status": "/assessments/asm-abc123def456/status",
    "report": "/assessments/asm-abc123def456/report"
  }
}
```

### Get Assessment Status

```http
GET /assessments/{assessment_id}/status
```

**Response (200):**
```json
{
  "assessment_id": "asm-abc123def456",
  "status": "COMPLETED",
  "overall_passed": false,
  "progress": 100,
  "started_at": "2026-01-15T10:30:00Z",
  "completed_at": "2026-01-15T10:30:12Z",
  "gate_progress": {
    "total": 16,
    "completed": 16,
    "passed": 13,
    "failed": 3
  }
}
```

### Get Assessment Result

```http
GET /assessments/{assessment_id}
```

**Response (200):**
```json
{
  "assessment_id": "asm-abc123def456",
  "assessment_type": "FULL",
  "overall_passed": false,
  "gate_results": {
    "G1": {
      "gate_id": "G1",
      "passed": true,
      "score": 1.0,
      "evidence_ids": ["ev-1", "ev-2"],
      "failure_mode": null,
      "law_violations": [],
      "duration_ms": 150,
      "details": {}
    },
    "G5": {
      "gate_id": "G5",
      "passed": false,
      "score": 0.0,
      "evidence_ids": [],
      "failure_mode": "EPISTEMIC_VIOLATION",
      "law_violations": ["LAW-010", "LAW-011"],
      "duration_ms": 320,
      "details": {
        "violations": [
          {"type": "PropagationViolation", "evidence_id": "ev-15", "expected": "measured", "actual": "inferred"}
        ]
      }
    }
  },
  "constitutional_halt": {
    "active": true,
    "reason": "Critical gate failures: G5, G11",
    "since": "2026-01-15T10:30:12Z",
    "min_authority_to_lift": "A5"
  },
  "review": {
    "review_id": "rev-xyz789",
    "priority": "CONSTITUTIONAL",
    "status": "PENDING",
    "required_authority": "A5"
  },
  "evidence_package": {
    "package_hash": "sha256:abc123...",
    "signature": "ed25519:def456...",
    "evidence_count": 47
  },
  "completed_at": "2026-01-15T10:30:12Z",
  "duration_ms": 12500
}
```

### Get Assessment Report

```http
GET /assessments/{assessment_id}/report?format=markdown
```

**Query Parameters:**
- `format`: `json`, `markdown`, `html`, `yaml`, `text` (default: `json`)

**Response:** Report in requested format

### List Assessments

```http
GET /assessments?type=FULL&status=COMPLETED&from=2026-01-01&to=2026-01-31&limit=50
```

**Query Parameters:**
- `type`: `FULL`, `TARGETED`, `RAPID`, `DOMAIN`, `REMEDIATION`
- `status`: `PENDING`, `RUNNING`, `COMPLETED`, `FAILED`
- `from`: ISO date
- `to`: ISO date
- `limit`: Max results (default: 50, max: 200)
- `offset`: Pagination offset

**Response (200):**
```json
{
  "assessments": [...],
  "total": 142,
  "limit": 50,
  "offset": 0
}
```

---

## Evidence Endpoints

### Submit Evidence

```http
POST /evidence
```

**Request:**
```json
{
  "content": "base64-encoded-content",
  "epistemic_status": "measured",
  "domain": "ml",
  "tags": ["training", "validation"],
  "assessment_id": "asm-abc123",
  "derived_from": ["ev-parent1", "ev-parent2"],
  "assumptions": ["sensor calibrated", "environment stable"],
  "assumptions_declared": true
}
```

**Response (201):**
```json
{
  "evidence_id": "ev-abc123def456",
  "content_hash": "sha256:abc123...",
  "epistemic_status": "measured",
  "domain": "ml",
  "created_at": "2026-01-15T10:30:00Z",
  "retained_until": "2033-01-15T10:30:00Z"
}
```

### Get Evidence

```http
GET /evidence/{evidence_id}?verify=true
```

**Response (200):**
```json
{
  "evidence_id": "ev-abc123def456",
  "content": "base64-encoded-content",
  "content_hash": "sha256:abc123...",
  "epistemic_status": "measured",
  "source_identity": "analyst-01:A2:ucies:assessment:execute",
  "domain": "ml",
  "tags": ["training", "validation"],
  "derived_from": ["ev-parent1"],
  "supersedes_id": null,
  "tombstone": false,
  "context_snapshot": {...},
  "assumptions": ["sensor calibrated"],
  "assumptions_declared": true,
  "created_at": "2026-01-15T10:30:00Z",
  "retained_until": "2033-01-15T10:30:00Z",
  "verified": true
}
```

### Verify Evidence

```http
POST /evidence/verify
```

**Request:**
```json
{
  "assessment_id": "asm-abc123",
  "evidence_ids": ["ev-1", "ev-2"]
}
```

**Response (200):**
```json
{
  "results": [
    {"evidence_id": "ev-1", "valid": true, "reason": null},
    {"evidence_id": "ev-2", "valid": false, "reason": "HASH_MISMATCH"}
  ],
  "all_valid": false
}
```

### List Evidence

```http
GET /evidence?domain=ml&epistemic_status=measured&assessment_id=asm-abc123&limit=100
```

---

## Knowledge Endpoints

### Create Knowledge

```http
POST /knowledge
```

**Request:**
```json
{
  "title": "Model Accuracy Threshold",
  "content": "Model must achieve >95% accuracy on test set",
  "domain": "ml",
  "scope": "ucies:ml:model:accuracy",
  "epistemic_status": "measured",
  "evidence_ids": ["ev-1", "ev-2"],
  "canonical_key": "ucies:ml:accuracy:threshold"
}
```

**Response (201):**
```json
{
  "knowledge_id": "kn-abc123",
  "state": "DRAFT",
  "epistemic_status": "measured",
  "created_at": "2026-01-15T10:30:00Z"
}
```

### Transition Knowledge State

```http
POST /knowledge/{knowledge_id}/transition
```

**Request:**
```json
{
  "new_state": "PROPOSED",
  "rationale": "Ready for gate evaluation",
  "supersedes": "kn-old456"
}
```

**Response (200):**
```json
{
  "knowledge_id": "kn-abc123",
  "previous_state": "DRAFT",
  "new_state": "PROPOSED",
  "transitioned_at": "2026-01-15T10:35:00Z"
}
```

### Get Knowledge

```http
GET /knowledge/{knowledge_id}?lineage=true
```

### Query Knowledge

```http
GET /knowledge?state=PUBLISHED&domain=ml&scope=ucies:ml:*&limit=50
```

---

## Gate Endpoints

### Evaluate Gate

```http
POST /gates/{gate_id}/evaluate
```

**Request:**
```json
{
  "assessment_id": "asm-abc123",
  "evidence_ids": ["ev-1", "ev-2", "ev-3"]
}
```

### List Gates

```http
GET /gates
```

**Response (200):**
```json
{
  "gates": [
    {
      "id": "G1",
      "name": "Provenance Chain",
      "laws": ["LAW-001", "LAW-002", "LAW-003"],
      "critical": true,
      "timeout_seconds": 30,
      "weight": 1.0
    }
  ]
}
```

---

## Review Endpoints

### Create Review

```http
POST /reviews
```

**Request:**
```json
{
  "assessment_id": "asm-abc123",
  "priority": "CONSTITUTIONAL",
  "required_authority": "A5"
}
```

### Get Review

```http
GET /reviews/{review_id}
```

### Record Decision

```http
POST /reviews/{review_id}/decisions
```

**Request:**
```json
{
  "decision": "CONDITIONAL_PASS",
  "rationale": "Fix epistemic status propagation",
  "conditions": [
    {
      "description": "Fix G5 propagation for ev-15",
      "gate_id": "G5",
      "verification_method": "GATE_RE_EVALUATION",
      "success_criteria": {"gate": "G5", "evidence_id": "ev-15"},
      "deadline": "2026-01-22T10:00:00Z"
    }
  ],
  "waivers": []
}
```

### Examine Review Evidence

```http
GET /reviews/{review_id}/evidence
```

### List Reviews

```http
GET /reviews?status=PENDING&priority=CONSTITUTIONAL
```

---

## Remediation Endpoints

### Generate Plan

```http
POST /remediation/plans
```

**Request:**
```json
{
  "assessment_id": "asm-abc123",
  "failed_gates": ["G5", "G11", "G14"]
}
```

### Get Plan

```http
GET /remediation/plans/{plan_id}
```

### Approve Plan

```http
POST /remediation/plans/{plan_id}/approve
```

**Request:**
```json
{
  "approver": "carol.steward:A4:ucies:governance:approve",
  "rationale": "Plan addresses all failure modes"
}
```

### Start Execution

```http
POST /remediation/plans/{plan_id}/start
```

**Request:**
```json
{
  "executor": "bob.engineer:A3:ucies:model:deploy"
}
```

### Execute Action

```http
POST /remediation/plans/{plan_id}/actions/{action_id}/execute
```

**Request:**
```json
{
  "executor": "bob.engineer:A3:ucies:model:deploy",
  "result_evidence_ids": ["ev-new1", "ev-new2"]
}
```

### Verify Plan

```http
POST /remediation/plans/{plan_id}/verify
```

**Request:**
```json
{
  "verifier": "carol.steward:A4:ucies:governance:approve"
}
```

### List Plans

```http
GET /remediation/plans?status=IN_PROGRESS
```

---

## Constitutional Halt Endpoints

### Get Halt Status

```http
GET /halt/status
```

**Response (200):**
```json
{
  "active": false,
  "reason": null,
  "since": null,
  "min_authority_to_lift": "A5"
}
```

### Lift Halt

```http
POST /halt/lift
```

**Request:**
```json
{
  "assessment_id": "asm-abc123",
  "reason": "Critical gates re-evaluated and passed",
  "review_id": "rev-xyz789"
}
```

**Requires:** A5+ authority

---

## Domain Endpoints

### Sync Domain

```http
POST /domains/{domain}/sync
```

**Request:**
```json
{
  "source": "https://ontology.example.com/ml-ontology.ttl",
  "concept": "accuracy_metric"
}
```

### Import Domain Knowledge

```http
POST /domains/{domain}/import
```

**Request:**
```json
{
  "concept": "accuracy_metric"
}
```

---

## Health Endpoints

### Liveness

```http
GET /health/live
```

**Response (200):**
```json
{"alive": true}
```

### Readiness

```http
GET /health/ready
```

**Response (200):**
```json
{
  "ready": true,
  "constitutional_halt_active": false,
  "components": {
    "database": "healthy",
    "gate_engine": "healthy",
    "memory_stores": "healthy"
  }
}
```

### Detailed Health

```http
GET /health/detailed
```

**Response (200):**
```json
{
  "version": "1.0.0",
  "uptime_seconds": 3600,
  "memory_usage_mb": 512,
  "database_sizes": {
    "evidence": "128MB",
    "knowledge": "64MB",
    "decisions": "32MB",
    "models": "256MB",
    "processes": "16MB",
    "domain": "8MB",
    "working": "4MB"
  },
  "constitutional_halt": {"active": false},
  "active_assessments": 3,
  "pending_reviews": 2
}
```

---

## Metrics Endpoint

```http
GET /metrics
```

Returns Prometheus-format metrics.

---

## OpenAPI Specification

Full OpenAPI 3.1 specification available at:
```
GET /openapi.json
```

Or browse interactive docs at:
```
GET /docs          # Swagger UI
GET /redoc         # ReDoc
```
