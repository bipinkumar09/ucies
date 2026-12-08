# Customer Onboarding Flow

**Version**: 1.0  
**Audience**: New customers, sales engineers, customer success  
**Prerequisites**: UCIES instance deployed (self-hosted or SaaS)

---

## Overview

This guide walks through the complete customer onboarding journey from initial engagement to production-ready UCIES deployment with constitutional governance active.

### Onboarding Phases

| Phase | Duration | Owner | Deliverable |
|-------|----------|-------|-------------|
| **1. Discovery** | 1–2 weeks | Sales Engineering | Requirements doc, architecture review |
| **2. Pilot Setup** | 1–2 weeks | Platform Team | Sandbox environment, sample assessments |
| **3. Configuration** | 1 week | Customer + Platform | Domain registry, authority mappings, retention |
| **4. Integration** | 2–4 weeks | Customer Engineering | API/SDK integration, CI/CD hooks |
| **5. Governance Activation** | 1 week | Constitutional Officer | Authority delegation, review workflows |
| **6. Production Cutover** | 1 week | Joint | Go-live checklist, monitoring, runbooks |
| **7. Steady State** | Ongoing | Customer Success | Quarterly reviews, capacity planning |

---

## Phase 1: Discovery (Weeks 1–2)

### 1.1 Initial Engagement

**Inputs Required:**
- [ ] Business use case document
- [ ] Current AI/ML governance gaps
- [ ] Regulatory requirements (GDPR, HIPAA, SOX, EU AI Act, etc.)
- [ ] Existing infrastructure (cloud, on-prem, hybrid)
- [ ] Team structure and authority hierarchy

**Deliverables:**
- [ ] Signed NDA / MSA
- [ ] Requirements specification (REQ registry)
- [ ] High-level architecture diagram
- [ ] Risk assessment (STRIDE per [threat model](../../reference/threat-model.md))

### 1.2 Architecture Review

**Review Checklist:**

| Area | Questions | Constitutional Impact |
|------|-----------|----------------------|
| **Domains** | How many domains? Cross-domain needs? | LAW-016 isolation |
| **Memory Classes** | Which classes needed? Retention requirements? | LAW-035 matrix |
| **Authority Levels** | Who holds A4–A7? Delegation model? | LAW-025, LAW-026 |
| **Assessment Types** | FULL/RAPID/TARGETED frequency? | LAW-030 halt triggers |
| **Evidence Sources** | Internal systems, external APIs, human input? | LAW-006, LAW-009 |
| **Integrations** | CI/CD, monitoring, ticketing, identity providers? | LAW-024 accountability |

**Output:** Signed Architecture Decision Record (ADR) for deployment pattern.

---

## Phase 2: Pilot Setup (Weeks 3–4)

### 2.1 Environment Provisioning

**Self-Hosted (Kubernetes):**
```bash
# 1. Clone deployment repo
git clone https://github.com/echelonx-ventures/ucies-deploy.git
cd ucies-deploy

# 2. Configure overlay
cp -r overlays/template overlays/customer-pilot
# Edit overlays/customer-pilot/kustomization.yaml

# 3. Deploy to pilot namespace
kubectl apply -k overlays/customer-pilot
```

**SaaS (Managed):**
- Platform team provisions dedicated namespace
- Customer receives API endpoint and credentials
- Default domains: `pilot`, `sandbox`

### 2.2 Default Domain Configuration

```yaml
# domains/pilot.yaml
domain_id: pilot
name: "Pilot Domain"
description: "Initial evaluation domain"
mem_u_pvc: ucies-pilot-mem-u
encryption_key_id: kms-key-pilot
retention_years: 1
status: ACTIVE
```

### 2.3 Sample Assessment Run

**Walkthrough Assessment:**
```bash
# 1. Create sample evidence
ucies evidence append \
  --domain pilot \
  --content '{"model":"test-v1","accuracy":0.92,"dataset":"sample-1k"}' \
  --source "ml-pipeline" \
  --method "automated-evaluation" \
  --hash sha256:abc123...

# 2. Create knowledge from evidence
ucies knowledge create \
  --domain pilot \
  --evidence-ref ev-abc123 \
  --claim "Model test-v1 achieves 92% accuracy on sample-1k" \
  --epistemic-status VERIFIED \
  --authority A2

# 3. Trigger RAPID assessment
ucies assessment trigger \
  --type RAPID \
  --domain pilot \
  --knowledge know-xyz789
```

**Success Criteria:**
- [ ] Assessment completes without constitutional halt
- [ ] All critical gates (G1, G5, G6, G7, G11, G14, G15, G16) pass
- [ ] Evidence package generated and verifiable
- [ ] Report generated in JSON and HTML formats

---

## Phase 3: Configuration (Week 5)

### 3.1 Domain Registry Setup

**Production Domains:**
```bash
# Register each business domain
for domain in finance hr legal engineering marketing; do
  ucies domain register \
    --domain-id $domain \
    --name "$domain Domain" \
    --retention-years 1 \
    --encryption-key kms-key-$domain
done
```

**Cross-Domain Transfers (if needed):**
```bash
# Configure allowed transfer paths (LAW-016)
ucies domain transfer-policy create \
  --source finance \
  --target risk \
  --allowed-gates G2,G8 \
  --requires-approval A3
```

### 3.2 Authority Delegation

**Identity Provider Integration:**
```yaml
# config/authority-mapping.yaml
authority_mapping:
  - identity_provider: okta
    group: ucies-constitutional-officers
    authority_level: A5
  - identity_provider: okta
    group: ucies-lead-reviewers
    authority_level: A4
  - identity_provider: okta
    group: ucies-analysts
    authority_level: A2
  - identity_provider: okta
    group: ucies-viewers
    authority_level: A1
```

**Delegation Matrix:**
| Role | Authority | Can Create | Can Review | Can Lift Halt | Can Approve Transfer |
|------|-----------|------------|------------|---------------|---------------------|
| Constitutional Officer | A5 | ✅ | ✅ | ✅ | ✅ |
| Lead Reviewer | A4 | ✅ | ✅ | ❌ | ✅ |
| Senior Analyst | A3 | ✅ | ✅ | ❌ | ✅ (execute) |
| Analyst | A2 | ✅ | ❌ | ❌ | ❌ |
| Viewer | A1 | ❌ | ❌ | ❌ | ❌ |

### 3.3 Retention Policy Configuration

```bash
# Set retention per memory class (LAW-035)
ucies retention configure \
  --class evidence \
  --years 7 \
  --legal-hold-support true

ucies retention configure \
  --class knowledge \
  --years 10

ucies retention configure \
  --class decisions \
  --permanent true

# Verify CronJobs deployed
kubectl get cronjobs -n ucies -l app=ucies-retention
```

### 3.4 Exception Registry (if needed)

```bash
# Temporary exception for pilot phase
ucies exception create \
  --gate G3 \
  --owner "pilot-team" \
  --reason "Non-deterministic ML model in evaluation" \
  --expiry 2026-03-31 \
  --adr ADR-014 \
  --authority A5
```

---

## Phase 4: Integration (Weeks 6–9)

### 4.1 API/SDK Integration

**Python SDK Setup:**
```python
# requirements.txt
ucies-sdk>=1.0.0

# client initialization
from ucies import UCiesClient

client = UCiesClient(
    base_url="https://api.ucies.company.com",
    caller_identity="svc-ml-platform",
    authority_level="A2",  # or from token
    timeout=30.0
)
```

**CI/CD Pipeline Integration:**
```yaml
# .github/workflows/ucies-assessment.yml
name: UCIES Assessment Gate
on:
  pull_request:
    types: [opened, synchronize, reopened]

jobs:
  caca-assessment:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Run UCIES Assessment
        uses: echelonx-ventures/ucies-github-action@v1
        with:
          assessment-type: TARGETED
          gates: "G3,G4,G14"
          domain: engineering
          authority: ${{ secrets.UCIES_AUTHORITY_TOKEN }}
```

### 4.2 Monitoring Integration

**Prometheus Alerting:**
```yaml
# prometheus/rules/ucies-customer.yml
groups:
  - name: ucies-customer-alerts
    rules:
      - alert: UCIESCustomerGateFailureRate
        expr: |
          rate(ucies_gate_evaluations_total{result="failed",domain="customer"}[5m]) > 0.1
        for: 2m
        labels:
          severity: warning
          team: platform
        annotations:
          summary: "High gate failure rate in customer domain"
          runbook: "https://docs.ucies.company.com/operations/runbooks/gate-failure"
```

**Grafana Dashboard Import:**
```bash
# Import pre-built dashboards
grafana dashboard import --file dashboards/ucies-overview.json
grafana dashboard import --file dashboards/ucies-gates-deepdive.json
```

### 4.3 Ticketing Integration

**Jira/ServiceNow Webhook:**
```python
# webhook handler for remediation tickets
@app.post("/webhooks/ucies/remediation")
async def handle_remediation(payload: RemediationPayload):
    if payload.gate_id in ["G1", "G5", "G6", "G7", "G11", "G14", "G15", "G16"]:
        # Critical gate → P1 ticket
        priority = "P1"
        assignee = "constitutional-officer"
    else:
        priority = "P2"
        assignee = "lead-reviewer"
    
    ticket = jira.create_issue(
        project="UCIES",
        summary=f"Gate {payload.gate_id} failed: {payload.assessment_id}",
        description=payload.details,
        priority=priority,
        assignee=assignee
    )
    return {"ticket_id": ticket.key}
```

---

## Phase 5: Governance Activation (Week 10)

### 5.1 Constitutional Officer Appointment

**Required Roles:**
- [ ] **Primary Constitutional Officer** (A5): 24/7 halt authority
- [ ] **Secondary Constitutional Officer** (A5): Backup
- [ ] **Lead Reviewers** (A4): Minimum 2 per domain
- [ ] **Reviewers** (A3): Domain experts

**Appointment Process:**
```bash
# Register constitutional officers
ucies identity register \
  --identity-id co-primary \
  --name "Primary Constitutional Officer" \
  --authority A5 \
  --contact "co-primary@company.com" \
  --pagerduty-key "PXXXXX"

ucies identity register \
  --identity-id co-secondary \
  --name "Secondary Constitutional Officer" \
  --authority A5 \
  --contact "co-secondary@company.com" \
  --pagerduty-key "PXXXXX"
```

### 5.2 Review Workflow Configuration

```yaml
# config/review-workflow.yaml
review_workflow:
  default_reviewer_level: A3
  escalation_levels:
    - timeout: 4h
      escalate_to: A4
    - timeout: 8h
      escalate_to: A5
    - timeout: 24h
      escalate_to: A7
  conditional_pass:
    max_deadline_days: 30
    max_extensions: 1
    requires_authority: A3
  remediation:
    plan_required: true
    approval_level: A3
    verification_required: true
```

### 5.3 Constitutional Halt Drill

**Tabletop Exercise (30 min):**
1. Simulate G1 failure via test assessment
2. Verify halt propagates to all pods
3. Practice investigation workflow
4. Execute lift with A5 authority
5. Document lessons learned

**Validation Checklist:**
- [ ] Alert fires in <30 seconds
- [ ] All API pods return 503 within 10 seconds
- [ ] War room channel auto-created
- [ ] A5 can lift halt via CLI and API
- [ ] Pods resume within 30 seconds of lift

---

## Phase 6: Production Cutover (Week 11)

### 6.1 Pre-Go-Live Checklist

| Category | Item | Verified |
|----------|------|----------|
| **Infrastructure** | K8s cluster HA (multi-AZ) | [ ] |
| **Infrastructure** | PVC backups tested (restore < RTO) | [ ] |
| **Infrastructure** | TLS certs valid >90 days | [ ] |
| **Infrastructure** | Network policies enforced | [ ] |
| **Infrastructure** | RBAC least-privilege verified | [ ] |
| **Data** | Domain registry complete | [ ] |
| **Data** | Retention CronJobs running | [ ] |
| **Data** | Encryption keys rotated | [ ] |
| **Governance** | Constitutional officers appointed | [ ] |
| **Governance** | Review workflows tested | [ ] |
| **Governance** | Exception registry reviewed | [ ] |
| **Monitoring** | All 21 alert rules active | [ ] |
| **Monitoring** | Dashboards accessible to team | [ ] |
| **Monitoring** | PagerDuty/Slack routing tested | [ ] |
| **Runbooks** | All 7 runbooks accessible | [ ] |
| **Runbooks** | Team trained on P0/P1 procedures | [ ] |
| **Integration** | CI/CD gates passing | [ ] |
| **Integration** | Webhook delivery verified | [ ] |
| **Documentation** | Architecture ADRs signed | [ ] |
| **Documentation** | Contact list distributed | [ ] |

### 6.2 Cutover Procedure

```bash
# 1. Final backup
ucies backup create --type full --tag "pre-go-live-$(date +%Y%m%d)"

# 2. Switch DNS to production endpoint
# (Platform team)

# 3. Enable production domains
ucies domain update --domain finance --status ACTIVE
ucies domain update --domain hr --status ACTIVE
# ... all production domains

# 4. Disable pilot domain
ucies domain update --domain pilot --status ARCHIVED

# 5. Verify first production assessment
ucies assessment trigger --type FULL --domain finance
```

### 6.3 Go/No-Go Decision

**Go Criteria (ALL required):**
- [ ] All pre-go-live checklist items ✅
- [ ] Constitutional halt drill passed
- [ ] A5 officers confirm readiness
- [ ] A6 Governance Board sign-off
- [ ] Rollback plan documented and tested

**No-Go → Rollback:**
1. Revert DNS
2. Reactivate pilot domain
3. Document blockers
4. Reschedule cutover

---

## Phase 7: Steady State Operations

### 7.1 Recurring Activities

| Frequency | Activity | Owner | Artifact |
|-----------|----------|-------|----------|
| **Daily** | Retention job verification | Platform | Retention report |
| **Daily** | Constitutional halt status | On-call | Status dashboard |
| **Weekly** | Gate failure trend review | A3+ | Weekly metrics report |
| **Weekly** | Legal hold review | A4 | Hold register |
| **Monthly** | Capacity planning | Platform | Capacity report |
| **Monthly** | Exception registry review | A5 | Exception status |
| **Quarterly** | Retention compliance audit | A5 | Compliance report |
| **Quarterly** | Constitutional officer drill | A5 | Drill report |
| **Quarterly** | Architecture review | A6 | ADR updates |
| **Annually** | Retention period review | A6 | LAW-035 amendment |
| **Annually** | Penetration test | Security | Pentest report |
| **Annually** | Disaster recovery test | Platform | DR report |

### 7.2 Quarterly Business Review (QBR)

**Agenda Template:**
1. **Metrics Review** (15 min)
   - Assessment volume, pass rates, halt frequency
   - Gate performance (latency, false positives)
   - Retention compliance
2. **Incident Review** (15 min)
   - P0/P1 incidents since last QBR
   - Root causes, preventive actions
3. **Governance Health** (10 min)
   - Authority delegation effectiveness
   - Review timeout rates
   - Exception utilization
4. **Roadmap & Capacity** (15 min)
   - Upcoming domain additions
   - Scaling requirements
   - Feature requests
5. **Action Items** (5 min)

### 7.3 Escalation Contacts

| Level | Role | Contact | SLA |
|-------|------|---------|-----|
| L1 | On-call Engineer | PagerDuty: ucies-platform | 15 min |
| L2 | Platform Lead | Slack: #ucies-platform-leads | 30 min |
| L3 | Constitutional Officer (A5) | PagerDuty: ucies-constitutional | 15 min |
| L4 | Governance Board (A6) | Email: governance@company.com | 2 hours |
| L5 | Constitutional Authority (A7) | Direct line | Immediate |
| L6 | Executive Sponsor | Direct line | Immediate |

---

## Troubleshooting Common Onboarding Issues

### Issue: "Assessment stuck in PENDING"
**Cause:** Constitutional halt active or gate engine unavailable
**Resolution:**
```bash
ucies halt status
# If active: follow constitutional-halt runbook
# If not: check gate-engine pods
kubectl get pods -n ucies -l app=ucies-gate-engine
```

### Issue: "Domain transfer rejected by G2/G8"
**Cause:** Knowledge contradicts target domain or coherence failure
**Resolution:**
```bash
# Run detailed gate evaluation
ucies gate evaluate G2 --transfer transfer-abc --verbose
ucies gate evaluate G8 --transfer transfer-abc --verbose

# Coordinate domain owners for alignment
# Or use conditional pass (A3+) with remediation plan
```

### Issue: "Retention job failing with 'database locked'"
**Cause:** Active assessment holding SQLite connection
**Resolution:**
```bash
# Check for long-running assessments
ucies assessment list --status RUNNING --older-than 1h

# If safe, kill assessment
ucies assessment cancel assess-long-running

# Re-run retention manually
kubectl create job --from=cronjob/ucies-retention-evidence \
  ucies-retention-evidence-manual-$(date +%s) -n ucies
```

### Issue: "Authority validation failing for valid user"
**Cause:** Identity provider sync delay or authority mapping error
**Resolution:**
```bash
# Verify identity in registry
ucies identity get --identity-id user@company.com

# Check authority mapping
ucies authority check --identity user@company.com --required A3

# Force sync if using external IdP
ucies identity sync --provider okta
```

---

## Success Metrics (First 90 Days)

| Metric | Target | Measurement |
|--------|--------|-------------|
| **Assessment Success Rate** | >95% | Passed / Total assessments |
| **Constitutional Halt Frequency** | <1/month | Halt events |
| **Mean Time to Review** | <4 hours | Review workflow metrics |
| **Gate False Positive Rate** | <2% | Conditional pass / total failures |
| **Retention Compliance** | 100% | Audit findings |
| **Onboarding Satisfaction** | >4.5/5 | Customer survey |

---

## Resources

- [Installation Guide](installation.md)
- [Configuration Reference](../reference/configuration.md)
- [API Reference](../reference/api-reference.md)
- [Runbooks](../../operations/runbooks/)
- [ADR Index](../../governance/adrs/index.md)
- [Support Escalation Matrix](../../support/escalation-matrix.md)
- [SLO/SLA Definitions](../../support/slo-sla.md)

---

## Feedback & Iteration

This onboarding flow is a living document. Submit improvements via:
- GitHub PR to `echelonx-ventures/ucies-docs`
- Internal ticket: `UCIES-DOCS-ONBOARDING`
- Quarterly review at QBR

**Document Owner:** Customer Success Team  
**Review Cadence:** Quarterly  
**Last Updated:** 2026-12-08