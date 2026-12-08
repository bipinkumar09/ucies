# Data Processing Addendum (DPA)

**Version**: 1.0  
**Effective Date**: Upon Execution  
**Parties**: EchelonX Ventures ("Processor") and Customer ("Controller")  
**Incorporates**: Standard Contractual Clauses (SCC) 2021/914  

---

## 1. Parties and Scope

### 1.1 Parties

| Role | Entity | Contact |
|------|--------|---------|
| **Controller** | [Customer Legal Entity] | [DPO Email] |
| **Processor** | EchelonX Ventures, Inc. | dpo@echelonx-ventures.com |

### 1.2 Scope of Processing

This Addendum applies to Personal Data processed by Processor on behalf of Controller in connection with:

- **Service**: UCIES Ω∞ Constitutional Governance Framework (SaaS or Self-Hosted with Telemetry)
- **Processing Activities**: Evidence ingestion, knowledge management, assessment execution, audit logging, reporting
- **Data Subjects**: Controller's employees, contractors, customers, and any individuals whose data is processed through UCIES
- **Duration**: Term of Master Services Agreement (MSA) + 30 days post-termination

---

## 2. Definitions

| Term | Definition |
|------|------------|
| **Personal Data** | Any information relating to an identified or identifiable natural person (GDPR Art. 4(1)) |
| **Special Category Data** | Data revealing racial/ethnic origin, political opinions, religious beliefs, trade union membership, genetic/biometric data, health data, sexual orientation (GDPR Art. 9) |
| **Processing** | Any operation on Personal Data (collection, storage, use, disclosure, deletion) |
| **Sub-processor** | Third party engaged by Processor to process Personal Data |
| **SCC** | Standard Contractual Clauses (EU Commission Decision 2021/914) |
| **UK Addendum** | UK International Data Transfer Addendum to SCC |
| **Security Incident** | Breach of security leading to accidental/unlawful destruction, loss, alteration, unauthorized disclosure/access |

---

## 3. Processor Obligations

### 3.1 Processing Instructions

Processor shall:
- Process Personal Data only on documented instructions from Controller (including this DPA and MSA)
- Inform Controller if any instruction violates GDPR/UK GDPR/CCPA
- Not use Personal Data for any purpose beyond providing the Service

### 3.2 Confidentiality

Processor ensures all personnel authorized to process Personal Data:
- Are subject to written confidentiality obligations
- Receive annual privacy/security training
- Access only on need-to-know basis

### 3.3 Security Measures (GDPR Art. 32)

Processor implements and maintains:

| Measure | Implementation |
|---------|----------------|
| **Encryption at Rest** | AES-256 for all databases (MEM-E, MEM-K, MEM-D, MEM-M, MEM-P, MEM-U) |
| **Encryption in Transit** | TLS 1.3 for all API, database, inter-service communication |
| **Pseudonymization** | Identity hashing in audit logs; domain isolation |
| **Access Control** | Authority-based (A0-A7), MFA required for A3+, least privilege |
| **Availability** | Multi-AZ Kubernetes, automated backups, RTO <4hr, RPO <1hr |
| **Resilience** | Chaos engineering, DR testing quarterly |
| **Testing** | Annual penetration test, quarterly vulnerability scans, CodeQL SAST |
| **Incident Response** | 24/7 SOC, <1hr detection, <4hr notification to Controller |

### 3.4 Sub-processors

**Authorized Sub-processors**:

| Sub-processor | Purpose | Location | Safeguards |
|---------------|---------|----------|------------|
| **AWS/GCP/Azure** | Cloud infrastructure | Per region selection | DPA + SCC |
| **GitHub** | Source code, CI/CD | US | DPA + SCC |
| **PagerDuty** | Incident alerting | US/EU | DPA + SCC |
| **Datadog/Grafana Cloud** | Observability | US/EU | DPA + SCC |
| **Stripe** | Billing | US/EU | DPA + SCC |

**Sub-processor Changes**:
- Processor provides 30 days written notice of new sub-processors
- Controller may object within 15 days (material change)
- If objection not resolved, Controller may terminate (no penalty)

---

## 4. Data Subject Rights

Processor shall assist Controller in fulfilling data subject requests:

| Right | Processor Assistance | Timeline |
|-------|---------------------|----------|
| **Access (Art. 15)** | Export all Personal Data via API/CLI | 10 business days |
| **Rectification (Art. 16)** | Update/correct via evidence/knowledge APIs | 10 business days |
| **Erasure (Art. 17)** | Delete via retention API (subject to legal hold) | 10 business days |
| **Restriction (Art. 18)** | Quarantine knowledge (MEM-U) | 5 business days |
| **Portability (Art. 20)** | Export in JSON/CSV/COSE format | 10 business days |
| **Objection (Art. 21)** | Cease processing for specified purposes | 5 business days |

**Automated Tools**:
```bash
# Data subject access request
ucies dpa export --subject-id "user@company.com" --format json

# Rectification
ucies dpa rectify --subject-id "user@company.com" --field "email" --value "new@company.com"

# Erasure (respects legal holds)
ucies dpa erase --subject-id "user@company.com" --verify-legal-holds

# Portability
ucies dpa export --subject-id "user@company.com" --format cose
```

---

## 5. Security Incident Notification

### 5.1 Notification Timeline

| Event | Timeline | Details |
|-------|----------|---------|
| **Detection** | T+0 | Automated alerting |
| **Confirmation** | T+1 hour | SOC validation |
| **Controller Notification** | **T+4 hours** (GDPR Art. 33) | Secure channel |
| **Full Report** | T+24 hours | Root cause, impact, remediation |
| **Regulatory Notification** | T+72 hours (if required) | Processor assists Controller |

### 5.2 Notification Content

- Nature of incident (categories of data, approximate numbers)
- Likely consequences
- Measures taken/proposed
- Contact details of DPO

### 5.3 Incident Response Playbook

```markdown
## UCIES Security Incident Response (DPA)

### Phase 1: Containment (0-4 hours)
1. Isolate affected namespace/pods
2. Preserve forensic evidence (MEM-P audit logs)
3. Activate war room: #ucies-security-incident

### Phase 2: Assessment (4-24 hours)
1. Determine Personal Data impact
2. Identify affected data subjects
3. Assess legal hold implications
4. Engage legal counsel

### Phase 3: Notification (4-72 hours)
1. Notify Controller (secure channel)
2. Provide incident report template
3. Coordinate regulatory notification

### Phase 4: Remediation (24 hours - 30 days)
1. Patch vulnerability
2. Rotate compromised credentials/keys
3. Re-verify data integrity (MEM-E hashes)
4. Update runbooks
```

---

## 6. International Data Transfers

### 6.1 Transfer Mechanism

| Transfer | Mechanism | Reference |
|----------|-----------|-----------|
| **EU/EEA → US** | SCC 2021/914 + Supplementary Measures | Module 2 (Controller→Processor) |
| **UK → US/Third Country** | UK Addendum + SCC | UK GDPR Art. 46 |
| **Switzerland → US** | Swiss SCC + Supplementary Measures | FADP Art. 16 |

### 6.2 Supplementary Measures (Schrems II Compliance)

**Technical Measures**:
- End-to-end encryption (customer-controlled keys)
- Pseudonymization at ingestion
- No Processor access to unencrypted Personal Data
- Regional data residency (EU data stays in EU regions)

**Organizational Measures**:
- US surveillance law assessment (FISA 702, EO 12333)
- Transparency reports (annual)
- Challenging government access requests
- Data minimization by design

**Contractual Measures**:
- SCC Module 2 + Processor commitments
- No backdoor access clauses
- Indemnification for unlawful access

### 6.3 Data Residency Options

| Region | Controller Selection | Processor Commitment |
|--------|---------------------|---------------------|
| **EU West** (Frankfurt/Paris) | Default for EU Controllers | Data never leaves EU |
| **US East** (Virginia) | Default for US Controllers | SCC + Supplementary Measures |
| **APAC** (Singapore/Tokyo) | Optional | Local compliance review |
| **Custom** | Enterprise tier | Dedicated infrastructure |

---

## 7. Retention and Deletion

### 7.1 Retention Schedule (Per Memory Class)

| Memory Class | Personal Data Types | Retention | Legal Basis |
|--------------|-------------------|-----------|-------------|
| **MEM-E (Evidence)** | Model inputs, evaluation data, user interactions | 7 years | Legitimate interest (audit) |
| **MEM-K (Knowledge)** | Derived insights, user identifiers | 10 years | Legitimate interest (governance) |
| **MEM-D (Decisions)** | Review decisions, authority records | **Permanent** | Legal obligation (LAW-035) |
| **MEM-M (Models)** | Model artifacts, training metadata | 5 years | Legitimate interest |
| **MEM-P (Processes)** | Audit logs, assessment execution | 3 years | Legal obligation |
| **MEM-U (Domain)** | Domain-specific user data | 1 year | Contract performance |
| **MEM-W (Working)** | Session data, temporary computations | Session only | Contract performance |

### 7.2 Deletion Process

1. **Controller Request**: Via DPA API or written notice
2. **Legal Hold Check**: Automated verification (MEM-D)
3. **Execution**: Cryptographic erasure + verification
4. **Confirmation**: Deletion certificate with timestamp
5. **Backup Purge**: Within 30 days (backup rotation)

### 7.3 Post-Termination

- **30 days**: Controller exports data via `ucies dpa export --all`
- **60 days**: Processor initiates secure deletion
- **90 days**: All backups purged
- **Certificate**: Deletion confirmation provided

---

## 8. Audit Rights

### 8.1 Controller Audit

- **Frequency**: Annual (or upon reasonable suspicion)
- **Scope**: Security measures, sub-processors, data flows, incident logs
- **Notice**: 30 days written notice
- **Format**: On-site or remote (Processor facilitates)
- **Cost**: Controller bears cost unless material non-compliance found

### 8.2 Processor Certifications

| Certification | Status | Scope |
|---------------|--------|-------|
| **SOC 2 Type II** | ✅ Annual | Security, Availability, Confidentiality |
| **ISO 27001** | ✅ Certified | ISMS |
| **ISO 27701** | 🟡 In Progress | PIMS (target Q2 2027) |
| **HIPAA BAA** | ✅ Available | PHI processing |

### 8.3 Audit Artifacts Provided

- SOC 2 Report (under NDA)
- Penetration Test Summary
- Vulnerability Scan Reports
- Sub-processor DPA Inventory
- Incident Log (redacted)
- Data Flow Diagram

---

## 9. Liability and Indemnification

### 9.1 Processor Liability

- **GDPR Art. 82**: Processor liable for damage caused by processing infringing GDPR
- **Cap**: 12 months' fees (per MSA) for direct damages
- **Exclusions**: Indirect, consequential, punitive damages

### 9.2 Indemnification

**Processor indemnifies Controller for**:
- Third-party claims arising from Processor's breach of DPA
- Regulatory fines due to Processor's non-compliance (where legally permitted)
- Security incidents caused by Processor's negligence

**Controller indemnifies Processor for**:
- Third-party claims arising from Controller's instructions
- Controller's failure to obtain lawful basis
- Data subject claims unrelated to Processor's breach

---

## 10. Term and Termination

### 10.1 Term

This DPA remains in effect for the duration of the MSA.

### 10.2 Termination

Either party may terminate:
- **For Cause**: Material breach uncured after 30 days notice
- **Regulatory Change**: If transfer mechanism invalidated
- **Insolvency**: Upon insolvency proceedings

### 10.3 Effect of Termination

- Processor ceases processing (except for legal hold)
- Return/delete Personal Data per Section 7.3
- Processor certifies deletion in writing
- Survival: Sections 4, 5, 7, 8, 9, 10, 11, 12

---

## 11. General Provisions

### 11.1 Governing Law

- **EU Controllers**: Laws of Ireland (GDPR lead supervisory authority)
- **UK Controllers**: Laws of England and Wales
- **US Controllers**: Laws of Delaware
- **Other**: As specified in MSA

### 11.2 Dispute Resolution

1. Good faith negotiation (30 days)
2. Mediation (ICC Mediation Rules)
3. Binding arbitration (ICC Arbitration Rules)
4. Seat: Dublin (EU), London (UK), San Francisco (US)

### 11.3 Notices

All notices in writing via:
- Email to DPO addresses above
- Certified mail to legal addresses in MSA
- Effective upon receipt

### 11.4 Entire Agreement

This DPA, together with the MSA and SCC, constitutes the entire agreement on data processing.

---

## Annex A: Technical and Organizational Measures (TOMs)

### A.1 Organizational Measures

| Measure | Description | Evidence |
|---------|-------------|----------|
| **Data Protection Policy** | Documented, reviewed annually | Policy v2.1 (2026) |
| **DPO Appointed** | External DPO, contact published | dpo@echelonx-ventures.com |
| **Training Program** | Annual for all staff, specialized for engineers | LMS records |
| **Incident Response Plan** | Tested quarterly, updated post-incident | Runbook RB-SEC-001 |
| **Vendor Management** | Annual sub-processor review | Vendor register |
| **Privacy by Design** | DPIA for new features, architecture review | DPIA register |
| **Records of Processing (ROPA)** | Maintained per Art. 30 | ROPA v3.0 |

### A.2 Technical Measures

| Measure | Implementation | Verification |
|---------|----------------|--------------|
| **Access Control** | RBAC (A0-A7), MFA, just-in-time access | Quarterly access review |
| **Encryption** | AES-256 (rest), TLS 1.3 (transit), Ed25519 (signing) | Annual crypto review |
| **Network Security** | K8s NetworkPolicies, zero-trust, WAF | Monthly scan |
| **Logging/Monitoring** | Structured JSON logs, 3-yr retention, SIEM | Daily review |
| **Backup/Recovery** | Daily encrypted backups, quarterly restore test | DR report |
| **Vulnerability Management** | SAST/DAST/SCA in CI, 24hr critical patch | Monthly report |
| **Data Minimization** | Schema validation, field-level encryption | DPIA per feature |
| **Pseudonymization** | Identity hashing, domain isolation | Architecture review |

---

## Annex B: Data Flow Description

```
┌─────────────┐     ┌──────────────┐     ┌─────────────────┐
│  Controller │────▶│  UCIES API   │────▶│  Memory Stores  │
│  (Client)   │     │  (TLS 1.3)   │     │  (Encrypted)    │
└─────────────┘     └──────────────┘     └────────┬────────┘
                                                  │
                    ┌─────────────────────────────┼─────────────────────────────┐
                    ▼                             ▼                             ▼
            ┌───────────────┐             ┌───────────────┐             ┌───────────────┐
            │  MEM-E        │             │  MEM-K        │             │  MEM-D        │
            │  (Evidence)   │             │  (Knowledge)  │             │  (Decisions)  │
            │  7 years      │             │  10 years     │             │  Permanent    │
            └───────────────┘             └───────────────┘             └───────────────┘
                    │                             │                             │
                    ▼                             ▼                             ▼
            ┌───────────────┐             ┌───────────────┐             ┌───────────────┐
            │  MEM-M        │             │  MEM-P        │             │  MEM-U        │
            │  (Models)     │             │  (Processes)  │             │  (Domain)     │
            │  5 years      │             │  3 years      │             │  1 year       │
            └───────────────┘             └───────────────┘             └───────────────┘
```

---

## Annex C: Sub-processor Details

| Sub-processor | Service | Data Categories | Location | DPA Status |
|---------------|---------|-----------------|----------|------------|
| Amazon Web Services | Compute, Storage, KMS | All (encrypted) | Per region | ✅ Executed |
| GitHub | Source, CI/CD | None (code only) | US | ✅ Executed |
| PagerDuty | Alerting | Incident metadata (no PII) | US/EU | ✅ Executed |
| Grafana Cloud | Metrics, Logs | Pseudonymized metrics | US/EU | ✅ Executed |
| Stripe | Billing | Payment data only | US/EU | ✅ Executed |

---

## Signature

**Controller**: _________________________________ **Date**: _______________  
Name: _________________________________ Title: _________________________________  

**Processor (EchelonX Ventures)**: _________________________________ **Date**: _______________  
Name: _________________________________ Title: _________________________________  

---

## Execution Instructions

1. **Review**: Controller legal/privacy team reviews DPA
2. **Negotiate**: Redline if needed (Processor standard terms preferred)
3. **Execute**: Dual signature via DocuSign
4. **Record**: Executed copy stored in both parties' contract systems
5. **Operationalize**: DPA terms reflected in UCIES configuration (region, retention, sub-processors)

**Document Version**: 1.0  
**Last Updated**: 2026-12-08  
**Next Review**: 2027-06-08 (or upon regulatory change)