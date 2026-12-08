# Review Workflow

A5+ reviewer assignment, decisions, and escalation (Gate G7, LAW-036).

## Module: `src/ucies/assessment/workflow.py`

### Class: `ReviewWorkflow`

```python
class ReviewWorkflow:
    """Manages A5+ review process for assessments."""
    
    def __init__(
        self,
        decision_store: DecisionMemoryStore,
        identity_registry: IdentityRegistry,
        notification_service: NotificationService,
        escalation_matrix: EscalationMatrix,
        metrics: MetricsCollector,
    ):
        ...
```

---

## Review Types & Priorities

| Priority | Code | Required Authority | Escalation Target | Timeout | Use Case |
|----------|------|-------------------|-------------------|---------|----------|
| **CONSTITUTIONAL** | `CONSTITUTIONAL` | A5+ | A7 (Sovereign) | 2 hours | Constitutional halt lift (LAW-036) |
| **HIGH** | `HIGH` | A5+ | A6 (Architect) | 24 hours | Critical gate failures, conditional pass |
| **STANDARD** | `STANDARD` | A5+ | A6 (Architect) | 72 hours | Regular assessment failures |

---

## Review Lifecycle

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        REVIEW LIFECYCLE                                      │
└─────────────────────────────────────────────────────────────────────────────┘

  CREATE          ASSIGN          REVIEW           DECIDE          COMPLETE
  ┌─────────┐    ┌─────────┐    ┌─────────┐    ┌─────────┐    ┌─────────┐
  │Assessment│    │Find     │    │Reviewer │    │Decision │    │Record   │
  │triggers  │───►│eligible │───►│examines │───►│records  │───►│decision │
  │review    │    │reviewers│    │evidence │    │decision │    │in MEM-D │
  └─────────┘    └─────────┘    └─────────┘    └─────────┘    └─────────┘
       │                                    │
       │         ┌──────────────────────────┘
       │         ▼
       │   ┌─────────────┐
       │   │  TIMEOUT?   │
       │   └──────┬──────┘
       │          │
       │    ┌─────┴─────┐
       ▼    ▼           ▼
   ESCALATE      AUTO-REJECT
   to target     (CONSTITUTIONAL
   authority     only with A7)
```

---

## Review Creation

```python
async def create_review(
    self,
    assessment_id: str,
    priority: ReviewPriority,
    required_authority: AuthorityLevel,
    escalation_target: AuthorityLevel,
    gate_results: dict[GateId, GateResult],
    evidence_package: EvidencePackage,
) -> Review:
    """Create a new review."""
    
    # 1. Generate review ID
    review_id = f"rev-{uuid4().hex[:8]}"
    
    # 2. Find eligible reviewers (A5+ with matching scope)
    reviewers = await self._find_eligible_reviewers(
        required_authority=required_authority,
        assessment_scope=evidence_package.scope,
        exclude=await self._get_conflicted_identities(assessment_id)
    )
    
    if not reviewers:
        # No reviewers available - escalate immediately
        return await self._escalate_immediately(
            review_id, assessment_id, priority, escalation_target,
            reason="NO_ELIGIBLE_REVIEWERS"
        )
    
    # 3. Assign primary reviewer (round-robin with load balancing)
    primary = await self._select_primary_reviewer(reviewers)
    
    # 4. Create review record
    review = Review(
        review_id=review_id,
        assessment_id=assessment_id,
        priority=priority,
        status=ReviewStatus.PENDING_ASSIGNMENT,
        primary_reviewer=primary.identity,
        assigned_reviewers=[r.identity for r in reviewers],
        required_authority=required_authority,
        escalation_target=escalation_target,
        gate_results=gate_results,
        evidence_package_hash=evidence_package.package_hash,
        created_at=datetime.utcnow(),
        timeout_at=self._calculate_timeout(priority),
        decisions=[],
    )
    
    # 5. Store in MEM-D
    await self.decision_store.store_review(review)
    
    # 6. Notify reviewers
    await self.notification_service.notify_review_assigned(review, primary)
    
    # 7. Start timeout monitor
    await self._start_timeout_monitor(review)
    
    # 8. Emit metrics
    metrics.reviews_created.labels(priority=priority.value).inc()
    
    return review
```

---

## Reviewer Eligibility

```python
async def _find_eligible_reviewers(
    self,
    required_authority: AuthorityLevel,
    assessment_scope: str,
    exclude: set[str],
) -> list[Reviewer]:
    """Find eligible reviewers for review."""
    
    # Query identity registry for A5+ identities
    candidates = await self.identity_registry.find_by_authority(
        min_authority=required_authority,
        scope_prefix=assessment_scope.split(":")[0]  # Domain level
    )
    
    eligible = []
    for candidate in candidates:
        # Skip excluded (conflicted)
        if candidate.identity in exclude:
            continue
        
        # Check current load
        active_reviews = await self.decision_store.count_active_reviews(candidate.identity)
        if active_reviews >= MAX_CONCURRENT_REVIEWS:
            continue
        
        # Check expertise match
        if not self._has_expertise(candidate, assessment_scope):
            continue
        
        eligible.append(Reviewer(
            identity=candidate.identity,
            authority=candidate.authority,
            expertise=candidate.expertise,
            current_load=active_reviews,
        ))
    
    # Sort by load (least loaded first), then authority (highest first)
    eligible.sort(key=lambda r: (r.current_load, -r.authority.value))
    
    return eligible
```

---

## Review Process

### Evidence Examination

```python
async def examine_evidence(self, review_id: str, reviewer_identity: CallerIdentity) -> EvidenceExamination:
    """Reviewer examines evidence package."""
    
    review = await self.get_review(review_id)
    self._validate_reviewer(review, reviewer_identity)
    
    # Load evidence package
    package = await self.evidence_store.get_package(review.assessment_id)
    
    # Verify package integrity
    verification = await verify_package(package)
    if not verification.valid:
        raise ReviewError(f"Evidence package invalid: {verification.reason}")
    
    # Present evidence for review
    examination = EvidenceExamination(
        review_id=review_id,
        reviewer=reviewer_identity.identity,
        evidence_package=package,
        gate_results=review.gate_results,
        constitutional_halt=review.constitutional_halt,
        started_at=datetime.utcnow(),
    )
    
    # Update review status
    await self._update_review_status(review_id, ReviewStatus.UNDER_REVIEW)
    
    return examination
```

### Decision Recording

```python
async def record_decision(
    self,
    review_id: str,
    reviewer_identity: CallerIdentity,
    decision: ReviewDecision,
    rationale: str,
    conditions: list[Condition] | None = None,
    waivers: list[Waiver] | None = None,
) -> ReviewDecisionRecord:
    """Record reviewer decision."""
    
    review = await self.get_review(review_id)
    self._validate_reviewer(review, reviewer_identity)
    self._validate_authority(reviewer_identity, review.required_authority)
    
    # Validate decision type for priority
    if review.priority == ReviewPriority.CONSTITUTIONAL:
        if decision not in {ReviewDecision.APPROVE, ReviewDecision.CONDITIONAL_PASS, 
                           ReviewDecision.REJECT, ReviewDecision.ESCALATE}:
            raise ReviewError("Invalid decision for CONSTITUTIONAL review")
    
    # For CONDITIONAL_PASS, conditions required
    if decision == ReviewDecision.CONDITIONAL_PASS:
        if not conditions:
            raise ReviewError("CONDITIONAL_PASS requires conditions")
        # Validate each condition
        for condition in conditions:
            await self._validate_condition(condition)
    
    # Create decision record
    decision_record = ReviewDecisionRecord(
        decision_id=f"dec-{uuid4().hex[:8]}",
        review_id=review_id,
        reviewer=reviewer_identity.identity,
        authority_level=reviewer_identity.authority,
        decision=decision,
        rationale=rationale,
        conditions=conditions or [],
        waivers=waivers or [],
        created_at=datetime.utcnow(),
    )
    
    # Store in MEM-D
    await self.decision_store.store_decision(decision_record)
    
    # Update review
    review.decisions.append(decision_record)
    
    # Check if review complete
    if self._is_review_complete(review):
        await self._finalize_review(review)
    elif decision == ReviewDecision.ESCALATE:
        await self._escalate(review, reviewer_identity, rationale)
    
    # Emit metrics
    metrics.review_decisions_total.labels(
        priority=review.priority.value,
        decision=decision.value
    ).inc()
    
    return decision_record
```

---

## Review Decisions

| Decision | Code | Effect | Authority | Conditions Required |
|----------|------|--------|-----------|---------------------|
| **APPROVE** | `APPROVE` | Assessment passes, halt lifted | A5+ | No |
| **CONDITIONAL_PASS** | `CONDITIONAL_PASS` | Pass with conditions | A5+ | **Yes** |
| **REJECT** | `REJECT` | Assessment fails, items quarantined | A5+ | No |
| **ESCALATE** | `ESCALATE` | Escalate to higher authority | A5+ | No |

### Decision Effects

```python
async def _apply_decision(self, review: Review, decision: ReviewDecisionRecord):
    """Apply decision effects."""
    
    if decision.decision == ReviewDecision.APPROVE:
        # Lift constitutional halt if active
        if review.constitutional_halt:
            await self.halt_store.deactivate(
                review.assessment_id,
                lifter_identity=decision.reviewer,
                reason=decision.rationale,
            )
        # Mark assessment passed
        await self.assessment_store.update_result(
            review.assessment_id,
            overall_passed=True,
            constitutional_halt_lifted=True,
        )
    
    elif decision.decision == ReviewDecision.CONDITIONAL_PASS:
        # Create conditional pass record
        await self.conditional_handler.create_conditional_pass(
            assessment_id=review.assessment_id,
            review_id=review.review_id,
            conditions=decision.conditions,
            waivers=decision.waivers,
            approver=decision.reviewer,
        )
        # Assessment passes conditionally
        await self.assessment_store.update_result(
            review.assessment_id,
            overall_passed=True,
            conditional_pass=True,
        )
    
    elif decision.decision == ReviewDecision.REJECT:
        # Quarantine failed items
        await self.quarantine_engine.quarantine_assessment(
            review.assessment_id,
            reason=decision.rationale,
            authority=decision.authority_level,
        )
        # Assessment fails
        await self.assessment_store.update_result(
            review.assessment_id,
            overall_passed=False,
            rejected=True,
        )
    
    elif decision.decision == ReviewDecision.ESCALATE:
        # Escalation handled separately
        pass
```

---

## Escalation

```python
async def _escalate(
    self,
    review: Review,
    escalator_identity: CallerIdentity,
    reason: str,
) -> EscalationRecord:
    """Escalate review to higher authority."""
    
    escalation = EscalationRecord(
        escalation_id=f"esc-{uuid4().hex[:8]}",
        review_id=review.review_id,
        from_authority=escalator_identity.authority,
        to_authority=review.escalation_target,
        reason=reason,
        escalator=escalator_identity.identity,
        created_at=datetime.utcnow(),
    )
    
    # Store
    await self.decision_store.store_escalation(escalation)
    
    # Notify escalation target
    targets = await self.identity_registry.find_by_authority(
        min_authority=review.escalation_target,
        scope_prefix=review.scope_prefix
    )
    for target in targets:
        await self.notification_service.notify_escalation(escalation, target)
    
    # Update review status
    await self._update_review_status(review.review_id, ReviewStatus.ESCALATED)
    
    # Emit metrics
    metrics.review_escalations_total.labels(
        from_authority=escalator_identity.authority.value,
        to_authority=review.escalation_target.value,
    ).inc()
    
    return escalation
```

### Escalation Matrix

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        ESCALATION MATRIX                                     │
├─────────────────┬─────────────────────┬─────────────────────────────────────┤
│ Review Priority │ Current Authority   │ Escalation Target                   │
├─────────────────┼─────────────────────┼─────────────────────────────────────┤
│ CONSTITUTIONAL  │ A5 (Governor)       │ A7 (Sovereign)                      │
│ CONSTITUTIONAL  │ A6 (Architect)      │ A7 (Sovereign)                      │
│ HIGH            │ A5 (Governor)       │ A6 (Architect)                      │
│ HIGH            │ A6 (Architect)      │ A7 (Sovereign)                      │
│ STANDARD        │ A5 (Governor)       │ A6 (Architect)                      │
│ STANDARD        │ A6 (Architect)      │ A7 (Sovereign)                      │
└─────────────────┴─────────────────────┴─────────────────────────────────────┘
```

---

## Timeout Handling

```python
async def _handle_timeout(self, review: Review):
    """Handle review timeout."""
    
    if review.priority == ReviewPriority.CONSTITUTIONAL:
        # Constitutional reviews: auto-escalate to A7
        await self._escalate(
            review,
            CallerIdentity(system="timeout", authority=AuthorityLevel.A7),
            "CONSTITUTIONAL_REVIEW_TIMEOUT_AUTO_ESCALATION"
        )
        # A7 must explicitly decide - no auto-reject
        metrics.review_timeouts_total.labels(
            priority=review.priority.value,
            action="escalated_to_A7"
        ).inc()
    
    elif review.priority == ReviewPriority.HIGH:
        # HIGH priority: escalate to A6
        await self._escalate(
            review,
            CallerIdentity(system="timeout", authority=AuthorityLevel.A6),
            "HIGH_PRIORITY_REVIEW_TIMEOUT"
        )
        metrics.review_timeouts_total.labels(
            priority=review.priority.value,
            action="escalated_to_A6"
        ).inc()
    
    else:
        # STANDARD: auto-reject after grace period
        grace_end = review.timeout_at + GRACE_PERIOD
        if datetime.utcnow() > grace_end:
            await self._auto_reject(review, "STANDARD_REVIEW_TIMEOUT")
            metrics.review_timeouts_total.labels(
                priority=review.priority.value,
                action="auto_rejected"
            ).inc()
```

---

## Review Completion

```python
def _is_review_complete(self, review: Review) -> bool:
    """Check if review has sufficient decisions."""
    
    # Count decisions by authority
    decisions_by_authority = defaultdict(list)
    for d in review.decisions:
        decisions_by_authority[d.authority_level].append(d)
    
    # Need at least one decision at required authority
    if review.required_authority not in decisions_by_authority:
        return False
    
    # For CONSTITUTIONAL, need A5+ explicit decision
    if review.priority == ReviewPriority.CONSTITUTIONAL:
        a5_plus = [d for d in review.decisions if d.authority_level >= AuthorityLevel.A5]
        if not a5_plus:
            return False
        # All A5+ must agree or escalation happened
        decisions = {d.decision for d in a5_plus}
        if len(decisions) > 1 and ReviewDecision.ESCALATE not in decisions:
            return False  # Conflicting decisions
    
    return True

async def _finalize_review(self, review: Review):
    """Finalize review and apply outcome."""
    
    # Determine outcome from decisions
    outcome = self._determine_outcome(review)
    
    review.status = ReviewStatus.COMPLETED
    review.outcome = outcome
    review.completed_at = datetime.utcnow()
    
    await self.decision_store.update_review(review)
    
    # Apply decision effects
    for decision in review.decisions:
        if decision.decision in {ReviewDecision.APPROVE, ReviewDecision.CONDITIONAL_PASS, ReviewDecision.REJECT}:
            await self._apply_decision(review, decision)
    
    # Notify stakeholders
    await self.notification_service.notify_review_completed(review, outcome)
    
    # Emit metrics
    metrics.reviews_completed_total.labels(
        priority=review.priority.value,
        outcome=outcome.value
    ).inc()
```

---

## API

### Create Review
```bash
POST /api/v1/reviews
{
  "assessment_id": "asm-abc123",
  "priority": "CONSTITUTIONAL",
  "required_authority": "A5"
}
```

### Get Review
```bash
GET /api/v1/reviews/{review_id}
```

### Record Decision
```bash
POST /api/v1/reviews/{review_id}/decisions
{
  "decision": "APPROVE",
  "rationale": "All critical gates now pass after remediation",
  "conditions": []
}
```

### Examine Evidence
```bash
GET /api/v1/reviews/{review_id}/evidence
```

### List Reviews
```bash
GET /api/v1/reviews?status=PENDING&priority=CONSTITUTIONAL
```

---

## Metrics

| Metric | Type | Labels |
|--------|------|--------|
| `ucies_reviews_created_total` | Counter | `priority` |
| `ucies_reviews_completed_total` | Counter | `priority`, `outcome` |
| `ucies_review_duration_seconds` | Histogram | `priority` |
| `ucies_review_timeouts_total` | Counter | `priority`, `action` |
| `ucies_review_decisions_total` | Counter | `priority`, `decision` |
| `ucies_review_escalations_total` | Counter | `from_authority`, `to_authority` |
| `ucies_reviewer_load` | Gauge | `reviewer_identity` |
