# Export Control Classification: UCIES Ω∞

**Version**: 1.0  
**Classification**: Confidential — Legal/Compliance  
**Owner**: Legal Team  
**Status**: Analysis Complete — Filing Strategy Defined  
**Last Assessment**: 2026-12-08  

---

## Executive Summary

UCIES Ω∞ is a **constitutional governance framework for intelligence systems** implemented as open-source software (AGPL-3.0) with commercial licensing. This assessment determines export control classification under US EAR (Export Administration Regulations) and ITAR (International Traffic in Arms Regulations).

**Primary Classification**: **EAR99** (No License Required for most destinations)
**Secondary Concern**: **5D002** / **5E002** if cryptographic functionality exceeds mass-market thresholds

---

## Product Description

### What UCIES Ω∞ Is

- **Governance Framework**: Computational implementation of 36 constitutional laws for AI/ML systems
- **Assessment Engine**: 16-gate CACA (Constitutional Assessment & Compliance Assessment) pipeline
- **Memory Architecture**: 7-class isolated SQLite stores with cryptographic integrity
- **Interfaces**: CLI, Python SDK, REST API (FastAPI)
- **Deployment**: Kubernetes manifests, Docker containers
- **Cryptography**: Ed25519 signatures (COSE_Sign1), AES-256 encryption, TLS 1.3

### What UCIES Ω∞ Is NOT

- ❌ Encryption software as primary function
- ❌ Military/defense-specific software
- ❌ Surveillance or intelligence gathering tool
- ❌ Weapons design or simulation software
- ❌ Nuclear, chemical, biological weapons related
- ❌ Missile technology related

---

## EAR Classification Analysis

### Step 1: Determine if Subject to EAR

**Yes** — UCIES is "technology" and "software" under EAR §734.3 (publicly available exception analyzed below).

### Step 2: Check CCL (Commerce Control List)

#### Category 5 Part 2: Information Security

| ECCN | Description | Applicability to UCIES |
|------|-------------|------------------------|
| **5A002** | Systems/equipment/integrated circuits for info sec | **No** — UCIES is software, not hardware |
| **5D002** | Software for info sec (5A002/5B002/5D002) | **Potentially** — Contains crypto |
| **5E002** | Technology for info sec (5A002/5B002/5D002) | **Potentially** — Source code includes crypto |

### Step 3: Analyze 5D002 / 5E002 Triggers

**5D002 Criteria** (Software "specially designed" for info sec):
- [ ] Uses cryptographic activation? **No** — Crypto is standard library calls
- [ ] Implements cryptographic algorithms? **Yes** — Ed25519, AES-256, TLS
- [ ] "Specially designed" for military/intelligence? **No** — General-purpose governance

**Mass Market Exception** (EAR §740.17(b)(1)):
> Software is "mass market" if:
> 1. Generally available to public by sale from stock
> 2. Designed for user installation without support
> 3. No user modification of crypto functionality
> 4. Crypto not user-accessible via API for custom use

**UCIES Assessment**:
| Criterion | UCIES Status | Meets Exception? |
|-----------|--------------|------------------|
| Generally available | ✅ AGPL on GitHub | Yes |
| User installation | ✅ Docker/K8s, pip install | Yes |
| No crypto modification | ✅ Crypto in libraries | Yes |
| Crypto not user-accessible | ⚠️ **Edge case** — Evidence signing API exposes Ed25519 | **Needs analysis** |

### Step 4: Cryptographic Interface Analysis

**Exposed Crypto Functions**:
1. `ucies evidence sign` — COSE_Sign1/Ed25519 signing of evidence packages
2. `ucies evidence verify` — Signature verification
3. REST API: `POST /api/v1/evidence/{id}/sign` — Programmatic signing

**Assessment**: These are **governance functions**, not general-purpose crypto APIs. The signing is:
- Bound to constitutional evidence packages
- Not usable for arbitrary data encryption/signing
- Part of audit trail/compliance workflow

**Conclusion**: Likely qualifies for **5D002.c.1** (mass market) exception, but **formal classification request (CCATS) recommended** for certainty.

### Step 5: Publicly Available Exception (EAR §734.3(b)(3))

**AGPL-3.0 Source Code** on public GitHub:
- Source code = "technology" under EAR
- Publicly available = **Not subject to EAR** (for the source code itself)
- **Exception**: Does not apply to "encryption source code" under 5D002/5E002 unless mass market

**Binary Distribution** (Docker images, PyPI packages):
- Subject to EAR
- Must qualify for mass market or NLR (No License Required)

---

## Final EAR Classification

| Distribution Form | Classification | License Required |
|-------------------|----------------|------------------|
| **Source Code (GitHub)** | **Publicly Available / EAR99** | **NLR** (most countries) |
| **Docker Images (GHCR)** | **5D002.c.1 (Mass Market)** | **NLR** (most countries) |
| **PyPI Package** | **5D002.c.1 (Mass Market)** | **NLR** (most countries) |
| **Commercial Binaries** | **5D002.c.1 (Mass Market)** | **NLR** (most countries) |
| **Documentation/Specs** | **EAR99** | **NLR** |

**Recommended ECCN**: **5D002.c.1** (Mass Market Encryption Software) with **NLR** license exception for all destinations except embargoed countries.

---

## Embargoed/Restricted Destinations

| Country | EAR Status | UCIES Availability |
|---------|------------|-------------------|
| **Cuba** | Comprehensive embargo | ❌ Block |
| **Iran** | Comprehensive embargo | ❌ Block |
| **North Korea** | Comprehensive embargo | ❌ Block |
| **Syria** | Comprehensive embargo | ❌ Block |
| **Russia/Belarus** | Extensive restrictions | ❌ Block (policy) |
| **Crimea/Donetsk/Luhansk** | Region-based embargo | ❌ Block |
| **Other** | General NLR | ✅ Available |

**Implementation**: Geo-IP blocking at GHCR, PyPI, and commercial distribution endpoints.

---

## ITAR Analysis

### USML Categories Reviewed

| Category | Description | UCIES Relevance |
|----------|-------------|-----------------|
| **Cat XI** | Military electronics | None |
| **Cat XII** | Fire control, laser, guidance | None |
| **Cat XIII** | Auxiliary military equipment | None |
| **Cat XIV** | Toxicological agents | None |
| **Cat XV** | Spacecraft systems | None |
| **Cat XXI** | Defense articles (misc) | None |

**Conclusion**: **Not subject to ITAR**. No military/defense application, no munitions list criteria met.

---

## Sanctions Compliance

### OFAC Sanctions Programs

| Program | Applicability | Action |
|---------|---------------|--------|
| **SDN List** | Block SDN entities | Screen all commercial customers |
| **Sectoral Sanctions (Russia)** | Block certain sectors | Screen Russian entities |
| **Iran/Syria/NK/Cuba** | Comprehensive | Block at distribution layer |

### Screening Process

```python
# Automated screening for commercial licenses
def screen_customer(customer_data):
    # 1. Check SDN list (OFAC)
    if ofac.is_sdn(customer_data.name, customer_data.address):
        return REJECT, "OFAC SDN match"
    
    # 2. Check consolidated screening list
    if csl.search(customer_data):
        return REJECT, "Consolidated screening list match"
    
    # 3. Country embargo check
    if customer_data.country in EMBARGOED_COUNTRIES:
        return REJECT, f"Embargoed country: {customer_data.country}"
    
    # 4. End-use/end-user verification (for high-value)
    if customer_data.tier in ["OEM", "Government"]:
        if not verify_end_use(customer_data):
            return MANUAL_REVIEW, "End-use verification required"
    
    return APPROVE, "Clear"
```

---

## CCATS (Commodity Classification Automated Tracking System)

### Recommendation: **File CCATS Request**

**Rationale**: 
- Edge case on mass market exception (evidence signing API)
- Provides official classification for customers
- Valid for 5 years
- Cost: ~$2K, Timeline: 30-60 days

### CCATS Application Data

| Field | Value |
|-------|-------|
| **Product Name** | UCIES Ω∞ Constitutional Governance Framework |
| **Manufacturer** | EchelonX Ventures |
| **ECCN Claimed** | 5D002.c.1 (Mass Market) |
| **Encryption Algorithms** | Ed25519 (signing), AES-256 (storage), TLS 1.3 (transport) |
| **Key Lengths** | 256-bit (Ed25519), 256-bit (AES) |
| **Crypto Functions** | Digital signature, symmetric encryption, key agreement |
| **Mass Market Qualifiers** | Public GitHub, Docker/PyPI distribution, no user crypto modification |
| **Primary Function** | AI governance, compliance assessment, audit trail |
| **Not Designed For** | General-purpose encryption, military, intelligence |

---

## De Minimis Rules (Re-export)

### For Non-US Partners/Distributors

| Non-US Content | US-Origin Content | License Required |
|----------------|-------------------|------------------|
| >75% | <25% | Generally NLR (de minimis) |
| >50% | 25-50% | Case by case |
| <50% | >50% | US license applies |

**UCIES Composition**:
- US-origin: ~100% (developed in US)
- Non-US partners adding value: Track % for re-export compliance

---

## Record Keeping Requirements

### EAR §762 Records (Maintain 5 Years)

| Record Type | Retention | Storage |
|-------------|-----------|---------|
| CCATS classification | 5 years post-expiry | Legal drive |
| Customer screening results | 5 years | CRM + Legal |
| Distribution logs (binary) | 5 years | S3 + Legal |
| End-use certificates | 5 years | Legal drive |
| Encryption registration (if needed) | 5 years | Legal drive |

### Encryption Registration (EAR §742.15)

**Required if**: Not mass market, or > mass market thresholds
**UCIES Status**: **Mass market exception applies** — No registration required
**Backup**: File annual self-classification report (optional but recommended)

---

## Compliance Program

### Organizational

| Role | Responsibility |
|------|----------------|
| **Export Compliance Officer (ECO)** | Legal Counsel — overall program |
| **Technical Classification Lead** | CTO/Architecture — product classification |
| **Screening Officer** | Sales/Partnerships — customer screening |
| **Record Keeper** | Legal Operations — documentation |

### Training

| Audience | Frequency | Content |
|----------|-----------|---------|
| All Engineering | Annual | EAR basics, crypto controls, no new crypto without review |
| Sales/Partnerships | Quarterly | Screening, embargoes, red flags |
| Leadership | Annual | Program overview, risk, budget |

### Audits

| Audit | Frequency | Scope |
|-------|-----------|-------|
| **Internal Self-Assessment** | Annual | Classification, screening, records |
| **External Counsel Review** | Biennial | Full program, CCATS renewal |
| **Distribution Channel Audit** | Annual | GHCR, PyPI, commercial geo-blocks |

---

## Action Items

- [ ] **Week 1**: Engage export control counsel (recommend: Baker McKenzie, Akin Gump)
- [ ] **Week 2**: Prepare CCATS application package
- [ ] **Week 3**: Submit CCATS (SNAP-R)
- [ ] **Week 4**: Implement geo-blocking at GHCR/PyPI
- [ ] **Month 2**: Customer screening integration (CRM)
- [ ] **Month 3**: CCATS received → update documentation
- [ ] **Quarterly**: Screening list updates, audit
- [ ] **Annual**: CCATS renewal (5-year cycle)

---

## References

- [EAR §734](https://www.bis.doc.gov/index.php/regulations/export-administration-regulations-ear) — Scope
- [EAR §740.17](https://www.bis.doc.gov/index.php/regulations/export-administration-regulations-ear) — License Exceptions (ENC)
- [EAR §742.15](https://www.bis.doc.gov/index.php/regulations/export-administration-regulations-ear) — Encryption Registration
- [EAR §762](https://www.bis.doc.gov/index.php/regulations/export-administration-regulations-ear) — Recordkeeping
- [OFAC Sanctions](https://ofac.treasury.gov/)
- [CCATS/SNAP-R](https://www.bis.doc.gov/index.php/licensing/snap-r)
- [Wassenaar Arrangement](https://www.wassenaar.org/) — Multilateral export controls

---

**Document Owner**: Legal Team  
**Classification**: Confidential — Attorney-Client Privileged  
**Review Cadence**: Annual or upon regulatory change  
**Last Updated**: 2026-12-08