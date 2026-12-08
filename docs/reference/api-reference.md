# API Reference

Complete API reference for UCIES Ω∞ Constitutional Governance Framework.

## Base URL

```
Production:  https://api.ucies.example.com/api/v1
Staging:     https://staging-api.ucies.example.com/api/v1
Development: http://localhost:8000/api/v1
```

## Authentication

All endpoints require `X-Caller-Identity` header:

```
X-Caller-Identity: <identity>:<authority>:<scope>
```

Example:
```
X-Caller-Identity: analyst-01:A2:ucies:assessment:execute
```

### Authority Levels

| Level | Code | Description |
|-------|------|-------------|
| Observer | A0 | Read-only |
| Operator | A1 | Execute assessments |
| Analyst | A2 | Create evidence, manage knowledge |
| Engineer | A3 | Modify processes, deploy models |
| Steward | A4 | **Recommendation ceiling** (LAW-027) |
| Governor | A5 | Lift constitutional halts |
| Architect | A6 | Modify laws/gates/ontology |
| Sovereign | A7 | Constitutional amendments |

---

## Common Headers

| Header | Required | Description |
|--------|----------|-------------|
| `X-Caller-Identity` | Yes | Caller identity with authority |
| `Content-Type` | Yes | `application/json` |
| `Accept` | No | `application/json` (default) |
| `Idempotency-Key` | No | For idempotent operations |

---

## Error Responses

All errors follow RFC 7807 Problem Details:

```json
{
  "type": "https://api.ucies.example.com/errors/AUTHORIZATION_FAILED",
  "title": "Authorization Failed",
  "status": 403,
  "detail": "Insufficient authority: requires A5, caller has A2",
  "instance": "/assessments/asm-abc123",
  "error_code": "AUTHORIZATION_FAILED"
}
```

### Error Codes

| Code | HTTP | Description |
|------|------|-------------|
| `VALIDATION_ERROR` | 400 | Request validation failed |
| `AUTHENTICATION_FAILED` | 401 | Missing/invalid caller identity |
| `AUTHORIZATION_FAILED` | 403 | Insufficient authority/scope |
| `NOT_FOUND` | 404 | Resource not found |
| `CONFLICT` | 409 | Resource conflict |
| `CONSTITUTIONAL_HALT` | 503 | Constitutional halt active |
| `INTERNAL_ERROR` | 500 | Server error |

---

## Assessments

### Create Assessment

```http
POST /assessments
```

**Request Body:**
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

**Response (202):**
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

### List Assessments

```http
GET /assessments?type=FULL&status=COMPLETED&from=2026-01-01&to=2026-01-31&limit=50
```

---

## Evidence

### Submit Evidence

```http
POST /evidence
```

**Request Body:**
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

### Verify Evidence

```http
POST /evidence/verify
```

**Request Body:**
```json
{
  "assessment_id": "asm-abc123",
  "evidence_ids": ["ev-1", "ev-2"]
}
```

### List Evidence

```http
GET /evidence?domain=ml&epistemic_status=measured&assessment_id=asm-abc123&limit=100
```

---

## Knowledge

### Create Knowledge

```http
POST /knowledge
```

**Request Body:**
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

**Request Body:**
```json
{
  "new_state": "PROPOSED",
  "rationale": "Ready for gate evaluation",
  "supersedes": "kn-old456"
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

## Gates

### Evaluate Gate

```http
POST /gates/{gate_id}/evaluate
```

**Request Body:**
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

---

## Reviews

### Create Review

```http
POST /reviews
```

**Request Body:**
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

**Request Body:**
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

## Remediation

### Generate Plan

```http
POST /remediation/plans
```

**Request Body:**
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

**Request Body:**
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

**Request Body:**
```json
{
  "executor": "bob.engineer:A3:ucies:model:deploy"
}
```

### Execute Action

```http
POST /remediation/plans/{plan_id}/actions/{action_id}/execute
```

**Request Body:**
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

**Request Body:**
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

## Constitutional Halt

### Get Halt Status

```http
GET /halt/status
```

### Lift Halt

```http
POST /halt/lift
```

**Request Body:**
```json
{
  "assessment_id": "asm-abc123",
  "reason": "Critical gates re-evaluated and passed",
  "review_id": "rev-xyz789"
}
```

---

## Domains

### Sync Domain

```http
POST /domains/{domain}/sync
```

**Request Body:**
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

**Request Body:**
```json
{
  "concept": "accuracy_metric"
}
```

---

## Health

### Liveness

```http
GET /health/live
```

### Readiness

```http
GET /health/ready
```

### Detailed Health

```http
GET /health/detailed
```

---

## Metrics

```http
GET /metrics
```

Returns Prometheus-format metrics.

---

## OpenAPI Specification

```http
GET /openapi.json
```

Interactive docs:
- Swagger UI: `GET /docs`
- ReDoc: `GET /redoc`
