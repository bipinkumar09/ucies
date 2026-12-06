# 11 — Retention, Deletion & Migration Matrix (ISS-017 closure)

Applies to pilot scope. Every data class from plan/09 gets a retention rule, a deletion
procedure, and a migration note. Deletion is lawful-deletion-only; tombstones preserve
the fact of deletion (plan/09 §4.5).

**Production boundary:** these pilot retention periods and “permanent” defaults are not
approved for production user data. In particular, Jyotish birth/chart data must not inherit
permanent retention by default. Production retention, legal holds, deletion and audit
content require an approved jurisdiction-specific review, data minimization, export and
deletion behavior, and verified owner authority before launch.

## 1. Retention matrix

| Class | Retention | Deletion trigger | Procedure | Tombstone? |
|---|---|---|---|---|
| Working memory (MEM-W) | Session-scoped | Pipeline completion or process exit | Discard; no persistence | No (never persisted) |
| Evidence memory (MEM-E) | Permanent (pilot) | None in pilot; lawful-deletion request only | Legal review → owner decision → tombstone + content removal | Yes |
| Knowledge memory (MEM-K) | Permanent (pilot) | None in pilot; expiry marks state EXPIRED, record kept | Expiry is a state transition, not deletion | No (state change) |
| Model memory (MEM-M) | Version history permanent; artifacts until superseded + 90 days | Supersession + retention period | Mark artifact DELETED; version record kept | Yes for artifacts only |
| Decision memory (MEM-D) | Permanent | None (accountability, Law-024) | Never deleted; amendments only | No |
| Process memory (MEM-P) | Permanent (pilot) | None in pilot | Never deleted | No |
| Domain memory (MEM-U) | Until superseded by source | Source domain supersedes | Refresh from source; stale mark + tombstone of old version | Yes for stale versions |

## 2. Deletion procedure (all classes where deletion applies)

1. Deletion request recorded in Change Registry with requester, reason, legal basis.
2. Owner of the record class reviews; security reviewer consulted for personal data.
3. If approved: content removed, tombstone written (record ID, deletion date, authorising
   interface call, reason code). Lineage links to the tombstone remain.
4. If rejected: rejection recorded with reason; request archived.
5. **No hard deletion path exists in pilot code** — deletion is always tombstone + content
   removal, so "the fact of deletion" is never erasable (supports Law-015 continuity and
   Law-024 accountability).

## 3. Migration (pilot → post-pilot / second tenant)

- Pilot data is **not migrated** to a second tenant by default: domain memory (MEM-U) is
  a mirror, and pilot evidence/knowledge is pilot-scoped (Law-010 context integrity).
- Migration of any class requires: new assessment (G10), new owner assignment, new
  interface contracts. This is a registration event, not a copy operation.
- Export format: `export_for_audit` contract (plan/09 §3) produces a manifest + records
  in a documented, versioned format; migration consumes that manifest.

## 4. Legal review dependency

Retention periods above are pilot engineering decisions. Before any real-world deployment
(P8+), counsel (ISS-011/ISS-012 owner) must review against applicable data-protection
law; the matrix is then updated with legal-basis column. Recorded here as a known
dependency, not hidden.
