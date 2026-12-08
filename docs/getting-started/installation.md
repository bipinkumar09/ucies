# Installation Guide

Complete installation instructions for all deployment targets.

## System Requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| CPU | 2 cores | 4+ cores |
| Memory | 2 GB | 8+ GB |
| Storage | 10 GB | 50+ GB (SSD) |
| Network | 1 Gbps | 10 Gbps |

## Docker Installation

### Quick Start

```bash
docker run -d \
  --name ucies-api \
  -p 8000:8000 \
  -v ucies-evidence:/data/evidence \
  -v ucies-knowledge:/data/knowledge \
  -v ucies-decisions:/data/decisions \
  -v ucies-models:/data/models \
  -v ucies-processes:/data/processes \
  -v ucies-domain:/data/domain \
  -v ucies-working:/data/working \
  ghcr.io/echelonx-ventures/ucies:latest
```

### With Custom Configuration

```bash
docker run -d \
  --name ucies-api \
  -p 8000:8000 \
  -e UCIES_LOG_LEVEL=DEBUG \
  -e UCIES_METRICS_ENABLED=true \
  -e UCIES_OTEL_EXPORTER_OTLP_ENDPOINT=http://otel:4317 \
  -v ucies-data:/data \
  ghcr.io/echelonx-ventures/ucies:latest
```

### Production Docker Compose

```yaml
# docker-compose.prod.yml
version: '3.8'
services:
  ucies-api:
    image: ghcr.io/echelonx-ventures/ucies:latest
    ports:
      - "8000:8000"
      - "9090:9090"
    volumes:
      - ucies-evidence:/data/evidence
      - ucies-knowledge:/data/knowledge
      - ucies-decisions:/data/decisions
      - ucies-models:/data/models
      - ucies-processes:/data/processes
      - ucies-domain:/data/domain
      - ucies-working:/data/working
    environment:
      - UCIES_ENVIRONMENT=production
      - UCIES_LOG_LEVEL=INFO
      - UCIES_LOG_FORMAT=json
      - UCIES_METRICS_ENABLED=true
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 2G
        reservations:
          cpus: '0.5'
          memory: 512M
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health/ready"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s

volumes:
  ucies-evidence:
  ucies-knowledge:
  ucies-decisions:
  ucies-models:
  ucies-processes:
  ucies-domain:
  ucies-working:
```

```bash
docker compose -f docker-compose.prod.yml up -d
```

---

## Kubernetes Installation

### Prerequisites

- Kubernetes 1.28+
- kubectl configured
- Helm 3+ (optional, for dependencies)
- Cert-manager (for TLS)
- Prometheus Operator (for monitoring)
- Grafana Operator (for dashboards)

### Quick Install with Kustomize

```bash
# Clone repository
git clone https://github.com/echelonx-ventures/ucies.git
cd ucies

# Review and customize
cat k8s/overlays/prod/kustomization.yaml

# Deploy
kubectl apply -k k8s/overlays/prod

# Verify
kubectl get all -n ucies
kubectl logs -n ucies -l app.kubernetes.io/component=api -f
```

### Required Cluster Resources

```bash
# Create namespace and RBAC (if not using kustomize)
kubectl apply -f k8s/base/namespace.yaml
kubectl apply -f k8s/base/rbac.yaml

# Create PVCs (requires storage class 'fast-ssd')
kubectl apply -f k8s/base/pvc.yaml

# Verify storage
kubectl get pvc -n ucies
```

### Storage Class Configuration

```yaml
# fast-ssd-storageclass.yaml
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: fast-ssd
provisioner: kubernetes.io/aws-ebs  # or gce-pd, azure-disk, etc.
parameters:
  type: gp3
  fsType: ext4
volumeBindingMode: WaitForFirstConsumer
allowVolumeExpansion: true
```

```bash
kubectl apply -f fast-ssd-storageclass.yaml
```

---

## Python SDK Installation

### From PyPI

```bash
pip install ucies
```

### From Source

```bash
git clone https://github.com/echelonx-ventures/ucies.git
cd ucies
pip install -e .
```

### Development Installation

```bash
pip install -e ".[dev,test]"
```

---

## Verification

### Health Checks

```bash
# Liveness
curl -f http://localhost:8000/health/live

# Readiness
curl -f http://localhost:8000/health/ready

# Full status
curl http://localhost:8000/api/v1/status
```

### Expected Responses

```json
// /health/live
{"status": "alive", "timestamp": "2026-12-08T..."}

// /health/ready
{"status": "ready", "checks": {"database": "ok", "constitutional_halt": "inactive"}}

// /api/v1/status
{
  "version": "1.0.0",
  "environment": "production",
  "constitutional_halt_active": false,
  "memory_classes": 7,
  "gates_operational": 16
}
```

---

## Troubleshooting

### Common Issues

| Issue | Solution |
|-------|----------|
| PVCs stuck in Pending | Check storage class exists and has capacity |
| Pods CrashLoopBackOff | Check logs: `kubectl logs -n ucies -l app.kubernetes.io/component=api` |
| Constitutional halt active | Check `/api/v1/constitutional-halt` and review runbook |
| Metrics not appearing | Verify ServiceMonitor and Prometheus config |

### Logs

```bash
# Docker
docker logs ucies-api -f

# Kubernetes
kubectl logs -n ucies -l app.kubernetes.io/component=api -f --tail=100
```

---

## Next Steps

- [Configuration](configuration.md) - Environment variables and settings
- [First Assessment](first-assessment.md) - Run your first assessment
- [Deployment Guide](../operations/deployment.md) - Production deployment details
