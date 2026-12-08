# Compliance Framework

Regulatory and standards compliance for UCIES Ω∞ Constitutional Governance Framework.

---

## Constitutional Compliance Laws

### LAW-035: Retention & Disposition
Mandatory retention periods per memory class (see [Memory Classes](../architecture/memory-classes.md)).

### LAW-036: Review & Appeal
Structured review workflow with constitutional appeal path (see [Review Workflow](../assessment/review-workflow.md)).

### LAW-037: Audit & Accountability
Comprehensive audit trail for all governance actions (LAW-011/012).

---

## Regulatory Mapping

| Regulation | Applicable Laws | Status | Evidence |
|------------|-----------------|--------|----------|
| **GDPR** (EU 2016/679) | LAW-009, LAW-010, LAW-011, LAW-012, LAW-035 | Compliant | DPIA, DPA, subject rights API |
| **CCPA/CPRA** (CA) | LAW-009, LAW-010, LAW-035 | Compliant | Data inventory, opt-out, deletion |
| **HIPAA** (US Healthcare) | LAW-029, LAW-031, LAW-032, LAW-033 | Aligned | BAA-ready, encryption, audit |
| **SOX** (US Financial) | LAW-011, LAW-012, LAW-035, LAW-037 | Aligned | Immutable logs, retention, access control |
| **EU AI Act** | LAW-001–LAW-028, LAW-030 | Designed for | Risk classification, conformity |
| **NIST AI RMF** | LAW-001–LAW-036 | Aligned | Govern, Map, Measure, Manage |
| **ISO 42001** (AI Mgmt) | LAW-001–LAW-036 | Aligned | AI governance system |

---

## GDPR Compliance Details

### Lawful Basis
| Processing | Basis | Constitutional Law |
|------------|-------|-------------------|
| Evidence storage | Legal obligation | LAW-009, LAW-010 |
| Assessment execution | Legitimate interest | LAW-025, LAW-026 |
| Identity registry | Legal obligation | LAW-033 |
| Audit logging | Legal obligation | LAW-011, LAW-012 |

### Data Subject Rights
| Right | Implementation | API Endpoint |
|-------|---------------|--------------|
| Access | Export all subject data | `GET /api/v1/compliance/subject/{id}/export` |
| Rectification | Update via governed interface | `PATCH /api/v1/compliance/subject/{id}` |
| Erasure | Retention-aware deletion | `DELETE /api/v1/compliance/subject/{id}` |
| Restriction | Processing freeze | `POST /api/v1/compliance/subject/{id}/restrict` |
| Portability | Standard format export | `GET /api/v1/compliance/subject/{id}/portability` |
| Objection | Opt-out from processing | `POST /api/v1/compliance/subject/{id}/object` |

### DPIA (Data Protection Impact Assessment)
Completed for:
- Evidence chain processing (high risk → mitigated by encryption, access control)
- Cross-domain knowledge transfer (medium risk → mitigated by provenance)
- Automated decision-making (constitutional review required)

---

## CCPA/CPRA Compliance

### Consumer Rights
- **Know**: Data categories, sources, purposes via `/api/v1/compliance/subject/{id}/export`
- **Delete**: Right to deletion with retention exceptions (LAW-035)
- **Opt-out**: Sale/sharing opt-out (no sale; sharing only for constitutional review)
- **Non-discrimination**: Equal service regardless of rights exercise

### Implementation
- `Do Not Sell` flag in identity registry (MEM-D)
- Automated deletion workflow respecting retention holds
- Annual privacy policy update

---

## HIPAA Alignment

### Administrative Safeguards
- **Security Officer**: A5 Constitutional Officer role
- **Workforce Training**: Required for A2+ access
- **Access Management**: Authority levels (A0–A7) enforce minimum necessary
- **Incident Response**: Constitutional halt + runbook (see [Security](../governance/security.md))

### Physical Safeguards
- **Facility Access**: Kubernetes node restrictions, cloud provider controls
- **Workstation Security**: Container hardening, non-root, seccomp
- **Device/Media**: Encrypted PVCs, no local storage

### Technical Safeguards
- **Access Control**: RBAC + API authority enforcement
- **Audit Controls**: Append-only logs, LAW-011/012
- **Integrity**: Cryptographic evidence chaining, LAW-001/002
- **Transmission**: mTLS 1.3, LAW-032

---

## EU AI Act Compliance

### Risk Classification
UCIES classifies as **High-Risk AI System** (Annex III: governance, justice, democratic processes).

### Requirements Mapping
| AI Act Article | UCIES Law | Implementation |
|----------------|-----------|----------------|
| Art. 9 (Risk Mgmt) | LAW-019, LAW-020 | G12 Uncertainty Quantification |
| Art. 10 (Data Governance) | LAW-001–LAW-016 | Provenance, evidence, domains |
| Art. 11 (Technical Docs) | LAW-011, LAW-012 | Evidence packages, audit trails |
| Art. 12 (Record Keeping) | LAW-035, LAW-037 | Retention, immutable logs |
| Art. 13 (Transparency) | LAW-015, LAW-023 | Context preservation, evidence sufficiency |
| Art. 14 (Human Oversight) | LAW-025–LAW-028, LAW-036 | Review workflow, constitutional authority |
| Art. 15 (Accuracy/Robustness) | LAW-003–LAW-008 | Reproducibility, falsifiability, epistemic integrity |
| Art. 17 (QMS) | LAW-025–LAW-028 | Governance compliance, constitutional alignment |

### Conformity Assessment
- **Internal**: Continuous via CACA gates
- **Notified Body**: Annual third-party audit (planned)
- **CE Marking**: Upon full conformity (target: v1.0)

---

## NIST AI RMF Alignment

### GOVERN
- **GOVERN-1**: Constitutional laws as governance policies
- **GOVERN-2**: Authority levels (A0–A7) define roles
- **GOVERN-3**: Review workflow ensures accountability
- **GOVERN-4**: Constitutional halt provides emergency stop

### MAP
- **MAP-1**: Domain scoping (LAW-016)
- **MAP-2**: Gate definitions map AI lifecycle
- **MAP-3**: Cross-domain contamination detection (G2, G8)
- **MAP-4**: Risk identification via uncertainty quantification (G12)

### MEASURE
- **MEASURE-1**: Gate evaluations as quantitative measures
- **MEASURE-2**: Evidence sufficiency scoring (G14)
- **MEASURE-3**: Constitutional alignment metric (G16)
- **MEASURE-4**: Continuous monitoring via Prometheus

### MANAGE
- **MANAGE-1**: Remediation plans (LAW-034)
- **MANAGE-2**: Review escalation (LAW-036)
- **MANAGE-3**: Constitutional halt (LAW-030)
- **MANAGE-4**: Continuous improvement via feedback

---

## ISO 42001 Alignment

### Clause Mapping
| ISO 42001 Clause | UCIES Implementation |
|------------------|---------------------|
| 4.1 Context | Domain architecture, stakeholder mapping |
| 4.2 Interested parties | Authority levels, review workflow |
| 4.3 Scope | Constitutional laws define boundaries |
| 5 Leadership | A6/A7 governance board, constitutional authority |
| 6 Planning | Risk assessment via G12, G16 |
| 7 Support | Evidence packages, training (A2+), documentation |
| 8 Operation | CACA pipeline, constitutional halt, review |
| 9 Performance | Metrics, alerts, assessments, audits |
| 10 Improvement | Remediation, retrospectives, law evolution |

---

## Audit & Certification

### Internal Audits
- **Frequency**: Quarterly
- **Scope**: All constitutional laws, gate implementations, retention
- **Authority**: A5+ Constitutional Officer
- **Output**: Audit report, remediation tracker

### External Audits
- **SOC 2 Type II**: Annual (in progress)
- **ISO 27001**: Planned 2026
- **EU AI Act Conformity**: Target 2026
- **NIST AI RMF Assessment**: Continuous

### Evidence for Auditors
| Artifact | Location | Retention |
|----------|----------|-----------|
| Evidence packages | MEM-E | 7 years |
| Audit logs | MEM-P | 3 years |
| Governance decisions | MEM-D | Permanent |
| Review records | MEM-D | Permanent |
| Remediation plans | MEM-D | Permanent |
| Constitutional halt logs | MEM-P | 3 years |
| Key rotation records | MEM-D | Permanent |

---

## Compliance Monitoring

### Continuous Controls
```promql
# GDPR: Data subject request SLA
rate(ucies_dsr_completed_total[24h]) / rate(ucies_dsr_received_total[24h]) > 0.95

# HIPAA: Access audit completeness
rate(ucies_access_audit_total{result="complete"}[1h]) == rate(ucies_access_events_total[1h])

# SOX: Immutable log integrity
ucies_audit_log_integrity_check == 1

# EU AI Act: High-risk system monitoring
ucies_high_risk_assessment_active == 1
```

### Compliance Dashboard
Grafana dashboard: `ucies-compliance` (see [Grafana Dashboards](../operations/observability.md#grafana-dashboards))

---

## Non-Compliance Handling

### Detection
- Automated via compliance monitoring alerts
- Internal audit findings
- External audit findings
- Incident response

### Response
1. **Immediate**: A5+ assesses constitutional impact
2. **Containment**: Constitutional halt if critical (LAW-030)
3. **Remediation**: Time-bound plan (LAW-034), max 30 days
4. **Verification**: Independent review (A4+)
5. **Reporting**: Regulatory notification per requirements

### Escalation
| Severity | Escalation | Timeline |
|----------|------------|----------|
| Critical | A7 Constitutional Authority | Immediate |
| High | A6 Governance Board | 24 hours |
| Medium | A5 Constitutional Officer | 72 hours |
| Low | A4 Lead Reviewer | 14 days |

---

## Documentation Requirements

### Maintained Artifacts
- [ ] Data Processing Register (GDPR Art. 30)
- [ ] DPIA Records
- [ ] Risk Assessment Reports
- [ ] Conformity Assessment Records
- [ ] Audit Logs
- [ ] Training Records
- [ ] Incident Register
- [ ] Key Management Records
- [ ] Retention/Disposition Logs
- [ ] Constitutional Decision Log

### Review Cycle
| Document | Review Frequency | Owner |
|----------|-----------------|-------|
| Data Processing Register | Quarterly | A5 |
| DPIA | Annual or on change | A5 |
| Risk Assessment | Quarterly | A4 |
| Conformity Evidence | Per release | A5 |
| Policies | Annual | A6 |