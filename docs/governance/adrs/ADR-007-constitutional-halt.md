# ADR-007: Global Constitutional Halt with A5+ Review Lift

**Status**: Accepted
**Date**: 2025-05-01
**Deciders**: A7 Constitutional Authority
**Consulted**: A5 Constitutional Officers, A6 Governance Board, Platform Team

## Context

UCIES requires a mechanism to immediately suspend all operations when constitutional integrity is compromised (LAW-030). The halt must be:
- **Instantaneous**: No grace period for critical failures
- **Global**: All pods, all domains, all assessments
- **Reversible**: But only by constitutional authority (LAW-036)
- **Auditable**: Complete record of trigger, duration, resolution

Options considered:
1. **Application-level flag** in shared config
2. **Kubernetes admission webhook** blocking new work
3. **Service mesh circuit breaker** (Istio/Linkerd)
4. **Database-level read-only** + API gate
5. **Distributed lock** (etcd/Consul) with TTL

## Decision

Implement **dual-layer halt**:
1. **Application layer**: Atomic flag in MEM-D (Decisions DB) checked at every governed entry point
2. **Infrastructure layer**: Kubernetes `ValidatingAdmissionPolicy` blocking new assessment pods

### Rationale

| Factor | App Flag + K8s Policy | Admission Webhook | Service Mesh | DB Read-Only | Distributed Lock |
|--------|----------------------|-------------------|--------------|--------------|------------------|
| **Latency** | <1ms (local check) | ~10ms (webhook) | ~5ms | ~1ms | ~5ms |
| **Reliability** | High (local + K8s) | Medium (webhook HA) | Medium (mesh HA) | High | Medium (cluster) |
| **Constitutional audit** | Native (MEM-D record) | External | External | Partial | External |
| **A5+ lift control** | Direct (API + DB) | Complex | Complex | Direct | Complex |
| **Zero-dependency** | Yes (SQLite + K8s) | No (webhook svc) | No (mesh) | Yes | No (etcd) |

## Consequences

### Positive
- **Instant enforcement**: In-process check at every API entry point
- **Defense in depth**: K8s policy catches direct pod creation
- **Constitutional record**: Halt event = immutable row in MEM-D
- **Clear authority**: Only A5+ can write `halt_lifted_at` timestamp
- **Observable**: Prometheus metric `ucies_constitutional_halt_active`

### Negative
- **Two-layer sync**: Must ensure both layers consistent
- **K8s policy CRD**: Requires K8s 1.26+ (GA in 1.28)
- **In-flight work**: Currently executing assessments complete but no new gates

### Neutral
- **Halt scope**: All namespaces with `ucies` label
- **Lift process**: Manual A5+ action via CLI/API (no auto-lift)

## Implementation

### Application Layer
```python
# src/ucies/governance/halt.py
class ConstitutionalHalt:
    def __init__(self, decisions_store: DecisionsStore):
        self.store = decisions_store
    
    def is_active(self) -> bool:
        row = self.store.query("SELECT halted_at, lifted_at FROM constitutional_halt ORDER BY halted_at DESC LIMIT 1")
        return row and row["lifted_at"] is None
    
    def trigger(self, reason: HaltReason, assessment_id: str, authority: AuthorityLevel) -> HaltRecord:
        if authority < AuthorityLevel.A5:
            raise InsufficientAuthority("Constitutional halt requires A5+")
        return self.store.insert_halt(reason, assessment_id, authority)
    
    def lift(self, authority: AuthorityLevel, justification: str) -> HaltRecord:
        if authority < AuthorityLevel.A5:
            raise InsufficientAuthority("Constitutional halt lift requires A5+")
        return self.store.update_halt_lift(justification, authority)
```

### K8s ValidatingAdmissionPolicy
```yaml
# k8s/base/constitutional-halt-policy.yaml
apiVersion: policy.admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicy
metadata:
  name: ucies-constitutional-halt
spec:
  failurePolicy: Fail
  matchConstraints:
    resourceRules:
      - apiGroups: [""]
        apiVersions: ["v1"]
        resources: ["pods"]
        operations: ["CREATE"]
  validations:
    - expression: "!has(object.metadata.labels['ucies/constitutional-halt']) || object.metadata.labels['ucies/constitutional-halt'] != 'active'"
      message: "Constitutional halt active - new pods blocked per LAW-030"
---
apiVersion: policy.admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicyBinding
metadata:
  name: ucies-constitutional-halt-binding
spec:
  policyName: ucies-constitutional-halt
  validationActions: [Deny]
  matchResources:
    namespaceSelector:
      matchLabels:
        ucies/constitutional-halt: "enabled"
```

### Halt Controller (syncs MEM-D → K8s label)
```python
# src/ucies/k8s/halt_controller.py
class HaltController:
    async def reconcile(self):
        halt = await self.halt_store.get_active_halt()
        for ns in self.target_namespaces:
            if halt and halt.is_active:
                await self.k8s.label_namespace(ns, "ucies/constitutional-halt", "active")
            else:
                await self.k8s.label_namespace(ns, "ucies/constitutional-halt", "inactive")
```

## References
- LAW-030 (Constitutional Halt), LAW-036 (Review Lift)
- [Constitutional Halt Runbook](../../operations/runbooks/constitutional-halt.md)
- [Observability: Constitutional Metrics](../../operations/observability.md#constitutional-metrics)