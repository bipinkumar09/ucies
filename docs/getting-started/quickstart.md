# Quickstart Guide

Get UCIES Ω∞ running in 5 minutes.

## Prerequisites

- Docker 24+ or Kubernetes 1.28+
- Python 3.11+ (for SDK)

---

## Option 1: Docker (Fastest)

```bash
# Pull and run
docker run -d \
  --name ucies-api \
  -p 8000:8000 \
  -v ucies-data:/data \
  ghcr.io/echelonx-ventures/ucies:latest

# Verify health
curl http://localhost:8000/health/live
curl http://localhost:8000/health/ready
```

---

## Option 2: Docker Compose (Development)

```bash
# Clone and start
git clone https://github.com/echelonx-ventures/ucies.git
cd ucies
docker compose --profile dev up -d

# Access
# API: http://localhost:8000
# Metrics: http://localhost:9090/metrics
```

---

## Option 3: Kubernetes (Production)

```bash
# Apply manifests
kubectl apply -k k8s/overlays/prod

# Verify deployment
kubectl get pods -n ucies
kubectl get svc -n ucies

# Port forward for testing
kubectl port-forward -n ucies svc/ucies-api 8000:8000
```

---

## Option 4: Python SDK

```bash
# Install
pip install ucies

# Quick test
python -c "
from ucies import UCIESClient
client = UCIESClient('http://localhost:8000')
print(client.health())
"
```

---

## First Assessment

```bash
# Via REST API
curl -X POST http://localhost:8000/api/v1/assessments \
  -H "Content-Type: application/json" \
  -H "X-Caller-Identity: user:test-user" \
  -d '{
    "assessment_type": "FULL",
    "items": ["EVD-001"],
    "gates": ["G1", "G5", "G6"]
  }'

# Via CLI
ucies assess --type FULL --items EVD-001 --gates G1,G5,G6
```

---

## Next Steps

- [Installation Guide](installation.md) - Detailed setup options
- [Configuration](configuration.md) - Environment variables and config
- [First Assessment Walkthrough](first-assessment.md) - Complete example
- [Architecture Overview](../architecture/overview.md) - Understand the system
