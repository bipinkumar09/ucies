# 09 — Memory Architecture (ISS-007 closure)

Spec §6 principle: memory must not be one undifferentiated database. This document
defines the memory classes, their stores, retention, and retrieval contracts for the
pilot scope. Every class maps to a Data Registry entry (registry/data/) when P2 opens.

## 1. Memory classes (pilot scope)

| Class | ID | Content | Mutability | Epistemic status carried? | Retention |
|---|---|---|---|---|---|
| Working memory | MEM-W | Current assessment context: active items, hypotheses under evaluation, scratch state | Volatile, per-process | Yes (status of each item) | Session-scoped; discarded on pipeline completion |
| Evidence memory | MEM-E | Accepted evidence objects (`EV-<UUIDv4>`): source, acquisition method, epistemic status, confidence, supersession links | Append-only; corrections by new records, never overwrite | Yes (immutable with record) | Pilot default is permanent; production retention requires approved class-specific purpose, jurisdiction, and deletion rules |
| Knowledge memory | MEM-K | Knowledge items (`KNO-<UUIDv4>`) with state machine position, scope, expiry | State transitions only; history preserved | Yes | Pilot default is permanent; production retention and deletion require approved class-specific rules |
| Model memory | MEM-M | Model artifacts (MDL-###): version, provenance, training data refs, validation results | Versioned; old versions retained | Simulation status per LAW-019 | Version history permanent; artifacts until superseded + retention period |
| Decision memory | MEM-D | Recommendations, authorisations, authorisation denials, execution outcomes | Append-only audit | Decision context recorded | Permanent (accountability, Law-024) |
| Process memory | MEM-P | Pipeline run records, stage outputs, failure records | Append-only | Run-level status | Permanent in pilot (reproducibility, Law-020) |
| Domain memory (UJIS) | MEM-U | Knowledge imported from UJIS | Read-only mirror; never mutated locally | Inherited from source domain | Until superseded by source domain (Law-015 continuity) |

## 2. Storage decisions (pilot)

- **Single-node, file-backed store** for pilot (ISS-009 pending; decision here is
  class-based, not engine-based). Each class is a separate logical store; the physical
  layout is an implementation detail decided at P4 with ADR DEC-003.
- **No cross-class joins at the storage layer.** Cross-class access only through the
  governed interfaces (IF contracts, doc 02 §3.3). This enforces Law-034 responsibility
  separation and prevents the "one undifferentiated database" failure mode.
- **Every write carries:** class, record ID, owner, timestamp, epistemic status (where
  applicable), and the interface call that authorised it. Writes without these fields
  are rejected at the interface — enforced in code, not policy text.

## 3. Retrieval contracts (all classes)

| Contract | Purpose | Constraints |
|---|---|---|
| fetch_by_id | Point retrieval | Requires record ID + caller identity + authorisation |
| search_by_scope | Class-scoped search (knowledge/evidence only) | Scope = domain, classification level, caller role |
| fetch_lineage | Supersession/provenance chain | Follows links only; returns full chain, never truncated |
| fetch_state_history | Knowledge state transition history | Returns all transitions; no filtering of "bad" history |
| export_for_audit | CACA/audit export | Read-only; includes all metadata; produces manifest |

## 4. Integrity rules

1. **Supersession, not deletion.** A superseded record remains retrievable via lineage;
   only the *current* pointer moves. This satisfies spec §10 (correction/withdrawal must
   not erase historical record) and Law-015 (continuity).
2. **No silent merges.** Two records may never be merged without an explicit, owned,
   audited merge record (Law-016 non-contamination).
3. **Quarantine is a state, not a store.** Quarantined items stay in knowledge memory
   with state QUARANTINED; they are excluded from retrieval-by-scope but present in
   lineage and audit.
4. **Domain memory is a mirror.** MEM-U is never written by pilot code; it is refreshed
   from the source domain and its staleness is recorded (Law-010 context integrity).
5. **Retention deletions** (where lawful, see plan/10) mark records DELETED with tombstone
   metadata; tombstones preserve the fact of deletion, never the content beyond what
   must be removed.

## 5. Open dependencies

- Physical engine choice → waits on ISS-009 (ADR DEC-003 at P4).
- UJIS refresh cadence → waits on ISS-010/ISS-021.
- Retention periods → defined in plan/10 (ISS-017), not here.
