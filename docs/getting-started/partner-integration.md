# Partner Integration Guide

**Version**: 1.0  
**Audience**: Technology partners, system integrators, ISVs, API consumers  
**Prerequisites**: UCIES API access, partner agreement executed

---

## Overview

This guide enables partners to integrate with UCIES Ω∞ for:
- **Embedded Governance**: Ship UCIES as part of your AI/ML platform
- **Assessment Services**: Offer CACA assessments to mutual customers
- **Evidence Collection**: Automate evidence ingestion from your tools
- **Compliance Reporting**: Generate constitutional compliance artifacts

### Integration Patterns

| Pattern | Use Case | Authority Required | Complexity |
|---------|----------|-------------------|------------|
| **API Consumer** | Trigger assessments, read results | A1–A2 | Low |
| **Evidence Provider** | Push evidence from your platform | A2 | Medium |
| **Domain Operator** | Manage customer domains | A3–A4 | High |
| **Governance Partner** | Full constitutional operations | A4–A5 | Very High |

---

## Getting Started

### 1. Partner Registration

```bash
# 1. Request partner access via partner portal
# 2. Receive: partner_id, client_id, client_secret
# 3. Configure OAuth2 client credentials flow

# Token endpoint
POST https://api.ucies.company.com/oauth2/token
Content-Type: application/x-www-form-urlencoded

grant_type=client_credentials&
client_id=partner_abc123&
client_secret=secret_xyz789&
scope=ucies:read ucies:write ucies:assess
```

**Response:**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "Bearer",
  "expires_in": 3600,
  "scope": "ucies:read ucies:write ucies:assess"
}
```

### 2. SDK Installation

```bash
# Python
pip install ucies-partner-sdk

# TypeScript/Node
npm install @ucies/partner-sdk

# Go
go get github.com/echelonx-ventures/ucies-partner-go
```

### 3. First API Call

```python
from ucies_partner import PartnerClient

client = PartnerClient(
    partner_id="partner_abc123",
    client_secret="secret_xyz789",
    base_url="https://api.ucies.company.com"
)

# Verify connectivity
health = client.health_check()
print(f"UCIES Status: {health.status}")  # "HEALTHY" or "CONSTITUTIONAL_HALT"
```

---

## Pattern 1: API Consumer (Read/Assess)

### Capabilities
- List domains accessible to partner
- Trigger assessments on customer domains
- Retrieve assessment reports
- Monitor gate statuses

### Required Scopes
- `ucies:read` — Read domains, assessments, reports
- `ucies:assess` — Trigger assessments

### Example: Run Compliance Assessment

```python
# Trigger a TARGETED assessment for EU AI Act compliance
assessment = client.assessments.trigger(
    domain="customer-finance",
    assessment_type="TARGETED",
    gates=["G1", "G5", "G6", "G7", "G11", "G14", "G15", "G16"],  # Critical gates
    knowledge_ids=["know-eu-ai-act-001", "know-model-card-042"],
    metadata={
        "regulation": "EU_AI_ACT",
        "article": "Article 9-15",
        "partner": "partner_abc123"
    }
)

# Poll for completion
while assessment.status in ["PENDING", "RUNNING"]:
    time.sleep(10)
    assessment = client.assessments.get(assessment.id)

# Get report
report = client.reports.get(assessment.report_id, format="html")
with open("eu-ai-act-assessment.html", "w") as f:
    f.write(report.content)
```

### Webhook for Async Results

```python
# Register webhook
client.webhooks.register(
    url="https://partner.com/webhooks/ucies",
    events=["assessment.completed", "assessment.halted", "gate.failed"],
    secret="webhook-secret-xyz"
)

# Handle webhook
@app.post("/webhooks/ucies")
async def handle_ucies_webhook(request: Request):
    payload = await request.json()
    signature = request.headers.get("X-UCIES-Signature")
    
    if not verify_signature(payload, signature, "webhook-secret-xyz"):
        raise HTTPException(401, "Invalid signature")
    
    if payload["event"] == "assessment.completed":
        await process_completed_assessment(payload["assessment_id"])
    elif payload["event"] == "constitutional_halt":
        await alert_on_call_team(payload)
```

---

## Pattern 2: Evidence Provider (Push Evidence)

### Capabilities
- Append evidence to customer domains
- Verify evidence integrity
- Batch evidence submission
- Automatic provenance chaining

### Required Scopes
- `ucies:write` — Write evidence, knowledge
- `ucies:evidence` — Evidence-specific operations

### Evidence Schema

```json
{
  "domain_id": "customer-finance",
  "content": {
    "model_version": "fraud-detector-v3.2.1",
    "training_data_hash": "sha256:abc123...",
    "evaluation_results": {
      "accuracy": 0.987,
      "precision": 0.972,
      "recall": 0.981,
      "fairness_metrics": {
        "demographic_parity": 0.02,
        "equal_opportunity": 0.015
      }
    },
    "feature_importance": {...},
    "data_lineage": [...]
  },
  "source": "ml-platform-automated",
  "acquisition_method": "automated-pipeline",
  "pipeline": {
    "name": "model-training-v3",
    "version": "3.2.1",
    "commit": "git:abc123def",
    "parameters": {"learning_rate": 0.001, "epochs": 100},
    "environment": "k8s:ml-training-prod",
    "random_seed": 42
  },
  "hash": "sha256:computed-hash...",
  "timestamp": "2026-01-15T10:30:00Z",
  "context": {
    "domain": "finance",
    "scope": "fraud-detection",
    "regulation": ["SOX", "PCI-DSS"]
  }
}
```

### Batch Submission

```python
# Submit multiple evidence items atomically
evidence_batch = [
    EvidenceItem(...),
    EvidenceItem(...),
    EvidenceItem(...)
]

result = client.evidence.batch_append(
    domain="customer-finance",
    items=evidence_batch,
    transaction_id="batch-2026-01-15-001"
)

# result: {"accepted": 3, "rejected": 0, "evidence_ids": ["ev-001", "ev-002", "ev-003"]}
```

### Automated Evidence Pipeline

```yaml
# .github/workflows/evidence-pipeline.yml
name: UCIES Evidence Submission
on:
  workflow_run:
    workflows: ["Model Training"]
    types: [completed]

jobs:
  submit-evidence:
    if: ${{ success() }}
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Collect artifacts
        uses: actions/download-artifact@v4
      - name: Build evidence package
        run: |
          python scripts/build_evidence.py \
            --model-card model-card.json \
            --eval-results eval-results.json \
            --lineage data-lineage.json \
            --output evidence-package.json
      - name: Submit to UCIES
        uses: echelonx-ventures/ucies-evidence-action@v1
        with:
          partner-id: ${{ secrets.UCIES_PARTNER_ID }}
          client-secret: ${{ secrets.UCIES_CLIENT_SECRET }}
          domain: customer-finance
          evidence-file: evidence-package.json
```

---

## Pattern 3: Domain Operator (Manage Domains)

### Capabilities
- Register/configure customer domains
- Manage cross-domain transfer policies
- Configure retention per domain
- Monitor domain health

### Required Scopes
- `ucies:domain:manage` — Full domain lifecycle
- `ucies:transfer:manage` — Cross-domain transfers
- `ucies:retention:manage` — Retention configuration

### Domain Registration (White-Label)

```python
# Register domain on behalf of customer
domain = client.domains.register(
    domain_id="customer-hr",
    name="Human Resources",
    description="HR AI systems governance",
    retention_years=1,
    encryption_key_id="kms-key-customer-hr",
    metadata={
        "customer_id": "cust_789",
        "partner_id": "partner_abc123",
        "billing_plan": "enterprise"
    }
)

# Configure transfer policies
client.domains.set_transfer_policy(
    source_domain="customer-hr",
    target_domain="customer-finance",
    allowed_gates=["G2", "G8"],
    requires_approval_level="A3",
    auto_approve=False
)
```

### Domain Health Monitoring

```python
# Get domain health summary
health = client.domains.get_health("customer-hr")

# health:
# {
#   "status": "HEALTHY",
#   "knowledge_count": 1247,
#   "evidence_count": 3891,
#   "last_assessment": "2026-01-15T08:00:00Z",
#   "gate_pass_rate": 0.992,
#   "retention_compliance": true,
#   "active_legal_holds": 0,
#   "contamination_findings": 0
# }

# Stream real-time events
async for event in client.domains.stream_events("customer-hr"):
    if event.type == "CONTAMINATION_DETECTED":
        await alert_security_team(event)
    elif event.type == "RETENTION_VIOLATION":
        await create_compliance_ticket(event)
```

---

## Pattern 4: Governance Partner (Full Operations)

### Capabilities
- Constitutional halt management (A5)
- Reviewer workflow administration
- Exception registry management
- Authority delegation

### Required Scopes
- `ucies:halt:manage` — Constitutional halt lift
- `ucies:review:manage` — Reviewer assignments, decisions
- `ucies:exception:manage` — Exception create/revoke
- `ucies:authority:manage` — Identity/authority registry

### Constitutional Halt Response (A5 Only)

```python
# Check halt status
halt = client.halt.get_status()

if halt.active:
    # Investigate
    assessment = client.assessments.get(halt.assessment_id)
    gate_result = client.gates.get_evaluation(halt.assessment_id, halt.failed_gate)
    
    # If false positive → lift
    if is_false_positive(gate_result):
        client.halt.lift(
            halt_id=halt.id,
            reason="G6 false positive: evidence threshold calculation bug fixed in v1.2.3. Evidence chain verified intact.",
            authority="A5"
        )
    
    # If real → escalate
    else:
        client.halt.escalate(
            halt_id=halt.id,
            reason="Suspected evidence chain compromise in finance domain. Requires A7 review.",
            authority="A5"
        )
```

### Reviewer Workflow Management

```python
# Assign reviewer to pending review
review = client.reviews.get_pending(oldest_first=True)[0]

client.reviews.assign(
    review_id=review.id,
    reviewer_id="reviewer-senior-001",  # Must have A3+
    due_date="2026-01-20T17:00:00Z"
)

# Submit review decision
client.reviews.decide(
    review_id=review.id,
    decision="APPROVE",  # APPROVE, REJECT, CONDITIONAL_PASS
    rationale="All critical gates pass. G3 non-determinism documented and bounded.",
    conditions=[  # Only for CONDITIONAL_PASS
        {
            "gate": "G3",
            "remediation_plan": "plan-repro-2026-001",
            "deadline": "2026-02-15T00:00:00Z"
        }
    ],
    authority="A3"
)
```

### Exception Management

```python
# Create temporary exception (A5+)
exception = client.exceptions.create(
    gate_id="G12",
    owner="partner-integration-team",
    reason="Third-party API latency causes intermittent uncertainty quantification gaps",
    expiry_date="2026-06-30",
    adr_reference="ADR-014",
    authority="A5"
)

# Monitor exception utilization
usage = client.exceptions.get_usage(exception.id)
# {"times_invoked": 47, "last_invoked": "2026-01-14T22:00:00Z", "assessments_affected": 23}

# Revoke early if resolved
client.exceptions.revoke(
    exception_id=exception.id,
    reason="Third-party API upgraded, uncertainty quantification restored",
    authority="A5"
)
```

---

## Authentication & Authorization

### OAuth2 Scopes

| Scope | Description | Min Authority |
|-------|-------------|---------------|
| `ucies:read` | Read domains, knowledge, assessments, reports | A1 |
| `ucies:write` | Write evidence, knowledge, process steps | A2 |
| `ucies:assess` | Trigger assessments | A2 |
| `ucies:evidence` | Evidence-specific operations | A2 |
| `ucies:domain:manage` | Domain lifecycle, transfer policies | A3 |
| `ucies:transfer:manage` | Cross-domain transfers | A3 |
| `ucies:retention:manage` | Retention configuration | A4 |
| `ucies:review:manage` | Reviewer workflow | A3 |
| `ucies:exception:manage` | Exception registry | A5 |
| `ucies:halt:manage` | Constitutional halt | A5 |
| `ucies:authority:manage` | Identity/authority registry | A5 |

### Token Exchange (On-Behalf-Of)

For partners acting on behalf of customers:

```python
# Exchange partner token for customer-scoped token
customer_token = client.auth.exchange_token(
    subject_token=partner_access_token,
    subject_token_type="urn:ietf:params:oauth:token-type:access_token",
    actor_token=customer_delegation_token,  # Customer-issued delegation
    actor_token_type="urn:ietf:params:oauth:token-type:jwt",
    scope="ucies:read ucies:assess ucies:domain:manage",
    requested_domain="customer-finance"
)

# Use customer-scoped client
customer_client = PartnerClient(
    access_token=customer_token.access_token,
    base_url="https://api.ucies.company.com"
)
```

### mTLS (High-Security Environments)

```python
# For partners requiring mutual TLS
client = PartnerClient(
    partner_id="partner_abc123",
    cert_file="/path/to/client.crt",
    key_file="/path/to/client.key",
    ca_file="/path/to/ca.crt",
    base_url="https://api.ucies.company.com"
)
```

---

## Rate Limits & Quotas

### Default Limits

| Operation | Limit | Window | Burst |
|-----------|-------|--------|-------|
| Read operations | 1000 req/min | Rolling | 200 |
| Write operations | 200 req/min | Rolling | 50 |
| Assessments | 50 triggers/min | Rolling | 10 |
| Evidence batch | 10 batches/min | Rolling | 3 |
| Domain operations | 20 req/min | Rolling | 5 |

### Quota Headers

```http
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 847
X-RateLimit-Reset: 1705324800
X-RateLimit-Window: 60
```

### Handling 429 Responses

```python
import time
from ucies_partner.exceptions import RateLimitExceeded

def with_retry(func, max_retries=3):
    for attempt in range(max_retries):
        try:
            return func()
        except RateLimitExceeded as e:
            if attempt == max_retries - 1:
                raise
            wait_time = e.retry_after or (2 ** attempt)
            time.sleep(wait_time)
```

---

## Error Handling

### Standard Error Format

```json
{
  "error": {
    "code": "GATE_EVALUATION_FAILED",
    "message": "Gate G3 evaluation failed: reproducibility seed missing",
    "details": {
      "gate_id": "G3",
      "assessment_id": "assess-abc123",
      "missing_fields": ["pipeline.random_seed"],
      "evidence_refs": ["ev-001", "ev-002"]
    },
    "request_id": "req-xyz789",
    "timestamp": "2026-01-15T10:30:00Z"
  }
}
```

### Common Error Codes

| Code | HTTP Status | Cause | Resolution |
|------|-------------|-------|------------|
| `CONSTITUTIONAL_HALT_ACTIVE` | 503 | Global halt in effect | Wait for lift or contact A5 |
| `AUTHORITY_INSUFFICIENT` | 403 | Caller lacks required authority | Elevate authority or delegate |
| `GATE_EVALUATION_FAILED` | 422 | Gate logic returned FAILED | Check gate details, remediate |
| `DOMAIN_NOT_FOUND` | 404 | Domain ID invalid | Verify domain registration |
| `EVIDENCE_INTEGRITY_VIOLATION` | 422 | Hash mismatch or missing fields | Recompute evidence |
| `KNOWLEDGE_STATE_INVALID` | 422 | Illegal state transition | Follow state machine |
| `TRANSFER_REJECTED` | 422 | G2/G8 gate failure | Coordinate domain owners |
| `RETENTION_VIOLATION` | 409 | Delete blocked by retention/hold | Check legal holds |
| `RATE_LIMIT_EXCEEDED` | 429 | Too many requests | Back off, respect headers |
| `PARTNER_QUOTA_EXCEEDED` | 403 | Monthly quota exhausted | Upgrade plan or wait |

---

## Testing & Certification

### Sandbox Environment

```bash
# Sandbox base URL
https://api-sandbox.ucies.company.com

# Pre-configured test domains
# - sandbox-partner-test (A2 authority)
# - sandbox-customer-demo (A1 authority)

# Test credentials (rotate weekly)
PARTNER_ID=partner_sandbox_test
CLIENT_SECRET=sandbox_secret_weekly_rotating
```

### Integration Test Suite

```python
# tests/integration/test_partner_integration.py
import pytest
from ucies_partner import PartnerClient

class TestPartnerIntegration:
    @pytest.fixture
    def client(self):
        return PartnerClient(
            partner_id="partner_sandbox_test",
            client_secret="sandbox_secret_...",
            base_url="https://api-sandbox.ucies.company.com"
        )
    
    def test_health_check(self, client):
        health = client.health_check()
        assert health.status in ["HEALTHY", "CONSTITUTIONAL_HALT"]
    
    def test_evidence_append_and_verify(self, client):
        ev_id = client.evidence.append(
            domain="sandbox-partner-test",
            content={"test": "data"},
            source="integration-test",
            acquisition_method="automated-test"
        )
        verified = client.evidence.verify(ev_id)
        assert verified.valid is True
    
    def test_assessment_trigger_and_report(self, client):
        # Create knowledge first
        know_id = client.knowledge.create(...)
        
        assessment = client.assessments.trigger(
            domain="sandbox-partner-test",
            assessment_type="RAPID",
            knowledge_ids=[know_id]
        )
        
        # Wait for completion (sandbox is fast)
        completed = client.assessments.wait_for(assessment.id, timeout=60)
        assert completed.status == "COMPLETED"
        
        report = client.reports.get(completed.report_id, format="json")
        assert report.data["overall_result"] in ["PASS", "CONDITIONAL_PASS"]
```

### Certification Checklist

Before production access, partners must demonstrate:

- [ ] **Authentication**: OAuth2 client credentials + token refresh
- [ ] **Evidence Integrity**: Hash computation, provenance chaining
- [ ] **Assessment Flow**: Trigger → poll → report retrieval
- [ ] **Error Handling**: 429 backoff, 503 halt handling, 403 authority
- [ ] **Webhook Security**: Signature verification, idempotency
- [ ] **Rate Limit Compliance**: Respect headers, implement backoff
- [ ] **Audit Trail**: All operations logged with request IDs
- [ ] **Data Residency**: Evidence stays in configured region

### Certification Process

1. **Self-Certification**: Run test suite, submit results
2. **Partner Review**: UCIES team reviews integration
3. **Load Test**: 24hr soak test at 50% production quota
4. **Security Review**: Penetration test of partner integration
5. **Production Credentials**: Issued upon sign-off

---

## Monitoring & Observability

### Partner Metrics (Prometheus)

```promql
# Assessment success rate by partner
rate(ucies_partner_assessments_total{partner="partner_abc123",result="passed"}[5m])
/
rate(ucies_partner_assessments_total{partner="partner_abc123"}[5m])

# Evidence submission latency
histogram_quantile(0.95, rate(ucies_partner_evidence_latency_seconds_bucket{partner="partner_abc123"}[5m]))

# API error rate
rate(ucies_partner_api_errors_total{partner="partner_abc123"}[5m])
```

### Grafana Dashboard

Import: `dashboards/ucies-partner-overview.json`

Panels:
- Assessment volume & success rate
- Evidence ingestion throughput
- API latency (p50, p95, p99)
- Error rate by type
- Quota utilization
- Webhook delivery success

### Alerting for Partners

```yaml
# Partner-specific alerts (configured by UCIES platform team)
- alert: UCIPPartnerHighErrorRate
  expr: |
    rate(ucies_partner_api_errors_total{partner="partner_abc123"}[5m]) 
    / rate(ucies_partner_api_requests_total{partner="partner_abc123"}[5m]) > 0.05
  for: 5m
  labels:
    severity: warning
    partner: partner_abc123
  annotations:
    summary: "Partner {{ $labels.partner }} error rate > 5%"

- alert: UCIPPartnerQuotaExhausted
  expr: |
    ucies_partner_quota_utilization{partner="partner_abc123"} > 0.9
  for: 0s
  labels:
    severity: warning
    partner: partner_abc123
  annotations:
    summary: "Partner {{ $labels.partner }} quota > 90% utilized"
```

---

## Security Considerations

### Data Protection

- **Encryption in Transit**: TLS 1.3 minimum (enforced)
- **Encryption at Rest**: AES-256 for all stored evidence/knowledge
- **Key Management**: Customer-controlled KMS keys per domain
- **Data Residency**: Domains pinned to regions (EU, US, APAC)

### Access Control

- **Least Privilege**: Scopes granted per integration pattern
- **Audit Logging**: All API calls logged to MEM-P (3-year retention)
- **Session Binding**: Tokens bound to IP/client fingerprint
- **Rotation**: Client secrets rotated quarterly (automated)

### Compliance

| Standard | Coverage | Evidence |
|----------|----------|----------|
| SOC 2 Type II | ✅ | Annual audit |
| ISO 27001 | ✅ | Certified |
| GDPR | ✅ | DPA available |
| HIPAA | ✅ | BAA available |
| FedRAMP | 🟡 | In progress |

---

## Support & SLA

### Support Tiers

| Tier | Response Time | Channels | Included |
|------|---------------|----------|----------|
| **Community** | Best effort | GitHub Discussions | Self-serve |
| **Standard** | 4 business hours | Email, Slack | Business hours |
| **Premium** | 1 hour (P1), 4 hours (P2) | 24/7 Phone, Slack, Email | Dedicated TAM |
| **Strategic** | 15 min (P0), 30 min (P1) | 24/7 Direct | Embedded engineer |

### SLA Targets

| Metric | Standard | Premium | Strategic |
|--------|----------|---------|-----------|
| API Availability | 99.5% | 99.9% | 99.95% |
| Assessment Latency (p95) | <30s | <15s | <10s |
| Evidence Ingestion (p95) | <5s | <2s | <1s |
| Support Response (P1) | 4 hours | 1 hour | 30 min |
| Support Response (P0) | N/A | 1 hour | 15 min |

### Escalation Contacts

| Issue Type | Contact | SLA |
|------------|---------|-----|
| Technical Integration | partners-support@ucies.company.com | Per tier |
| Security Incident | security@ucies.company.com | 15 min |
| Billing/Contract | partnerships@ucies.company.com | 2 business days |
| Feature Request | product@ucies.company.com | Quarterly review |
| Emergency (P0) | +1-XXX-XXX-XXXX (24/7) | Immediate |

---

## FAQ

### Q: Can we white-label UCIES for our customers?
**A:** Yes, with Governance Partner tier. You manage domains, assessments, and review workflows under your brand. UCIES runs in your infrastructure or our dedicated SaaS.

### Q: How do we handle customer data residency requirements?
**A:** Each domain is pinned to a region at creation. Evidence/knowledge never leaves the region. Cross-region transfers require explicit customer consent and A5 approval.

### Q: What happens during a constitutional halt?
**A:** All assessment APIs return 503. Evidence/knowledge reads still work. Your integration should handle 503 with exponential backoff and alert your on-call.

### Q: Can we run our own gate logic?
**A:** No. Gate logic is constitutional (LAW-001 through LAW-028) and runs only in UCIES. You provide evidence; UCIES evaluates gates.

### Q: How do we migrate from sandbox to production?
**A:** Complete certification → request production credentials → update base URL and credentials → run smoke tests → go live.

### Q: What's the difference between partner and customer APIs?
**A:** Partner APIs include domain management, cross-customer operations, and higher quotas. Customer APIs are scoped to their domains only.

---

## Resources

- [API Reference](../reference/api-reference.md)
- [Authentication Guide](../interfaces/rest-api.md#authentication)
- [Evidence Schema](../assessment/evidence-packages.md)
- [Gate Engine](../assessment/gate-engine.md)
- [Runbooks](../../operations/runbooks/)
- [Partner Portal](https://partners.ucies.company.com)
- [Status Page](https://status.ucies.company.com)
- [Changelog](https://github.com/echelonx-ventures/ucies/releases)

---

## Changelog

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2026-12-08 | Initial release |

---

**Document Owner:** Partner Engineering Team  
**Review Cadence:** Quarterly  
**Last Updated:** 2026-12-08