# Configuration Reference

Complete configuration reference for UCIES Ω∞ Constitutional Governance Framework.

## Configuration Sources (Priority Order)

1. **Environment Variables** (highest)
2. **Config File** (`/etc/ucies/config.yaml` or `~/.ucies/config.yaml`)
3. **Kubernetes ConfigMap** (in cluster)
4. **Defaults** (lowest)

---

## Environment Variables

### Core Settings

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `UCIES_ENVIRONMENT` | string | `development` | Environment: `development`, `staging`, `production` |
| `UCIES_LOG_LEVEL` | string | `INFO` | Log level: `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL` |
| `UCIES_LOG_FORMAT` | string | `json` | Log format: `json`, `text` |
| `UCIES_DATA_DIR` | string | `/data` | Root data directory for SQLite databases |
| `UCIES_METRICS_ENABLED` | bool | `true` | Enable Prometheus metrics endpoint |
| `UCIES_CONSTITUTIONAL_HALT_ENABLED` | bool | `true` | Enable constitutional halt enforcement |
| `UCIES_CACA_ASSESSMENT_ENABLED` | bool | `true` | Enable CACA assessment pipeline |
| `UCIES_UJIS_STUB_ENABLED` | bool | `true` | Enable UJIS integration stub |
| `PYTHONUNBUFFERED` | string | `1` | Python unbuffered output |

### Database Paths (Per Memory Class)

| Variable | Default | Description |
|----------|---------|-------------|
| `UCIES_DATABASE_EVIDENCE_PATH` | `/data/evidence/evidence.db` | MEM-E database |
| `UCIES_DATABASE_KNOWLEDGE_PATH` | `/data/knowledge/knowledge.db` | MEM-K database |
| `UCIES_DATABASE_DECISIONS_PATH` | `/data/decisions/decisions.db` | MEM-D database |
| `UCIES_DATABASE_MODELS_PATH` | `/data/models/models.db` | MEM-M database |
| `UCIES_DATABASE_PROCESSES_PATH` | `/data/processes/processes.db` | MEM-P database |
| `UCIES_DATABASE_DOMAIN_PATH` | `/data/domain/domain.db` | MEM-U database |
| `UCIES_DATABASE_WORKING_PATH` | `/data/working/working.db` | MEM-W database |

### Database Encryption

| Variable | Required | Description |
|----------|----------|-------------|
| `UCIES_DB_ENCRYPTION_KEY_EVIDENCE` | Production | 32-byte base64 key for MEM-E |
| `UCIES_DB_ENCRYPTION_KEY_KNOWLEDGE` | Production | 32-byte base64 key for MEM-K |
| `UCIES_DB_ENCRYPTION_KEY_DECISIONS` | Production | 32-byte base64 key for MEM-D |
| `UCIES_DB_ENCRYPTION_KEY_MODELS` | Production | 32-byte base64 key for MEM-M |
| `UCIES_DB_ENCRYPTION_KEY_PROCESSES` | Production | 32-byte base64 key for MEM-P |
| `UCIES_DB_ENCRYPTION_KEY_DOMAIN` | Production | 32-byte base64 key for MEM-U |
| `UCIES_DB_ENCRYPTION_KEY_WORKING` | Production | 32-byte base64 key for MEM-W |

### Observability

| Variable | Default | Description |
|----------|---------|-------------|
| `UCIES_OTEL_EXPORTER_OTLP_ENDPOINT` | `http://otel-collector:4317` | OTLP gRPC endpoint |
| `UCIES_OTEL_SERVICE_NAME` | `ucies-api` | Service name for traces |
| `UCIES_OTEL_TRACES_SAMPLER` | `parentbased_traceidratio` | Trace sampler |
| `UCIES_OTEL_TRACES_SAMPLER_ARG` | `0.1` | Sampling rate (10%) |
| `UCIES_METRICS_PORT` | `9090` | Prometheus metrics port |
| `UCIES_METRICS_PATH` | `/metrics` | Metrics endpoint path |

### API Signing Keys

| Variable | Required | Description |
|----------|----------|-------------|
| `UCIES_SIGNING_PRIVATE_KEY` | Production | Ed25519 private key (base64) |
| `UCIES_SIGNING_PUBLIC_KEY` | Production | Ed25519 public key (base64) |

### Identity Registry

| Variable | Required | Description |
|----------|----------|-------------|
| `UCIES_IDENTITY_ENCRYPTION_KEY` | Production | 32-byte base64 key for identity encryption |

### Gate Timeouts

| Variable | Default | Description |
|----------|---------|-------------|
| `UCIES_GATE_TIMEOUT_G1` | `30` | Provenance Chain timeout (seconds) |
| `UCIES_GATE_TIMEOUT_G2` | `30` | Cross-Domain Consistency timeout |
| ... | ... | ... (all 16 gates) |
| `UCIES_GATE_TIMEOUT_G16` | `30` | Constitutional Alignment timeout |

### Assessment Defaults

| Variable | Default | Description |
|----------|---------|-------------|
| `UCIES_DEFAULT_ASSESSMENT_TYPE` | `FULL` | Default assessment type |
| `UCIES_RAPID_GATES` | `G1,G5,G6,G7,G11,G14,G15,G16` | Gates for RAPID type |
| `UCIES_MAX_CONCURRENT_ASSESSMENTS` | `10` | Max parallel assessments |
| `UCIES_ASSESSMENT_TIMEOUT` | `300` | Assessment timeout (seconds) |

### Review Settings

| Variable | Default | Description |
|----------|---------|-------------|
| `UCIES_REVIEW_TIMEOUT_CONSTITUTIONAL` | `7200` | Constitutional review timeout (2 hours) |
| `UCIES_REVIEW_TIMEOUT_HIGH` | `86400` | High priority timeout (24 hours) |
| `UCIES_REVIEW_TIMEOUT_STANDARD` | `259200` | Standard timeout (72 hours) |
| `UCIES_MAX_CONCURRENT_REVIEWS` | `5` | Max reviews per reviewer |

### Remediation Settings

| Variable | Default | Description |
|----------|---------|-------------|
| `UCIES_REMEDIATION_OVERDUE_HOURS` | `24` | Hours before remediation overdue |
| `UCIES_REMEDIATION_MAX_EXTENSION_DAYS` | `30` | Max extension for conditional pass |
| `UCIES_REMEDIATION_APPROVAL_TIMEOUT` | `604800` | Plan approval timeout (7 days) |

### Retention Settings

| Variable | Default | Description |
|----------|---------|-------------|
| `UCIES_RETENTION_EVIDENCE_YEARS` | `7` | Evidence retention (years) |
| `UCIES_RETENTION_KNOWLEDGE_YEARS` | `10` | Knowledge retention (years) |
| `UCIES_RETENTION_DECISIONS_PERMANENT` | `true` | Decisions retained permanently |
| `UCIES_RETENTION_MODELS_YEARS` | `5` | Models retention (years) |
| `UCIES_RETENTION_PROCESSES_YEARS` | `3` | Processes retention (years) |
| `UCIES_RETENTION_DOMAIN_YEARS` | `1` | Domain retention (years) |
| `UCIES_RETENTION_WORKING_SESSION` | `true` | Working memory session-only |

### Security

| Variable | Default | Description |
|----------|---------|-------------|
| `UCIES_CORS_ALLOWED_ORIGINS` | `*` | CORS allowed origins |
| `UCIES_RATE_LIMIT_REQUESTS` | `100` | Requests per minute per identity |
| `UCIES_RATE_LIMIT_BURST` | `20` | Burst allowance |

---

## Config File Format

### `/etc/ucies/config.yaml`

```yaml
# UCIES Configuration
environment: production
log_level: INFO
log_format: json
data_dir: /data
metrics_enabled: true
constitutional_halt_enabled: true
caca_assessment_enabled: true
ujis_stub_enabled: true

# Database paths
database:
  evidence: /data/evidence/evidence.db
  knowledge: /data/knowledge/knowledge.db
  decisions: /data/decisions/decisions.db
  models: /data/models/models.db
  processes: /data/processes/processes.db
  domain: /data/domain/domain.db
  working: /data/working/working.db

# Database encryption (base64 encoded 32-byte keys)
encryption:
  evidence: "base64-key"
  knowledge: "base64-key"
  decisions: "base64-key"
  models: "base64-key"
  processes: "base64-key"
  domain: "base64-key"
  working: "base64-key"

# Observability
observability:
  otel:
    exporter_endpoint: "http://otel-collector:4317"
    service_name: "ucies-api"
    traces_sampler: "parentbased_traceidratio"
    traces_sampler_arg: "0.1"
  metrics:
    port: 9090
    path: "/metrics"

# API signing keys (base64 encoded Ed25519)
signing:
  private_key: "base64-private-key"
  public_key: "base64-public-key"

# Identity registry encryption
identity:
  encryption_key: "base64-key"

# Gate timeouts (seconds)
gate_timeouts:
  G1: 30
  G2: 30
  G3: 60
  G4: 30
  G5: 30
  G6: 30
  G7: 30
  G8: 60
  G9: 30
  G10: 30
  G11: 30
  G12: 30
  G13: 30
  G14: 30
  G15: 30
  G16: 30

# Assessment defaults
assessment:
  default_type: FULL
  rapid_gates: [G1, G5, G6, G7, G11, G14, G15, G16]
  max_concurrent: 10
  timeout: 300

# Review settings
review:
  timeout:
    constitutional: 7200
    high: 86400
    standard: 259200
  max_concurrent_per_reviewer: 5

# Remediation settings
remediation:
  overdue_hours: 24
  max_extension_days: 30
  approval_timeout: 604800

# Retention policies (years, except working=session)
retention:
  evidence: 7
  knowledge: 10
  decisions: permanent
  models: 5
  processes: 3
  domain: 1
  working: session

# Security
security:
  cors_allowed_origins: ["*"]
  rate_limit:
    requests_per_minute: 100
    burst: 20
```

---

## Kubernetes ConfigMap

### Generated by Kustomize (k8s/base/kustomization.yaml)

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: ucies-config
  namespace: ucies
data:
  UCIES_ENVIRONMENT: "production"
  UCIES_LOG_LEVEL: "INFO"
  UCIES_LOG_FORMAT: "json"
  UCIES_METRICS_ENABLED: "true"
  UCIES_DATA_DIR: "/data"
  UCIES_CONSTITUTIONAL_HALT_ENABLED: "true"
  UCIES_CACA_ASSESSMENT_ENABLED: "true"
  UCIES_UJIS_STUB_ENABLED: "true"
  PYTHONUNBUFFERED: "1"
```

---

## Secrets

### Kubernetes Secret (k8s/base/secret.yaml)

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: ucies-secrets
  namespace: ucies
type: Opaque
stringData:
  UCIES_OTEL_EXPORTER_OTLP_ENDPOINT: "http://otel-collector.monitoring:4317"
  UCIES_DB_ENCRYPTION_KEY_EVIDENCE: "base64-key"
  UCIES_DB_ENCRYPTION_KEY_KNOWLEDGE: "base64-key"
  UCIES_DB_ENCRYPTION_KEY_DECISIONS: "base64-key"
  UCIES_DB_ENCRYPTION_KEY_MODELS: "base64-key"
  UCIES_DB_ENCRYPTION_KEY_PROCESSES: "base64-key"
  UCIES_DB_ENCRYPTION_KEY_DOMAIN: "base64-key"
  UCIES_DB_ENCRYPTION_KEY_WORKING: "base64-key"
  UCIES_SIGNING_PRIVATE_KEY: "base64-key"
  UCIES_SIGNING_PUBLIC_KEY: "base64-key"
  UCIES_IDENTITY_ENCRYPTION_KEY: "base64-key"
```

---

## Generating Encryption Keys

```bash
# Generate 32-byte base64 key
openssl rand -base64 32

# Generate Ed25519 key pair
openssl genpkey -algorithm Ed25519 -out private_key.pem
openssl pkey -in private_key.pem -pubout -out public_key.pem

# Base64 encode
base64 -w 0 private_key.pem
base64 -w 0 public_key.pem
```

---

## Configuration Validation

```bash
# Validate configuration
python -m ucies.config validate

# Show effective configuration
python -m ucies.config show --source=all
```
