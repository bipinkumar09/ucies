# Cross-Domain Validation

Cross-domain consistency and coherence validation (Gates G2, G8, G9).

## Overview

UCIES enforces strict domain boundaries (LAW-020, LAW-023) while allowing controlled cross-domain knowledge sharing through validated gates.

## Domain Model

```python
@dataclass
class Domain:
    name: str                    # e.g., "ml", "infrastructure", "finance"
    scope_prefix: str            # e.g., "ucies:ml", "ucies:infra"
    ontology_version: str
    trusted_sources: list[str]   # External authorities
    contamination_rules: ContaminationRules
```

### Standard Domains
| Domain | Scope Prefix | Purpose |
|--------|--------------|---------|
| `core` | `ucies:core` | Constitutional framework itself |
| `ml` | `ucies:ml` | Machine learning models, data |
| `infrastructure` | `ucies:infra` | Systems, networking, hardware |
| `finance` | `ucies:finance` | Financial models, risk |
| `legal` | `ucies:legal` | Compliance, regulations |
| `security` | `ucies:security` | Threat models, vulnerabilities |

---

## Gate G2: Cross-Domain Consistency

**Validates**: Definitions consistent across domains (LAW-004, LAW-005)

### Trigger
- Any assessment referencing concepts from multiple domains
- Knowledge import from MEM-U to MEM-K

### Validation Logic

```python
class CrossDomainConsistencyValidator:
    async def validate(self, context: AssessmentContext) -> CrossDomainResult:
        # 1. Extract all concept references
        concepts = extract_concepts(context.evidence_package)
        
        # 2. Group by concept across domains
        concept_domains = defaultdict(set)
        for concept in concepts:
            concept_domains[concept.name].add(concept.domain)
        
        # 3. Check multi-domain concepts
        inconsistencies = []
        for concept_name, domains in concept_domains.items():
            if len(domains) > 1:
                # Get definitions from each domain
                definitions = await self.get_definitions(concept_name, domains)
                
                # Check epistemic status propagation (LAW-004)
                statuses = [d.epistemic_status for d in definitions]
                weakest = min(statuses, key=EPISTEMIC_WEAKNESS_ORDER.get)
                
                for d in definitions:
                    if d.epistemic_status != weakest:
                        inconsistencies.append(DefinitionDrift(
                            concept=concept_name,
                            domain=d.domain,
                            expected_status=weakest,
                            actual_status=d.epistemic_status,
                            definition_hash=d.definition_hash
                        ))
        
        return CrossDomainResult(
            imports_validated=[],
            contamination_detected=[],
            coherence_score=1.0 - len(inconsistencies) / max(1, len(concept_domains)),
            inconsistencies=inconsistencies
        )
```

---

## Gate G8: Cross-Domain Coherence

**Validates**: Domain imports pass contamination check (LAW-016, LAW-017)

### Trigger
- MEM-U → MEM-K import (EXTERNAL → INTERNAL transition)
- Domain knowledge synchronization

### Contamination Check

```python
class ContaminationChecker:
    """Detects semantic contamination in cross-domain imports."""
    
    async def check(self, concept: str, source_domain: str, target_domain: str) -> ContaminationResult:
        # 1. Get source definition
        source_def = await self.domain_store.get_definition(source_domain, concept)
        if not source_def:
            return ContaminationResult(contaminated=True, reason="SOURCE_NOT_FOUND")
        
        # 2. Get target domain ontology
        target_ontology = await self.ontology_store.get(target_domain)
        
        # 3. Check for semantic drift
        drift_score = self._semantic_drift(source_def, target_ontology)
        if drift_score > CONTAMINATION_THRESHOLD:
            return ContaminationResult(
                contaminated=True,
                reason="SEMANTIC_DRIFT",
                details={"drift_score": drift_score, "threshold": CONTAMINATION_THRESHOLD}
            )
        
        # 4. Check for conflicting axioms
        conflicts = self._check_axiom_conflicts(source_def, target_ontology)
        if conflicts:
            return ContaminationResult(
                contaminated=True,
                reason="AXIOM_CONFLICT",
                details={"conflicts": conflicts}
            )
        
        # 5. Check for circular dependencies
        if await self._would_create_cycle(concept, source_domain, target_domain):
            return ContaminationResult(
                contaminated=True,
                reason="CIRCULAR_DEPENDENCY"
            )
        
        return ContaminationResult(contaminated=False)
    
    def _semantic_drift(self, source: Definition, target: Ontology) -> float:
        """Compute semantic drift using embedding similarity."""
        source_embedding = self.embedder.embed(source.definition)
        target_embedding = self.embedder.embed(target.get_concept_definition(source.name))
        return 1.0 - cosine_similarity(source_embedding, target_embedding)
    
    def _check_axiom_conflicts(self, source: Definition, target: Ontology) -> list[AxiomConflict]:
        conflicts = []
        for axiom in source.axioms:
            if target.has_conflicting_axiom(axiom):
                conflicts.append(AxiomConflict(
                    source_axiom=axiom,
                    target_axiom=target.get_conflicting_axiom(axiom)
                ))
        return conflicts
```

---

## Gate G9: Context Preservation

**Validates**: Context fidelity maintained across domains (LAW-018, LAW-019)

### Trigger
- Cross-domain evidence usage
- Knowledge import/export

### Validation Logic

```python
class ContextPreservationValidator:
    async def validate(
        self, 
        evidence: EvidenceItem, 
        source_context: ContextSnapshot,
        target_context: ContextSnapshot
    ) -> ContextPreservationResult:
        
        violations = []
        
        # 1. Check context snapshot exists (LAW-018)
        if not evidence.context_snapshot:
            violations.append(ContextMissing(evidence.evidence_id))
        
        # 2. Verify critical context preserved
        critical_fields = ["assumptions", "constraints", "environment", "scope"]
        for field in critical_fields:
            source_val = getattr(source_context, field, None)
            target_val = getattr(target_context, field, None)
            if source_val and not self._context_compatible(source_val, target_val):
                violations.append(ContextFieldMismatch(
                    evidence_id=evidence.evidence_id,
                    field=field,
                    source=source_val,
                    target=target_val
                ))
        
        # 3. Check no false completeness (LAW-019)
        if evidence.epistemic_status == "unknown" and evidence.claims_completeness:
            violations.append(FalseCompleteness(evidence.evidence_id))
        
        # 4. Scope limitation (LAW-021)
        if evidence.scope and not scope_allows(evidence.scope, target_context.scope):
            violations.append(ScopeExceeded(evidence.evidence_id, evidence.scope, target_context.scope))
        
        return ContextPreservationResult(
            preserved=len(violations) == 0,
            violations=violations,
            fidelity_score=1.0 - len(violations) / len(critical_fields)
        )
```

---

## Domain Import Flow (MEM-U → MEM-K)

```
External Source
      │
      ▼
┌─────────────┐
│ Domain      │  ← Domain Adapter (per source type)
│ Adapter     │
└──────┬──────┘
       │ Raw domain knowledge
       ▼
┌─────────────┐
│ MEM-U       │  ← DomainMemoryStore (1yr retention)
│ (Domain)    │
└──────┬──────┘
       │ Import request
       ▼
┌─────────────┐     ┌─────────────┐
│ G8 Check    │────►│ Contamination│
│ (Coherence) │     │ Check       │
└──────┬──────┘     └──────┬──────┘
       │                   │
       │ Clean             │ Contaminated
       ▼                   ▼
┌─────────────┐     ┌─────────────┐
│ G9 Check    │     │ QUARANTINE  │
│ (Context)   │     │ (MEM-K)     │
└──────┬──────┘     └─────────────┘
       │
       │ Preserved
       ▼
┌─────────────┐
│ MEM-K       │  ← KnowledgeMemoryStore (10yr retention)
│ (Internal)  │     State: VALIDATING → VALIDATED → PUBLISHED
└─────────────┘
```

---

## Cross-Domain Evidence Usage

When assessment uses evidence from multiple domains:

```python
async def validate_cross_domain_evidence(
    self, 
    evidence_items: list[EvidenceItem],
    assessment_domain: str
) -> CrossDomainEvidenceResult:
    
    # Group by domain
    by_domain = defaultdict(list)
    for item in evidence_items:
        by_domain[item.domain].append(item)
    
    # Assessment domain must explicitly allow cross-domain
    allowed = await self.domain_policy.get_allowed_domains(assessment_domain)
    
    violations = []
    for domain, items in by_domain.items():
        if domain != assessment_domain:
            if domain not in allowed:
                violations.append(UnauthorizedDomainAccess(
                    assessment_domain=assessment_domain,
                    accessed_domain=domain,
                    evidence_count=len(items)
                ))
            
            # Each cross-domain item must have G8/G9 validation
            for item in items:
                if not item.g8_validated or not item.g9_validated:
                    violations.append(UnvalidatedCrossDomainEvidence(
                        evidence_id=item.evidence_id,
                        source_domain=domain
                    ))
    
    return CrossDomainEvidenceResult(
        valid=len(violations) == 0,
        violations=violations,
        domains_accessed=list(by_domain.keys())
    )
```

---

## Domain Policy Configuration

```yaml
# registry/domain-policy.yaml
domains:
  core:
    allows: ["ml", "infrastructure", "finance", "legal", "security"]
    requires_gates: ["G8", "G9"]
  
  ml:
    allows: ["core", "infrastructure"]
    requires_gates: ["G8", "G9"]
    contamination_threshold: 0.15
  
  infrastructure:
    allows: ["core", "ml", "security"]
    requires_gates: ["G8", "G9"]
  
  finance:
    allows: ["core", "legal"]
    requires_gates: ["G8", "G9", "G2"]
    contamination_threshold: 0.05  # Stricter
  
  legal:
    allows: ["core", "finance", "security"]
    requires_gates: ["G8", "G9"]
  
  security:
    allows: ["core", "infrastructure", "legal"]
    requires_gates: ["G8", "G9", "G2"]
    contamination_threshold: 0.1
```

---

## Metrics

| Metric | Type | Labels |
|--------|------|--------|
| `ucies_cross_domain_validations_total` | Counter | `result=pass|fail`, `gate=G2|G8|G9` |
| `ucies_contamination_detections_total` | Counter | `source_domain`, `target_domain`, `reason` |
| `ucies_context_preservation_score` | Histogram | `gate=G9` |
| `ucies_domain_imports_total` | Counter | `source_domain`, `target_domain`, `result=clean|contaminated|quarantined` |
