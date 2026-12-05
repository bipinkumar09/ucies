# Language-agnostic UCIES conformance rules
#
# Any implementation of UCIES in ANY language must enforce these rules.
# The JSON Schemas in contracts/ define the data contracts.
# This file defines the enforcement invariants in pseudocode.

## Epistemic status enforcement (LAW-003)

Every acquired item MUST have an `epistemic_status` field from the 14 valid values.
Any implementation MUST reject an item without a valid status.

```
VALID_STATUSES = {
  "OBSERVED", "REPORTED", "RECORDED", "INFERRED", "HYPOTHESISED", "ASSUMED",
  "SIMULATED", "EXPERIMENTALLY_VALIDATED", "INDEPENDENTLY_VERIFIED",
  "DISPUTED", "UNKNOWN", "INACCESSIBLE", "UNOBSERVABLE", "INAPPLICABLE"
}

for each acquired_item:
  require item.epistemic_status in VALID_STATUSES
  reject if missing or invalid
```

## Knowledge state machine (LAW-015)

Knowledge claims follow a 12-state FSM. Any implementation MUST reject transitions
not listed in the legal_transitions map.

```
LEGAL_TRANSITIONS = {
  "NEWLY_ACQUIRED": ["UNDER_ASSESSMENT"],
  "UNDER_ASSESSMENT": ["VERIFIED", "DISPUTED", "REJECTED"],
  "VERIFIED": ["ACCEPTED_WITHIN_SCOPE", "DISPUTED", "CONTRADICTED"],
  "DISPUTED": ["UNDER_ASSESSMENT", "CONTRADICTED"],
  "ACCEPTED_WITHIN_SCOPE": ["DEPRECATED", "CONTRADICTED"],
  "CONTRADICTED": ["UNDER_ASSESSMENT"],
  "DEPRECATED": ["SUPERSEDED", "WITHDRAWN"],
  "SUPERSEDED": ["RETRACTED"],
  "EXPIRED": ["RETRACTED"],
  "RETRACTED": [],
  "WITHDRAWN": [],
  "REJECTED": []
}

for each state_transition:
  require target_state in LEGAL_TRANSITIONS[current_state]
  reject if not allowed
```

## Memory class separation (LAW-034)

7 memory classes: MEM-W, MEM-E, MEM-K, MEM-M, MEM-D, MEM-P, MEM-U.
No cross-class joins allowed. Access only through governed interfaces.

```
VALID_CLASSES = {"MEM-W", "MEM-E", "MEM-K", "MEM-M", "MEM-D", "MEM-P", "MEM-U"}

for each cross_class_access:
  require caller.memory_class == target.memory_class
    OR governed_interface with caller_identity and authorisation
  reject otherwise
```

## CACA gates (LAW-036)

16 gates (G1..G16). Each gate must be PASSED before a capability can operate.
Baseline approval requires independent reviewer (ISS-013).

```
for each capability_operation:
  require gate.status == "PASSED"
  require gate.valid_until > now
  require independent_reviewer != requester_identity
  reject if any check fails
```

## Evidence integrity (LAW-006)

Every evidence record must have non-empty source, acquisition_method, and timestamp.
Integrity hash: SHA-256(source | method | timestamp | epistemic_status | owner).

```
VALIDATE_EVIDENCE(evidence):
  require evidence.source != ""
  require evidence.acquisition_method != ""
  require evidence.timestamp is not None
  compute hash = SHA256(source + method + timestamp + status + owner)
  require hash matches stored integrity_hash
```

## Ownership (LAW-002)

Every element must have exactly one canonical owner. Multiple owners are rejected.

```
for each element:
  require element.owners has exactly 1 entry
  reject if 0 or >1 owners
```

## Retention (plan/11)

Working memory: session-scoped (expires at end of session).
All other memory classes: retain indefinitely (no deletion).

```
RETENTION_POLICY = {
  "MEM-W": "session",  # delete at session end
  "MEM-E": "permanent",
  "MEM-K": "permanent",
  "MEM-M": "permanent",
  "MEM-D": "permanent",
  "MEM-P": "permanent",
  "MEM-U": "permanent"
}
```
