# ADR-006 — Hybrid runtime placement policy

**Status:** Approved design default for planning; workload decisions and deployment authorization pending.
**Decision source:** Owner-approved direction: cloud for scalable workloads, on-premises for restricted data, and edge for local execution, subject to security and sovereignty assessment.
**Scope:** Technology-independent reference architecture; no vendors, regions, operating systems, orchestrators, databases, or production targets selected.

## Context

The proposed UCIES architecture requires technology-independent computation across cloud, on-premises, hybrid, edge, and distributed environments. Actual workloads, data classifications, jurisdictions, recovery objectives, and UCOS runtime constraints have not been supplied. A placement decision without these facts would create unsupported security and sovereignty claims.

## Decision

Adopt a conditional hybrid model:

- **Cloud:** scalable workloads and data only where classification, service terms, region, security controls, and sovereignty review permit.
- **On-premises:** restricted workloads/data where policy, risk, or sovereignty assessment requires organizational control.
- **Edge:** bounded local execution where latency, connectivity, sensing, or local operation requires it; enforce signed updates, local identity/policy, resource limits, safe offline behavior, and controlled synchronization.
- **Cross-zone communication:** authenticated, encrypted, minimized, policy-checked contracts. Synchronization cannot bypass source-side restrictions. Shared control services must not create an unassessed data path around local controls.

This is a placement policy, not an infrastructure implementation decision. Workloads may be placed only after the record below is completed and approved.

## Per-workload decision record

1. Workload ID, purpose, owner role, criticality, users, and domain.
2. Input/output data classes, sources, rights, permitted purposes, retention/deletion, and sensitivity.
3. Jurisdictions, residency/sovereignty, transfers, subprocessors, and applicable agreement references.
4. Compute, accelerator, latency, throughput, concurrency, availability, recovery, and offline requirements.
5. OS/image, container/isolation, application runtime, orchestration, database/event/storage, and model hosting needs.
6. Network boundaries, identity, authorization, secrets/keys, encryption, and audit controls.
7. Monitoring, patching, vulnerability/supply-chain, incident response, backup, restore, and operational ownership.
8. Threat/hazard review, residual risks, alternatives, cost envelope, decision authority, and approval evidence.

## Consequences and unresolved choices

Hybrid placement increases configuration, identity, patching, observability, key-management, synchronization, and recovery complexity. Select actual compute, accelerators, OS/container strategy, app/service runtime, databases, event infrastructure, storage, model hosting/orchestration, networking, secrets manager, monitoring, backup, and recovery only after workload and security assessments. Keep the platform vendor-neutral at architecture level until those assessments are complete.

## Acceptance and change control

ISS-009 design decision is recorded. The issue remains in progress until workload assessments, approved ADR/baseline, and verification evidence exist. This ADR does not pass CACA gates, establish legal compliance, choose suppliers, or authorize deployment. Reassess on material changes to data class, jurisdiction, provider, workload, threat model, or recovery needs.
