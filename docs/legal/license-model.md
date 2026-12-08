# License Model: UCIES Ω∞ Dual Licensing Strategy

**Version**: 1.0  
**Status**: Approved for Implementation  
**Owner**: Legal Team  
**Effective Date**: Upon v1.0 Release  

---

## Overview

UCIES Ω∞ adopts a **dual licensing model** to maximize adoption while enabling sustainable commercial development:

| License | Target Audience | Key Terms |
|---------|-----------------|-----------|
| **AGPL-3.0** | Open source community, researchers, non-commercial, self-hosted | Copyleft, source disclosure, patent grant |
| **Commercial License** | Enterprises, SaaS providers, embedded OEM, managed service | Permissive, no source disclosure, SLA, support, indemnification |

---

## AGPL-3.0 License (Community Edition)

### Scope
Applies to: Core UCIES framework, all P0-P9 implementations, CLI, Python SDK, REST API, Kubernetes manifests, documentation.

### Key Terms

| Term | Description |
|------|-------------|
| **Copyleft** | Modified versions must be distributed under AGPL-3.0 |
| **Network Use** | SaaS/network deployment triggers source disclosure (AGPL trigger) |
| **Patent Grant** | Contributors grant royalty-free patent license to users |
| **No Warranty** | Provided "as is" without warranty of any kind |
| **Attribution** | Must retain copyright, license, and change notices |

### What's Included (AGPL)

```
✅ Core constitutional engine (laws, gates, halt)
✅ 7 memory class stores (SQLite)
✅ CACA assessment pipeline (16 gates)
✅ CLI interface (full)
✅ Python SDK (full)
✅ REST API (full)
✅ Kubernetes deployment manifests
✅ Prometheus/Grafana observability
✅ All 7 operational runbooks
✅ Documentation site
✅ Test harness (T1-T10)
✅ Registry seeds (laws, gates, epistemic statuses, etc.)
```

### Obligations for Users

1. **Source Disclosure**: If you run UCIES as a network service (SaaS, API, embedded), you must offer source code to users
2. **License Preservation**: Cannot relicense AGPL components
3. **Modification Notice**: Modified files must carry prominent notices
4. **Patent Non-Assertion**: Cannot sue users for patent infringement on contributed code

### Exceptions (Not AGPL)

```
❌ Commercial extensions (see below)
❌ Managed service control plane
❌ Enterprise SSO/SAML/OIDC adapters
❌ Advanced analytics dashboards
❌ Compliance report templates (SOX, HIPAA, etc.)
❌ Premium support SLAs
❌ Dedicated infrastructure deployment automation
```

---

## Commercial License (Enterprise Edition)

### Target Customers

| Segment | Use Case | License Type |
|---------|----------|--------------|
| **AI/ML Platform Vendors** | Embed UCIES in platform | OEM/Redistribution |
| **Regulated Enterprises** | Self-hosted with support | Enterprise Subscription |
| **Managed Service Providers** | Offer UCIES-as-a-Service | MSP License |
| **Government/Defense** | Classified/air-gapped deployments | Government License |
| **System Integrators** | Build solutions on UCIES | SI Partner License |

### License Tiers

#### Tier 1: Enterprise Subscription
**Annual**: $50K–$200K (based on nodes/domains)
```
✅ AGPL core + commercial extensions
✅ Enterprise SSO (SAML/OIDC/LDAP)
✅ Advanced RBAC (custom authority levels)
✅ Compliance report generators (SOX, HIPAA, GDPR, EU AI Act)
✅ Priority support (4hr P1, 1hr P0)
✅ Security advisories (early access)
✅ Upgrade assistance
✅ 10 domains included, $5K/domain additional
```

#### Tier 2: OEM/Redistribution
**Annual**: $100K–$500K + revenue share
```
✅ All Enterprise features
✅ Right to embed in commercial product
✅ Right to redistribute to end customers
✅ White-label branding
✅ Custom gate/law extensions
✅ Joint go-to-market support
✅ Revenue share: 5% of UCIES-attributable revenue
```

#### Tier 3: Managed Service Provider
**Monthly**: $10K–$50K + per-tenant
```
✅ All Enterprise features
✅ Multi-tenant control plane
✅ Tenant isolation (dedicated databases)
✅ Automated provisioning API
✅ Usage metering/billing integration
✅ SLA: 99.9% uptime, <15s assessment p95
✅ Per-tenant pricing: $500/mo base + $50/domain
```

#### Tier 4: Government/Classified
**Custom**: Negotiated
```
✅ Air-gapped deployment support
✅ FIPS 140-2 validated crypto
✅ STIG-hardened containers
✅ Custom retention/classification
✅ On-premise support engineering
✅ Export control compliance
✅ Source code escrow
```

### Commercial Extensions (Proprietary)

| Extension | Description | License Tier |
|-----------|-------------|--------------|
| **ucies-enterprise-auth** | SAML/OIDC/LDAP, SCIM provisioning | Enterprise+ |
| **ucies-compliance-reports** | Regulatory report generators | Enterprise+ |
| **ucies-advanced-analytics** | ML-powered gate optimization, predictive halt | Enterprise+ |
| **ucies-multi-tenant** | Control plane for MSPs | MSP only |
| **ucies-gov-crypto** | FIPS/HSM integration | Government only |
| **ucies-airgap-tools** | Offline installation, air-gap sync | Government only |

---

## License Compliance

### AGPL Compliance Checklist (for Community Users)

- [ ] Source code offered to all network users
- [ ] License notices preserved in all files
- [ ] Modifications documented with dates/authors
- [ ] No proprietary code linked to AGPL core (use API boundary)
- [ ] Patent grant not violated
- [ ] Attribution in UI/about pages: "Powered by UCIES Ω∞ (AGPL-3.0)"

### Commercial License Compliance

- [ ] Valid subscription/agreement in place
- [ ] Node/domain count within licensed limits
- [ ] No redistribution beyond agreed scope
- [ ] Commercial extensions not shared externally
- [ ] Support contacts registered
- [ ] Annual true-up completed

### Audit Rights

Commercial licenses include audit rights:
- Annual self-certification
- On-site audit (with 30 days notice) for Enterprise/OEM
- Automated usage reporting for MSP tier

---

## Contributor License Agreement (CLA)

### Required for All Contributions

**Individual CLA**: Signed by individual contributors
**Corporate CLA**: Signed by employer for employee contributions

### Key Terms

| Term | Description |
|------|-------------|
| **Copyright Assignment** | Contributor assigns copyright to EchelonX Ventures |
| **Patent License** | Broad patent license to project and users |
| **Representation** | Contribution is original, no third-party IP conflicts |
| **Dual License Authorization** | Explicit permission to dual-license under AGPL + Commercial |

### CLA Flow

```bash
# 1. Contributor submits PR
# 2. CLA bot checks signature status
# 3. If unsigned → auto-comment with DocuSign link
# 4. Upon signature → PR checks pass
# 5. Merge after review
```

### CLA Document Location

- Individual: `docs/legal/cla-individual.md`
- Corporate: `docs/legal/cla-corporate.md`
- Signed CLAs stored in: `legal/cla-signed/` (private repo)

---

## Third-Party Dependencies License Compatibility

### AGPL-Compatible Dependencies (Allowed)

| Dependency | License | Use |
|------------|---------|-----|
| Python 3.11+ | PSF-2.0 | Runtime |
| FastAPI | MIT | REST API |
| Pydantic | MIT | Validation |
| SQLAlchemy | MIT | ORM |
| Click | BSD-3 | CLI |
| Prometheus Client | Apache-2.0 | Metrics |
| OpenTelemetry | Apache-2.0 | Tracing |
| PyYAML | MIT | Config |
| Cryptography | Apache-2.0/BSD | Crypto |

### Incompatible Licenses (Banned from Core)

| License | Reason | Alternative |
|---------|--------|-------------|
| GPL-2.0-only | No AGPL upgrade path | Find MIT/Apache alternative |
| LGPL-2.1-only | Linking restrictions | Static link exception needed |
| MPL-2.0 | File-level copyleft | Evaluate case-by-case |
| Proprietary | No source | Not in core |

### Commercial Extensions Dependency Policy

Commercial extensions may use any license compatible with commercial distribution (including proprietary), but must not create AGPL contamination of the core.

---

## License Enforcement

### Community Enforcement (AGPL)

- **Primary**: Community reporting, GitHub issues
- **Escalation**: Legal notice → DMCA → litigation (last resort)
- **Goal**: Compliance, not damages
- **Safe Harbor**: 30-day cure period for inadvertent violations

### Commercial Enforcement

- **Monitoring**: Automated license key validation, usage reporting
- **Audit**: Annual self-certification + random audits
- **Remediation**: 30-day cure, then termination + damages
- **Dispute Resolution**: Arbitration (ICC Rules, San Francisco venue)

---

## Versioning & Updates

| License | Version | Update Mechanism |
|---------|---------|------------------|
| AGPL | 3.0 (fixed) | Only via FSF new version |
| Commercial | Per agreement | Annual renewal, amendments by mutual consent |

### License Header (All Source Files)

```python
# UCIES Ω∞ Constitutional Governance Framework
# Copyright (c) 2026 EchelonX Ventures
#
# This file is part of UCIES Ω∞.
#
# UCIES Ω∞ is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# UCIES Ω∞ is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with UCIES Ω∞. If not, see <https://www.gnu.org/licenses/>.
#
# Commercial license available at: https://ucies.io/commercial-license
# Contact: licensing@echelonx-ventures.com
```

---

## FAQ

### Q: Can I use UCIES AGPL in my commercial SaaS product?
**A:** Yes, but you must offer source code to your users (AGPL network clause). Many companies use AGPL software commercially by providing source access.

### Q: What if I only use the REST API, not the library?
**A:** API usage over network = AGPL trigger. You must offer source. Use commercial license to avoid this.

### Q: Can I contribute my commercial extension back to AGPL?
**A:** Yes, with copyright assignment via CLA. It becomes part of AGPL core.

### Q: Does the patent grant cover my patents?
**A:** Only patents necessarily infringed by your contribution. Not your entire portfolio.

### Q: Can I fork UCIES AGPL and keep modifications private?
**A:** Only if you don't deploy as a network service. Internal use is permitted; SaaS deployment triggers source disclosure.

### Q: What happens if AGPL-3.0 is updated to AGPL-4.0?
**A:** "or any later version" clause applies. You can choose to upgrade or stay on 3.0.

---

## Resources

- [AGPL-3.0 Full Text](https://www.gnu.org/licenses/agpl-3.0.html)
- [Commercial License Agreement Template](commercial-license-template.md)
- [CLA Individual](cla-individual.md)
- [CLA Corporate](cla-corporate.md)
- [License Compliance Guide](compliance-guide.md)
- [Third-Party License Inventory](third-party-licenses.md)

---

**Document Owner**: Legal Team  
**Review Cadence**: Annual  
**Last Updated**: 2026-12-08