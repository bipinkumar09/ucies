# Production Architecture: UCIES Platform and Jyotish Product

**Status:** Proposed production target. The owner approved two separate products and requested scalable, extensible, configurable defaults. This is not an authorization to claim external assurance, legal compliance, or live deployment.

## 1. Product boundary

The repository will evolve as a monorepo for independently deployable products with a versioned shared platform contract:

1. **UCIES Platform** is a domain-independent governance and evidence platform for organizations, operators, and developers. It owns governed identity/authority interfaces, policy and schema registries, evidence/knowledge lifecycle APIs, audit, tenancy boundaries, and deployment adapters.
2. **Jyotish Product** is a separate user-facing astrology product for personal users, learners, practitioners, and organizations. It owns Jyotish-specific chart inputs, calculation conventions, interpretations, user journeys, and domain data. It consumes only versioned UCIES contracts; it does not add astrology rules to the UCIES core.

Both products can be deployed and versioned independently. Shared contracts are backward-compatible and have explicit deprecation windows. The Jyotish product can operate only against documented UCIES APIs or a local adapter implementing the same contract. The unresolved UCOS/UJIS repositories are not treated as this product's source or authority.

## 2. Logical architecture

```mermaid
flowchart LR
  subgraph Users[User experiences]
    P[Platform console, CLI and SDK]
    J[Jyotish web and mobile experience]
  end
  subgraph ProductAPIs[Product APIs]
    PA[UCIES platform API]
    JA[Jyotish product API]
  end
  subgraph UCIES[UCIES platform boundary]
    IAM[Identity and authority adapter]
    POL[Policy and configuration registry]
    DOM[Evidence and knowledge domain modules]
    AUD[Append-only audit interface]
    ADP[Storage, identity, queue and telemetry ports]
  end
  subgraph Jyotish[Jyotish product boundary]
    CAL[Versioned calculation provider interface]
    CONV[Visible calculation conventions]
    EXP[Interpretation and learning modules]
    DATA[User-controlled profile and chart data]
  end
  P --> PA
  J --> JA
  JA -->|versioned contract| PA
  JA --> CAL
  CAL --> CONV
  CAL --> EXP
  JA --> DATA
  PA --> IAM
  PA --> POL
  PA --> DOM
  PA --> AUD
  DOM --> ADP
  AUD --> ADP
```

### Component boundaries

- Start with a **modular monolith per product**, with strict package and API boundaries. Split independently scaling workers or services only when measured load, availability, data locality, or release cadence requires it.
- Keep web requests stateless. Long-running chart calculations, imports, exports, and policy assessments use bounded, retry-safe jobs with idempotency keys and explicit job states.
- Define storage, identity, clock, ID generation, queue, calculation engine, and telemetry behind ports. Keep provider-specific details in adapters and configuration, never in domain rules.
- Use OpenAPI contracts and generated/validated clients. Version contracts, validate compatibility in CI, and keep public and administrative surfaces separate.
- The platform API and Jyotish API have separate authorization scopes, data stores/schemas, release pipelines, and incident boundaries, even when operated in one deployment environment.

## 3. Reference technology baseline

Technology choices below are defaults to validate in a short compatibility and threat assessment before implementation:

| Concern | Default | Boundary / reason |
|---|---|---|
| Domain services | Python, supported range initially 3.12–3.14; promote the newest compatible patch after CI matrix verification | Existing governed core is Python; do not move core rules into a web framework |
| API | FastAPI with typed request/response schemas and generated OpenAPI | Thin transport layer around application services; no business rules in route handlers |
| User interfaces | TypeScript and React/Next.js for independent platform and Jyotish front ends | Responsive web first; retain the option of native clients through versioned APIs |
| Primary transactional store | PostgreSQL 18.x baseline, tenant identifier on every tenant-owned row, row-level security as defense in depth | Migrations versioned and reversible; application authorization remains mandatory |
| Object/evidence storage | Pluggable encrypted object store with content digest and provenance metadata | Keep large source documents outside hot transactional tables |
| Background work | Queue adapter with idempotent handlers, bounded retries, dead-letter review and cancellation | Provider-neutral interface; deployment assessment chooses an implementation |
| Observability | OpenTelemetry-compatible traces, metrics and structured logs | No birth data, secrets, or unnecessary personal data in telemetry |
| Packaging/deployment | OCI images and declarative configuration; environment-specific deployment profiles | Cloud, on-premises and edge placement remain subject to sovereignty and threat assessments |

The reference does not freeze cloud vendors, identity providers, queue services, or object storage. Version pins and dependency support must be reviewed at each release.

## 4. Scale and extension model

- **Horizontal scale:** stateless API replicas; bounded worker pools per workload class; connection pooling; backpressure; queue depth and latency limits; cache only non-sensitive, versioned derived results.
- **Data growth:** tenant-aware indexes, partitioning only after observed query/data thresholds, archival/export paths, and tested restore. Keep immutable evidence/audit separately addressable from mutable operational projections.
- **Reliability:** idempotency, explicit timeouts, retry budgets, circuit breakers for external providers, graceful degradation, readiness/liveness checks, and a tested recovery path.
- **Extensibility:** versioned plug-in contracts for identity, policy, storage, calculation providers, language packs, and domain adapters. Extensions declare capabilities, permissions, data classes, dependencies, versions, migrations, and supported runtime placements.
- **Configuration:** schema-validated, versioned tenant/product configuration; safe defaults; feature flags with owners, expiry, and audit; no arbitrary code evaluation or secrets in configuration files. Sensitive features default off until authorized.
- **Capacity:** no universal user or throughput number is claimed. Each launch profile records expected concurrent users, peak load, data growth, latency/error objectives, regional locality, cost envelope, and benchmark evidence.

## 5. Identity, tenancy, and data

- Keep human, organizational, service, and AI-agent principals distinct. Use short-lived credentials, least privilege, explicit delegation and revocation, and non-repudiable audit references.
- Resolve tenant and actor context from verified identity at the API boundary; never trust a caller-supplied tenant ID by itself. Enforce authorization in application services and the database. PostgreSQL row security is defense in depth and must be tested under the actual runtime database role.
- Separate platform administration from customer/tenant administration and practitioner access. Support scoped access grants, purpose limitation, step-up authentication for sensitive actions, and reviewable account recovery.
- Jyotish birth date, time, place, chart, and related profile data are treated as sensitive personal data by default. Minimize collection, encrypt in transit and at rest, separate identity data from chart/evidence data where practical, provide account export/deletion workflows, define retention per class, and exclude it from logs, traces, analytics, and model training unless there is explicit, valid authorization.
- External ephemeris, geocoding, identity, email, analytics, and AI providers require documented data-flow review and the applicable agreement before data is sent. No provider is selected or approved here.
- Make calculations reproducible: record engine/version, ephemeris dataset/version, time-zone database version, location source, coordinates, time precision, ayanamsa/zodiac/house-system choices, locale, and calculation timestamp. Display conventions and uncertainty to the user; never silently change them.
- A SHA-256 digest detects a changed payload only when compared with a trusted protected reference; it does not authenticate the source, author, or time. Production evidence requires authenticated provenance and protected/append-only storage or signed attestations.

## 6. User experience and inclusive access

The production web interfaces target WCAG 2.2 AA, with manual assistive-technology review as well as automated checks. The user journeys must support keyboard-only use, screen readers, zoom/reflow, reduced motion, adequate contrast, visible focus, text alternatives, plain-language explanations, and errors that identify recovery steps. Color is never the sole status indicator.

Support configurations for language/locale, time zone, calendar, number format, script direction, text size, reduced motion, simplified or expert presentation, and low-bandwidth use. Translation is content-reviewed by qualified humans; machine translation alone does not make a language supported. Do not claim universal accessibility; publish known limitations and a feedback path.

Product modes are configurable and do not create separate truth rules:

- **Personal user:** guided input, explanation of terms, privacy controls and transparent calculation settings.
- **Learner:** progressive detail, glossary, examples clearly separated from personal results.
- **Practitioner:** client workspace with explicit client consent, scoped sharing, export, and audit trail.
- **Organization administrator:** tenant configuration, user lifecycle, policy reporting, and access review without automatic access to private chart details.
- **Platform operator/developer:** API/SDK, sandbox, diagnostics, and operational controls separated from customer content.

No medical, legal, financial, or guaranteed-outcome advice is represented as professional advice or fact. Product-specific safety language and applicable jurisdictional constraints require qualified review before launch.

## 7. Security, privacy, and operations

- Threat model the web/mobile surfaces, APIs, tenant isolation, account recovery, calculation providers, supply chain, CI/CD, secrets, backups, and AI/content generation if introduced.
- Require secure session/cookie settings, CSRF protections where applicable, strict CORS, input validation, output encoding, abuse/rate limits, secret scanning, dependency/SBOM checks, signed release artifacts, and least-privilege deployment identities.
- Use encrypted backups with access separation and a demonstrated restore. Define incident response, breach triage, key rotation, vulnerability intake, support escalation, and rollback procedures before production.
- Establish SLOs, service dashboards, error budgets, alert routing, synthetic checks, and privacy-safe audit/telemetry retention. Do not report uptime, security, compliance, or disaster-recovery status without measured evidence.
- Conduct separate independent security, architecture, accessibility, and legal/privacy reviews. Findings have owners, severity, remediation, evidence, and disposition; no author may self-approve their own work.

## 8. Production gates

The initial machine-readable requirement baseline is `registry/requirements/product-requirements.json`; all entries remain `draft` and `not_run` until an authorized owner approves them and verification evidence is recorded.

Each product has a separately bounded launch profile. No product is declared live until it has:

1. Approved user/product requirements, supported locales, supported devices, data classes, jurisdiction(s), and declared exclusions.
2. Verified identity and authority assignments; completed source and provider agreements; data-flow map; privacy/retention and deletion review.
3. Versioned API and data contracts; authentication, tenant-isolation, authorization, accessibility, security, and failure-mode tests.
4. Load/capacity results against an owner-approved launch envelope; performance and recovery evidence; rollback and restore exercise records.
5. Independent security/architecture/accessibility/legal dispositions, remediated critical/high findings, and a signed release/change record by the authorized release owner.
6. Support, incident response, user feedback, content correction, account deletion/export, and vulnerability reporting paths that are staffed and exercised.

The production gate is blocked while required approvals, provider agreements, reviewer reports, user research, or operational evidence are missing. A successful build or green CI does not satisfy this gate.

## 9. Open decisions that remain evidence-dependent

- Launch jurisdictions, operating organization, legal entity, data controller/processor roles, age policy, billing, and consumer terms.
- Supported launch languages, user research cohorts, professional/practitioner verification, and service/support hours.
- Identity provider, regional cloud/on-prem/edge topology, database/queue/object-storage services, and operational budget.
- Jyotish calculation provider and its license/data provenance; interpretation content sources and qualified reviewers.
- Source-of-truth and intended expansion of UJIS; this architecture does not resolve the existing conflict.
- Real owners, independent reviewers, signed agreements, CACA status, capacity objectives, and production release authorization.
