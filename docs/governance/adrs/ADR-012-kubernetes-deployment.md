# ADR-012: Kustomize-Based K8s with Dev/Prod Overlays

**Status**: Accepted
**Date**: 2025-07-15
**Deciders**: A6 Governance Board
**Consulted**: A5 Constitutional Officers, Platform Team, SRE Team

## Context

UCIES requires Kubernetes deployment with:
- **Environment separation**: dev, staging, production
- **Constitutional compliance**: Resource limits, security contexts, network policies
- **GitOps ready**: Declarative, version-controlled
- **Progressive delivery**: Canary, rollback capability
- **Multi-cluster**: Future multi-region

Options considered:
1. **Helm charts** (popular, templating)
2. **Kustomize** (native K8s, no templating)
3. **Kpt** (Google, package-based)
4. **Flux/ArgoCD native** (GitOps operators)
5. **Custom manifests** (not scalable)

## Decision

**Kustomize** with base + overlays (dev/prod), managed by Flux/ArgoCD for GitOps.

### Rationale

| Factor | Kustomize | Helm | Kpt | Flux Native | Custom |
|--------|-----------|------|-----|-------------|--------|
| **Native K8s** | Yes (built-in) | No (template) | Yes | Yes | Yes |
| **No templating** | Yes | No | Yes | Yes | N/A |
| **Overlay support** | First-class | Values files | Packages | Kustomize | Manual |
| **Validation** | `kustomize build` | `helm template` | `kpt eval` | `flux build` | Manual |
| **Learning curve** | Low | Medium | Medium | Low | Low |
| **GitOps integration** | Excellent | Good | Good | Native | Manual |
| **Constitutional audit** | Plain YAML | Rendered YAML | Plain YAML | Plain YAML | Plain YAML |

Kustomize's "no templating" = constitutional auditability (what you see = what deploys).

## Consequences

### Positive
- **Declarative**: Pure YAML, no logic in manifests
- **Overlay isolation**: Dev/prod differences explicit
- **Validation**: `kubectl kustomize` catches errors pre-deploy
- **GitOps native**: Flux/ArgoCD apply kustomizations directly
- **Constitutional**: Every resource change = git commit

### Negative
- **Verbose**: More YAML than Helm templates
- **No conditionals**: Workaround via overlays/patches
- **No functions**: Complex transforms need external tools

### Neutral
- **Base resources**: 12 manifests (namespace, configmap, pvc, deployment, service, hpa, pdb, networkpolicy, rbac, servicemonitor, prometheus-rules, grafana-dashboards)
- **Overlays**: dev (replicas=1, resources=low), prod (replicas=3+, resources=high, stricter policies)

## Implementation

### Directory Structure
```
k8s/
├── base/
│   ├── kustomization.yaml
│   ├── namespace.yaml
│   ├── configmap.yaml
│   ├── pvc.yaml
│   ├── rbac.yaml
│   ├── networkpolicy.yaml
│   ├── deployment.yaml
│   ├── service.yaml
│   ├── hpa.yaml
│   ├── pdb.yaml
│   ├── servicemonitor.yaml
│   ├── prometheus-rules.yaml
│   └── grafana-dashboards.yaml
├── overlays/
│   ├── dev/
│   │   ├── kustomization.yaml
│   │   └── patches/
│   │       ├── deployment-replicas.yaml
│   │       └── deployment-resources.yaml
│   └── prod/
│       ├── kustomization.yaml
│       └── patches/
│           ├── deployment-replicas.yaml
│           ├── deployment-resources.yaml
│           ├── networkpolicy-strict.yaml
│           └── pdb-strict.yaml
```

### Base Kustomization
```yaml
# k8s/base/kustomization.yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization

namespace: ucies

resources:
  - namespace.yaml
  - pvc.yaml
  - rbac.yaml
  - networkpolicy.yaml
  - deployment.yaml
  - service.yaml
  - hpa.yaml
  - pdb.yaml
  - servicemonitor.yaml
  - prometheus-rules.yaml
  - grafana-dashboards.yaml

commonLabels:
  app.kubernetes.io/name: ucies
  app.kubernetes.io/managed-by: kustomize
  app.kubernetes.io/part-of: ucies-omega

configMapGenerator:
  - name: ucies-config
    behavior: create
    literals:
      - UCIES_ENVIRONMENT=production
      - UCIES_LOG_LEVEL=INFO
      - UCIES_LOG_FORMAT=json
      - UCIES_METRICS_ENABLED=true
      - UCIES_DATA_DIR=/data
      - UCIES_CONSTITUTIONAL_HALT_ENABLED=true
      - UCIES_CACA_ASSESSMENT_ENABLED=true
      - UCIES_UJIS_STUB_ENABLED=true
      - PYTHONUNBUFFERED=1

images:
  - name: ucies/api
    newTag: "1.0.0"
```

### Dev Overlay
```yaml
# k8s/overlays/dev/kustomization.yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization

namespace: ucies-dev

resources:
  - ../../base

patches:
  - path: patches/deployment-replicas.yaml
  - path: patches/deployment-resources.yaml

configMapGenerator:
  - name: ucies-config
    behavior: merge
    literals:
      - UCIES_ENVIRONMENT=development
      - UCIES_LOG_LEVEL=DEBUG

images:
  - name: ucies/api
    newTag: "latest"
```

### Prod Overlay
```yaml
# k8s/overlays/prod/kustomization.yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization

namespace: ucies

resources:
  - ../../base

patches:
  - path: patches/deployment-replicas.yaml
  - path: patches/deployment-resources.yaml
  - path: patches/networkpolicy-strict.yaml
  - path: patches/pdb-strict.yaml

configMapGenerator:
  - name: ucies-config
    behavior: merge
    literals:
      - UCIES_ENVIRONMENT=production
      - UCIES_LOG_LEVEL=INFO

images:
  - name: ucies/api
    newTag: "1.0.0"
```

### Validation Pipeline
```yaml
# .github/workflows/k8s-validate.yaml
name: K8s Manifest Validation
on: [push, pull_request]
jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Install kustomize
        run: |
          curl -s "https://raw.githubusercontent.com/kubernetes-sigs/kustomize/master/hack/install_kustomize.sh" | bash
          sudo mv kustomize /usr/local/bin/
      - name: Validate base
        run: kustomize build k8s/base > /dev/null
      - name: Validate dev overlay
        run: kustomize build k8s/overlays/dev > /dev/null
      - name: Validate prod overlay
        run: kustomize build k8s/overlays/prod > /dev/null
      - name: Kubeconform
        run: |
          kustomize build k8s/base | kubeconform -strict -kubernetes-version 1.28.0
          kustomize build k8s/overlays/dev | kubeconform -strict -kubernetes-version 1.28.0
          kustomize build k8s/overlays/prod | kubeconform -strict -kubernetes-version 1.28.0
```

## References
- [Deployment Operations](../../operations/deployment.md)
- `k8s/base/*.yaml`, `k8s/overlays/dev/*`, `k8s/overlays/prod/*`
- [GitOps with Flux](https://fluxcd.io/)