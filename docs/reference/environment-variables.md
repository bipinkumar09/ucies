# Environment Variables Reference

Complete list of all environment variables for UCIES Ω∞ Constitutional Governance Framework.

## Quick Reference Table

| Variable | Required | Default | Context |
|----------|----------|---------|---------|
| `UCIES_ENVIRONMENT` | No | `development` | All |
| `UCIES_LOG_LEVEL` | No | `INFO` | All |
| `UCIES_LOG_FORMAT` | No | `json` | All |
| `UCIES_DATA_DIR` | No | `/data` | All |
| `UCIES_METRICS_ENABLED` | No | `true` | All |
| `UCIES_CONSTITUTIONAL_HALT_ENABLED` | No | `true` | All |
| `UCIES_CACA_ASSESSMENT_ENABLED` | No | `true` | All |
| `UCIES_UJIS_STUB_ENABLED` | No | `true` | All |
| `UCIES_DATABASE_EVIDENCE_PATH` | No | `/data/evidence/evidence.db` | All |
| `UCIES_DATABASE_KNOWLEDGE_PATH` | No | `/data/knowledge/knowledge.db` | All |
| `UCIES_DATABASE_DECISIONS_PATH` | No | `/data/decisions/decisions.db` | All |
| `UCIES_DATABASE_MODELS_PATH` | No | `/data/models/models.db` | All |
| `UCIES_DATABASE_PROCESSES_PATH` | No | `/data/processes/processes.db` | All |
| `UCIES_DATABASE_DOMAIN_PATH` | No | `/data/domain/domain.db` | All |
| `UCIES_DATABASE_WORKING_PATH` | No | `/data/working/working.db` | All |
| `UCIES_DB_ENCRYPTION_KEY_EVIDENCE` | Prod | — | Production |
| `UCIES_DB_ENCRYPTION_KEY_KNOWLEDGE` | Prod | — | Production |
| `UCIES_DB_ENCRYPTION_KEY_DECISIONS` | Prod | — | Production |
| `UCIES_DB_ENCRYPTION_KEY_MODELS` | Prod | — | Production |
| `UCIES_DB_ENCRYPTION_KEY_PROCESSES` | Prod | — | Production |
| `UCIES_DB_ENCRYPTION_KEY_DOMAIN` | Prod | — | Production |
| `UCIES_DB_ENCRYPTION_KEY_WORKING` | Prod | — | Production |
| `UCIES_OTEL_EXPORTER_OTLP_ENDPOINT` | No | `http://otel-collector:4317` | All |
| `UCIES_OTEL_SERVICE_NAME` | No | `ucies-api` | All |
| `UCIES_OTEL_TRACES_SAMPLER` | No | `parentbased_traceidratio` | All |
| `UCIES_OTEL_TRACES_SAMPLER_ARG` | No | `0.1` | All |
| `UCIES_SIGNING_PRIVATE_KEY` | Prod | — | Production |
| `UCIES_SIGNING_PUBLIC_KEY` | Prod | — | Production |
| `UCIES_IDENTITY_ENCRYPTION_KEY` | Prod | — | Production |
| `UCIES_GATE_TIMEOUT_G1` through `G16` | No | `30` | All |
| `UCIES_DEFAULT_ASSESSMENT_TYPE` | No | `FULL` | All |
| `UCIES_RAPID_GATES` | No | `G1,G5,G6,G7,G11,G14,G15,G16` | All |
| `UCIES_MAX_CONCURRENT_ASSESSMENTS` | No | `10` | All |
| `UCIES_ASSESSMENT_TIMEOUT` | No | `300` | All |
| `UCIES_REVIEW_TIMEOUT_CONSTITUTIONAL` | No | `7200` | All |
| `UCIES_REVIEW_TIMEOUT_HIGH` | No | `86400` | All |
| `UCIES_REVIEW_TIMEOUT_STANDARD` | No | `259200` | All |
| `UCIES_MAX_CONCURRENT_REVIEWS` | No | `5` | All |
| `UCIES_REMEDIATION_OVERDUE_HOURS` | No | `24` | All |
| `UCIES_REMEDIATION_MAX_EXTENSION_DAYS` | No | `30` | All |
| `UCIES_REMEDIATION_APPROVAL_TIMEOUT` | No | `604800` | All |
| `UCIES_RETENTION_EVIDENCE_YEARS` | No | `7` | All |
| `UCIES_RETENTION_KNOWLEDGE_YEARS` | No | `10` | All |
| `UCIES_RETENTION_DECISIONS_PERMANENT` | No | `true` | All |
| `UCIES_RETENTION_MODELS_YEARS` | No | `5` | All |
| `UCIES_RETENTION_PROCESSES_YEARS` | No | `3` | All |
| `UCIES_RETENTION_DOMAIN_YEARS` | No | `1` | All |
| `UCIES_RETENTION_WORKING_SESSION` | No | `true` | All |
| `UCIES_CORS_ALLOWED_ORIGINS` | No | `*` | All |
| `UCIES_RATE_LIMIT_REQUESTS` | No | `100` | All |
| `UCIES_RATE_LIMIT_BURST` | No | `20` | All |

---

## Detailed Descriptions

### Core Settings

#### `UCIES_ENVIRONMENT`
- **Type**: string
- **Values**: `development`, `staging`, `production`
- **Default**: `development`
- **Description**: Sets the runtime environment. Affects log verbosity, default timeouts, and feature flags.

#### `UCIES_LOG_LEVEL`
- **Type**: string
- **Values**: `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`
- **Default**: `INFO`
- **Description**: Minimum log level to output.

#### `UCIES_LOG_FORMAT`
- **Type**: string
- **Values**: `json`, `text`
- **Default**: `json`
- **Description**: Log output format. JSON for production (structured logging), text for development.

#### `UCIES_DATA_DIR`
- **Type**: string
- **Default**: `/data`
- **Description**: Root directory for all SQLite database files. Each memory class gets a subdirectory.

#### `UCIES_METRICS_ENABLED`
- **Type**: boolean
- **Default**: `true`
- **Description**: Enable Prometheus metrics endpoint at `/metrics` on port 9090.

#### `UCIES_CONSTITUTIONAL_HALT_ENABLED`
- **Type**: boolean
- **Default**: `true`
- **Description**: Enable constitutional halt enforcement (LAW-030). When disabled, critical gate failures don't trigger global halt.

#### `UCIES_CACA_ASSESSMENT_ENABLED`
- **Type**: boolean
- **Default**: `true`
- **Description**: Enable the full CACA assessment pipeline with 16 gates.

#### `UCIES_UJIS_STUB_ENABLED`
- **Type**: boolean
- **Default**: `true`
- **Description**: Enable UJIS (Universal Jurisdictional Integration System) integration stub for cross-system governance.

---

### Database Paths

Each memory class has its own SQLite database file. Paths are relative to `UCIES_DATA_DIR` or absolute.

| Variable | Default Path | Memory Class |
|----------|--------------|--------------|
| `UCIES_DATABASE_EVIDENCE_PATH` | `/data/evidence/evidence.db` | MEM-E |
| `UCIES_DATABASE_KNOWLEDGE_PATH` | `/data/knowledge/knowledge.db` | MEM-K |
| `UCIES_DATABASE_DECISIONS_PATH` | `/data/decisions/decisions.db` | MEM-D |
| `UCIES_DATABASE_MODELS_PATH` | `/data/models/models.db` | MEM-M |
| `UCIES_DATABASE_PROCESSES_PATH` | `/data/processes/processes.db` | MEM-P |
| `UCIES_DATABASE_DOMAIN_PATH` | `/data/domain/domain.db` | MEM-U |
| `UCIES_DATABASE_WORKING_PATH` | `/data/working/working.db` | MEM-W |

---

### Database Encryption Keys

**Required in production.** Each memory class uses a separate 32-byte encryption key (base64 encoded).

```bash
# Generate key
openssl rand -base64 32
```

| Variable | Memory Class |
|----------|--------------|
| `UCIES_DB_ENCRYPTION_KEY_EVIDENCE` | MEM-E |
| `UCIES_DB_ENCRYPTION_KEY_KNOWLEDGE` | MEM-K |
| `UCIES_DB_ENCRYPTION_KEY_DECISIONS` | MEM-D |
| `UCIES_DB_ENCRYPTION_KEY_MODELS` | MEM-M |
| `UCIES_DB_ENCRYPTION_KEY_PROCESSES` | MEM-P |
| `UCIES_DB_ENCRYPTION_KEY_DOMAIN` | MEM-U |
| `UCIES_DB_ENCRYPTION_KEY_WORKING` | MEM-W |

---

### Observability (OpenTelemetry)

#### `UCIES_OTEL_EXPORTER_OTLP_ENDPOINT`
- **Type**: string
- **Default**: `http://otel-collector:4317`
- **Description**: OTLP gRPC endpoint for trace export.

#### `UCIES_OTEL_SERVICE_NAME`
- **Type**: string
- **Default**: `ucies-api`
- **Description**: Service name for distributed tracing.

#### `UCIES_OTEL_TRACES_SAMPLER`
- **Type**: string
- **Default**: `parentbased_traceidratio`
- **Values**: `always_on`, `always_off`, `traceidratio`, `parentbased_traceidratio`
- **Description**: Trace sampling strategy.

#### `UCIES_OTEL_TRACES_SAMPLER_ARG`
- **Type**: string
- **Default**: `0.1`
- **Description**: Sampling rate (0.0-1.0) for ratio-based samplers.

---

### API Signing Keys

**Required in production.** Ed25519 keys for signing evidence packages and verification.

```bash
# Generate keys
openssl genpkey -algorithm Ed25519 -out private_key.pem
openssl pkey -in private_key.pem -pubout -out public_key.pem
base64 -w 0 private_key.pem
base64 -w 0 public_key.pem
```

| Variable | Description |
|----------|-------------|
| `UCIES_SIGNING_PRIVATE_KEY` | Private key for signing (base64) |
| `UCIES_SIGNING_PUBLIC_KEY` | Public key for verification (base64) |

---

### Identity Registry Encryption

#### `UCIES_IDENTITY_ENCRYPTION_KEY`
- **Type**: string (base64, 32 bytes)
- **Required**: Production
- **Description**: Encryption key for identity registry in MEM-D.

---

### Gate Timeouts

Each gate has a configurable timeout (seconds). Default: 30s for all gates.

| Variable | Gate | Default |
|----------|------|---------|
| `UCIES_GATE_TIMEOUT_G1` | Provenance Chain | 30 |
| `UCIES_GATE_TIMEOUT_G2` | Cross-Domain Consistency | 30 |
| `UCIES_GATE_TIMEOUT_G3` | Reproducibility | 60 |
| `UCIES_GATE_TIMEOUT_G4` | Falsifiability | 30 |
| `UCIES_GATE_TIMEOUT_G5` | Epistemic Integrity | 30 |
| `UCIES_GATE_TIMEOUT_G6` | Minimum Evidence | 30 |
| `UCIES_GATE_TIMEOUT_G7` | Audit Trail | 30 |
| `UCIES_GATE_TIMEOUT_G8` | Cross-Domain Coherence | 60 |
| `UCIES_GATE_TIMEOUT_G9` | Context Preservation | 30 |
| `UCIES_GATE_TIMEOUT_G10` | Domain/Scope Enforcement | 30 |
| `UCIES_GATE_TIMEOUT_G11` | Knowledge State | 30 |
| `UCIES_GATE_TIMEOUT_G12` | Uncertainty Quantification | 30 |
| `UCIES_GATE_TIMEOUT_G13` | Temporal Consistency | 30 |
| `UCIES_GATE_TIMEOUT_G14` | Evidence Sufficiency | 30 |
| `UCIES_GATE_TIMEOUT_G15` | Governance Compliance | 30 |
| `UCIES_GATE_TIMEOUT_G16` | Constitutional Alignment | 30 |

---

### Assessment Defaults

#### `UCIES_DEFAULT_ASSESSMENT_TYPE`
- **Type**: string
- **Values**: `FULL`, `TARGETED`, `RAPID`, `DOMAIN`, `REMEDIATION`
- **Default**: `FULL`

#### `UCIES_RAPID_GATES`
- **Type**: comma-separated string
- **Default**: `G1,G5,G6,G7,G11,G14,G15,G16`
- **Description**: Gates executed for RAPID assessment type.

#### `UCIES_MAX_CONCURRENT_ASSESSMENTS`
- **Type**: integer
- **Default**: `10`
- **Description**: Maximum parallel assessments per pod.

#### `UCIES_ASSESSMENT_TIMEOUT`
- **Type**: integer (seconds)
- **Default**: `300`
- **Description**: Maximum assessment duration before timeout.

---

### Review Settings

#### `UCIES_REVIEW_TIMEOUT_CONSTITUTIONAL`
- **Type**: integer (seconds)
- **Default**: `7200` (2 hours)
- **Description**: Timeout for CONSTITUTIONAL priority reviews.

#### `UCIES_REVIEW_TIMEOUT_HIGH`
- **Type**: integer (seconds)
- **Default**: `86400` (24 hours)
- **Description**: Timeout for HIGH priority reviews.

#### `UCIES_REVIEW_TIMEOUT_STANDARD`
- **Type**: integer (seconds)
- **Default**: `259200` (72 hours)
- **Description**: Timeout for STANDARD priority reviews.

#### `UCIES_MAX_CONCURRENT_REVIEWS`
- **Type**: integer
- **Default**: `5`
- **Description**: Maximum reviews assigned to a single reviewer.

---

### Remediation Settings

#### `UCIES_REMEDIATION_OVERDUE_HOURS`
- **Type**: integer
- **Default**: `24`
- **Description**: Hours after which IN_PROGRESS remediation plan is considered overdue.

#### `UCIES_REMEDIATION_MAX_EXTENSION_DAYS`
- **Type**: integer
- **Default**: `30`
- **Description**: Maximum extension days for conditional pass deadline.

#### `UCIES_REMEDIATION_APPROVAL_TIMEOUT`
- **Type**: integer (seconds)
- **Default**: `604800` (7 days)
- **Description**: Timeout for remediation plan approval.

---

### Retention Policies

All retention periods defined by LAW-035.

| Variable | Default | Unit |
|----------|---------|------|
| `UCIES_RETENTION_EVIDENCE_YEARS` | `7` | years |
| `UCIES_RETENTION_KNOWLEDGE_YEARS` | `10` | years |
| `UCIES_RETENTION_DECISIONS_PERMANENT` | `true` | boolean |
| `UCIES_RETENTION_MODELS_YEARS` | `5` | years |
| `UCIES_RETENTION_PROCESSES_YEARS` | `3` | years |
| `UCIES_RETENTION_DOMAIN_YEARS` | `1` | years |
| `UCIES_RETENTION_WORKING_SESSION` | `true` | boolean (session-only) |

---

### Security

#### `UCIES_CORS_ALLOWED_ORIGINS`
- **Type**: string (comma-separated or `*`)
- **Default**: `*`
- **Description**: CORS allowed origins for API.

#### `UCIES_RATE_LIMIT_REQUESTS`
- **Type**: integer
- **Default**: `100`
- **Description**: Requests per minute per caller identity.

#### `UCIES_RATE_LIMIT_BURST`
- **Type**: integer
- **Default**: `20`
- **Description**: Burst allowance for rate limiting.

---

## Docker Compose Example

```yaml
services:
  ucies-api:
    image: ucies/api:1.0.0
    environment:
      - UCIES_ENVIRONMENT=production
      - UCIES_LOG_LEVEL=INFO
      - UCIES_LOG_FORMAT=json
      - UCIES_DATA_DIR=/data
      - UCIES_METRICS_ENABLED=true
      - UCIES_CONSTITUTIONAL_HALT_ENABLED=true
      - UCIES_CACA_ASSESSMENT_ENABLED=true
      - UCIES_UJIS_STUB_ENABLED=true
      - UCIES_DATABASE_EVIDENCE_PATH=/data/evidence/evidence.db
      - UCIES_DATABASE_KNOWLEDGE_PATH=/data/knowledge/knowledge.db
      - UCIES_DATABASE_DECISIONS_PATH=/data/decisions/decisions.db
      - UCIES_DATABASE_MODELS_PATH=/data/models/models.db
      - UCIES_DATABASE_PROCESSES_PATH=/data/processes/processes.db
      - UCIES_DATABASE_DOMAIN_PATH=/data/domain/domain.db
      - UCIES_DATABASE_WORKING_PATH=/data/working/working.db
      - UCIES_DB_ENCRYPTION_KEY_EVIDENCE=${DB_ENC_KEY_EVIDENCE}
      - UCIES_DB_ENCRYPTION_KEY_KNOWLEDGE=${DB_ENC_KEY_KNOWLEDGE}
      - UCIES_DB_ENCRYPTION_KEY_DECISIONS=${DB_ENC_KEY_DECISIONS}
      - UCIES_DB_ENCRYPTION_KEY_MODELS=${DB_ENC_KEY_MODELS}
      - UCIES_DB_ENCRYPTION_KEY_PROCESSES=${DB_ENC_KEY_PROCESSES}
      - UCIES_DB_ENCRYPTION_KEY_DOMAIN=${DB_ENC_KEY_DOMAIN}
      - UCIES_DB_ENCRYPTION_KEY_WORKING=${DB_ENC_KEY_WORKING}
      - UCIES_OTEL_EXPORTER_OTLP_ENDPOINT=http://otel-collector:4317
      - UCIES_OTEL_SERVICE_NAME=ucies-api
      - UCIES_SIGNING_PRIVATE_KEY=${SIGNING_PRIVATE_KEY}
      - UCIES_SIGNING_PUBLIC_KEY=${SIGNING_PUBLIC_KEY}
      - UCIES_IDENTITY_ENCRYPTION_KEY=${IDENTITY_ENC_KEY}
    volumes:
      - ucies-evidence:/data/evidence
      - ucies-knowledge:/data/knowledge
      - ucies-decisions:/data/decisions
      - ucies-models:/data/models
      - ucies-processes:/data/processes
      - ucies-domain:/data/domain
      - ucies-working:/data/working
```

---

## Kubernetes Deployment Example

```yaml
env:
  - name: UCIES_ENVIRONMENT
    value: "production"
  - name: UCIES_LOG_LEVEL
    value: "INFO"
  - name: UCIES_LOG_FORMAT
    value: "json"
  - name: UCIES_METRICS_ENABLED
    value: "true"
  - name: UCIES_DATA_DIR
    value: "/data"
  - name: UCIES_CONSTITUTIONAL_HALT_ENABLED
    value: "true"
  - name: UCIES_CACA_ASSESSMENT_ENABLED
    value: "true"
  - name: UCIES_UJIS_STUB_ENABLED
    value: "true"
  - name: UCIES_DATABASE_EVIDENCE_PATH
    value: "/data/evidence/evidence.db"
  - name: UCIES_DATABASE_KNOWLEDGE_PATH
    value: "/data/knowledge/knowledge.db"
  - name: UCIES_DATABASE_DECISIONS_PATH
    value: "/data/decisions/decisions.db"
  - name: UCIES_DATABASE_MODELS_PATH
    value: "/data/models/models.db"
  - name: UCIES_DATABASE_PROCESSES_PATH
    value: "/data/processes/processes.db"
  - name: UCIES_DATABASE_DOMAIN_PATH
    value: "/data/domain/domain.db"
  - name: UCIES_DATABASE_WORKING_PATH
    value: "/data/working/working.db"
  - name: UCIES_OTEL_EXPORTER_OTLP_ENDPOINT
    value: "http://otel-collector.monitoring:4317"
  - name: UCIES_OTEL_SERVICE_NAME
    value: "ucies-api"
  - name: PYTHONUNBUFFERED
    value: "1"
envFrom:
  - secretRef:
      name: ucies-secrets
```
