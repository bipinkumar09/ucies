# ADR-009: API-Layer Authority Enforcement (A0–A7)

**Status**: Accepted
**Date**: 2025-06-01
**Deciders**: A6 Governance Board
**Consulted**: A5 Constitutional Officers, Security Team, API Team

## Context

UCIES defines 8 authority levels (A0–A7) governing who can perform what actions. Enforcement must be:
- **At every entry point**: CLI, REST API, Python SDK
- **Before side effects**: Check authority before DB writes, gate execution
- **Auditable**: Every authority check logged with decision
- **Constitutional**: A4 ceiling for recommendations, A5+ for constitutional actions

Options considered:
1. **Middleware-only** (FastAPI dependencies)
2. **Decorator-based** on handler functions
3. **Policy engine** (OPA/Rego) external
4. **Domain-driven** in service layer
5. **Hybrid**: Middleware + service-layer validation

## Decision

**Hybrid approach**: FastAPI middleware for coarse-grained (authentication, rate limiting) + service-layer authority validators for fine-grained (per-action authorization).

### Rationale

| Factor | Middleware Only | Decorators | OPA External | Service Layer | Hybrid |
|--------|-----------------|------------|--------------|---------------|--------|
| **Entry point coverage** | All HTTP | All decorated | All HTTP | All calls | All |
| **Context awareness** | Low (request only) | Medium | High (policy data) | High (domain) | High |
| **Constitutional audit** | Basic | Good | Excellent | Excellent | Excellent |
| **Performance** | Fast | Fast | Slow (network) | Fast | Fast |
| **A4 ceiling enforcement** | Hard | Hard | Easy | Easy | Easy |
| **Testability** | Good | Good | Medium | Excellent | Excellent |

## Consequences

### Positive
- **Defense in depth**: Middleware catches unauthenticated, service layer catches unauthorized
- **A4 ceiling**: Enforced at service layer for all recommendation-returning endpoints
- **Constitutional actions**: Explicit A5+ check in halt, remediation, review lift endpoints
- **Testable**: Unit test service validators independently
- **Observable**: Authority decision metrics per endpoint

### Negative
- **Duplication risk**: Must keep middleware + service layer in sync
- **More code**: Two enforcement layers

### Neutral
- **Identity resolution**: Middleware resolves caller → authority level
- **Context passing**: Authority level in request state for service layer

## Implementation

### Authority Levels
```python
# src/ucies/governance/authority.py
class AuthorityLevel(StrEnum):
    A0_OBSERVER = "A0"
    A1_CONTRIBUTOR = "A1"
    A2_ANALYST = "A2"
    A3_REVIEWER = "A3"
    A4_LEAD_REVIEWER = "A4"      # Recommendation ceiling
    A5_CONSTITUTIONAL_OFFICER = "A5"
    A6_GOVERNANCE_BOARD = "A6"
    A7_CONSTITUTIONAL_AUTHORITY = "A7"

AUTHORITY_HIERARCHY = {
    AuthorityLevel.A0_OBSERVER: 0,
    AuthorityLevel.A1_CONTRIBUTOR: 1,
    AuthorityLevel.A2_ANALYST: 2,
    AuthorityLevel.A3_REVIEWER: 3,
    AuthorityLevel.A4_LEAD_REVIEWER: 4,
    AuthorityLevel.A5_CONSTITUTIONAL_OFFICER: 5,
    AuthorityLevel.A6_GOVERNANCE_BOARD: 6,
    AuthorityLevel.A7_CONSTITUTIONAL_AUTHORITY: 7,
}

RECOMMENDATION_CEILING = AuthorityLevel.A4_LEAD_REVIEWER
CONSTITUTIONAL_ACTION_MINIMUM = AuthorityLevel.A5_CONSTITUTIONAL_OFFICER
```

### Middleware (Coarse)
```python
# src/ucies/api/middleware/authority.py
async def authority_middleware(request: Request, call_next):
    # 1. Authenticate (mTLS, JWT, API key)
    identity = await authenticate(request)
    
    # 2. Resolve authority from identity registry (MEM-D)
    authority = await identity_registry.get_authority(identity.id)
    
    # 3. Rate limit by authority
    await rate_limiter.check(identity, authority)
    
    # 4. Inject into request state
    request.state.identity = identity
    request.state.authority = authority
    
    # 5. Audit log
    await audit_log.log_authority_check(identity, authority, request.url.path)
    
    return await call_next(request)
```

### Service Validators (Fine)
```python
# src/ucies/governance/validators.py
class AuthorityValidator:
    def __init__(self, identity_registry: IdentityRegistry):
        self.registry = identity_registry
    
    def require_minimum(self, authority: AuthorityLevel, minimum: AuthorityLevel, action: str):
        if AUTHORITY_HIERARCHY[authority] < AUTHORITY_HIERARCHY[minimum]:
            raise InsufficientAuthority(
                f"{action} requires {minimum}+ (caller: {authority})"
            )
        audit_log.log_authorization(authority, minimum, action, "GRANTED")
    
    def require_constitutional(self, authority: AuthorityLevel, action: str):
        self.require_minimum(authority, CONSTITUTIONAL_ACTION_MINIMUM, action)
    
    def enforce_recommendation_ceiling(self, authority: AuthorityLevel, action: str):
        if AUTHORITY_HIERARCHY[authority] > AUTHORITY_HIERARCHY[RECOMMENDATION_CEILING]:
            raise AuthorityCeilingExceeded(
                f"{action} cannot return recommendations above {RECOMMENDATION_CEILING}"
            )

# Usage in services
class ReviewService:
    def __init__(self, validator: AuthorityValidator):
        self.validator = validator
    
    async def submit_review(self, review: Review, authority: AuthorityLevel):
        self.validator.require_minimum(authority, AuthorityLevel.A3_REVIEWER, "submit_review")
        # A3+ can submit, but...
        self.validator.enforce_recommendation_ceiling(authority, "submit_review")
        # ...A4 ceiling on recommendations
        ...
    
    async def lift_constitutional_halt(self, halt_id: str, authority: AuthorityLevel):
        self.validator.require_constitutional(authority, "lift_constitutional_halt")
        # A5+ only
        ...
```

### Action-to-Authority Mapping
| Action | Minimum Authority | Ceiling |
|--------|------------------|---------|
| View reports | A0 | — |
| Submit evidence | A1 | — |
| Trigger assessment | A2 | — |
| Execute gates | A2 | — |
| Write evidence packages | A2 | — |
| Submit review | A3 | A4 |
| Approve review | A3 | A4 |
| Conditional pass | A3 | A4 |
| Create remediation plan | A3 | A4 |
| **Recommend constitutional decision** | A3 | **A4** |
| **Lift constitutional halt** | **A5** | — |
| **Approve remediation** | **A5** | — |
| **Constitutional review** | **A5** | — |
| Policy changes | A6 | — |
| Law amendments | A6 | — |
| Emergency powers | A7 | — |

## References
- [Authority Architecture](../../architecture/authority.md)
- LAW-025, LAW-026, LAW-030, LAW-036
- [API Reference: Authority Headers](../../reference/api-reference.md#authority-headers)