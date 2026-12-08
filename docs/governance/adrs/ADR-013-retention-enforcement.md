# ADR-013: Automated Retention with Legal Hold Override

**Status**: Accepted
**Date**: 2025-08-01
**Deciders**: A6 Governance Board
**Consulted**: A5 Constitutional Officers, Legal Team, Storage Team

## Context

LAW-035 mandates retention periods per memory class:
- MEM-E (Evidence): 7 years
- MEM-K (Knowledge): 10 years
- MEM-D (Decisions): Permanent
- MEM-M (Models): 5 years
- MEM-P (Processes): 3 years
- MEM-U (Domain): 1 year
- MEM-W (Working): Session only

Requirements:
- **Automated enforcement**: No manual intervention for standard retention
- **Legal hold**: Override retention for litigation/regulatory
- **Audit trail**: Every deletion logged with authority
- **Constitutional**: LAW-035, LAW-011, LAW-012

Options considered:
1. **Application-level TTL** (background job)
2. **Database-level TTL** (SQLite doesn't support)
3. **File-system TTL** (tmpwatch/cron)
4. **Kubernetes CronJob** (preferred)
5. **External policy engine** (OPA)

## Decision

**Kubernetes CronJob** per memory class, scanning file age, with legal hold flag in MEM-D.

### Rationale

| Factor | K8s CronJob | App Job | FS TTL | OPA |
|--------|-------------|---------|--------|-----|
| **K8s native** | Yes | No | No | Yes |
| **Per-class schedule** | Yes | Yes | Hard | Yes |
| **Legal hold check** | Query MEM-D | Query MEM-D | No | Query MEM-D |
| **Audit trail** | Job logs + DB | DB | Syslog | OPA logs |
| **Constitutional fit** | High | Medium | Low | High |
| **Operational simplicity** | High | Medium | High | Low |

## Consequences

### Positive
- **Declarative schedules**: Cron expressions in K8s manifests
- **Independent per class**: Different schedules, different retention
- **Legal hold**: Checks MEM-D `legal_holds` table before deletion
- **Auditable**: Each run logs deletions to MEM-P (processes)
- **Constitutional**: A5+ can create/remove legal holds

### Negative
- **File-level only**: No row-level retention (intentional: append-only)
- **Clock dependency**: Relies on file mtime (use `ctime` for creation)
- **PVC access**: Job needs PVC mounted (read-write for deletion)

### Neutral
- **Schedule**: Daily at 02:00 UTC (configurable)
- **Grace period**: 24h buffer beyond retention
- **Dry-run mode**: Default for safety

## Implementation

### CronJob Manifest
```yaml
# k8s/base/retention-cronjobs.yaml
apiVersion: batch/v1
kind: CronJob
metadata:
  name: ucies-retention-evidence
  namespace: ucies
spec:
  schedule: "0 2 * * *"  # Daily 02:00 UTC
  concurrencyPolicy: Forbid
  successfulJobsHistoryLimit: 3
  failedJobsHistoryLimit: 3
  jobTemplate:
    spec:
      template:
        spec:
          serviceAccountName: ucies-retention
          restartPolicy: OnFailure
          containers:
            - name: retention
              image: ucies/retention:1.0.0
              args:
                - "--memory-class=evidence"
                - "--retention-years=7"
                - "--data-dir=/data"
              volumeMounts:
                - name: data-evidence
                  mountPath: /data/evidence
                - name: data-decisions
                  mountPath: /data/decisions  # For legal hold check
              env:
                - name: UCIES_DATABASE_DECISIONS_PATH
                  value: "/data/decisions/decisions.db"
          volumes:
            - name: data-evidence
              persistentVolumeClaim:
                claimName: ucies-data-evidence
            - name: data-decisions
              persistentVolumeClaim:
                claimName: ucies-data-decisions
---
# Repeat for each memory class with appropriate schedule/retention
```

### Retention Engine
```python
# src/ucies/retention/engine.py
class RetentionEngine:
    def __init__(self, memory_class: MemoryClass, retention_years: int, data_dir: Path, decisions_db: Path):
        self.memory_class = memory_class
        self.retention_seconds = retention_years * 365 * 24 * 3600
        self.data_dir = data_dir
        self.decisions_db = decisions_db
    
    def run(self, dry_run: bool = True) -> RetentionReport:
        legal_holds = self._fetch_legal_holds()
        deleted = []
        errors = []
        held = []
        
        for db_file in self.data_dir.rglob("*.db*"):  # Includes -wal, -shm
            if db_file.name in legal_holds:
                held.append(db_file.name)
                continue
            
            age = time.time() - db_file.stat().st_ctime
            if age > self.retention_seconds:
                if not dry_run:
                    try:
                        db_file.unlink()
                        # Also delete WAL/SHM
                        for ext in [".db-wal", ".db-shm"]:
                            wal = db_file.with_suffix(db_file.suffix + ext)
                            if wal.exists():
                                wal.unlink()
                        deleted.append(db_file.name)
                        self._audit_log(db_file.name, "DELETED", age)
                    except Exception as e:
                        errors.append(f"{db_file.name}: {e}")
                else:
                    deleted.append(f"[DRY-RUN] {db_file.name}")
        
        return RetentionReport(
            memory_class=self.memory_class,
            dry_run=dry_run,
            deleted=deleted,
            held=held,
            errors=errors,
        )
    
    def _fetch_legal_holds(self) -> set[str]:
        """Query MEM-D for active legal holds on this memory class."""
        conn = sqlite3.connect(self.decisions_db)
        rows = conn.execute("""
            SELECT resource_name FROM legal_holds 
            WHERE memory_class = ? AND released_at IS NULL
        """, (self.memory_class.value,)).fetchall()
        return {r[0] for r in rows}
    
    def _audit_log(self, resource: str, action: str, age_seconds: float):
        # Log to MEM-P (processes)
        ...
```

### Legal Hold Management
```python
# src/ucies/governance/legal_hold.py
class LegalHoldManager:
    def __init__(self, decisions_store: DecisionsStore):
        self.store = decisions_store
    
    def create_hold(self, memory_class: MemoryClass, resource: str, 
                    reason: str, authority: AuthorityLevel) -> LegalHold:
        if authority < AuthorityLevel.A5_CONSTITUTIONAL_OFFICER:
            raise InsufficientAuthority("Legal hold requires A5+")
        return self.store.insert_legal_hold(memory_class, resource, reason, authority)
    
    def release_hold(self, hold_id: str, authority: AuthorityLevel, 
                     justification: str) -> LegalHold:
        if authority < AuthorityLevel.A5_CONSTITUTIONAL_OFFICER:
            raise InsufficientAuthority("Legal hold release requires A5+")
        return self.store.release_legal_hold(hold_id, authority, justification)
```

### Database Schema (MEM-D)
```sql
CREATE TABLE legal_holds (
    id TEXT PRIMARY KEY,
    memory_class TEXT NOT NULL,  -- 'evidence', 'knowledge', etc.
    resource_name TEXT NOT NULL,  -- e.g., 'evidence.db'
    reason TEXT NOT NULL,
    created_by TEXT NOT NULL,     -- identity ID
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    released_by TEXT,
    released_at TIMESTAMP,
    release_justification TEXT,
    UNIQUE(memory_class, resource_name, released_at)  -- One active hold per resource
);

CREATE INDEX idx_legal_holds_active ON legal_holds(memory_class, resource_name) WHERE released_at IS NULL;
```

## References
- LAW-035 (Retention), LAW-011/012 (Audit)
- [Retention Enforcement Runbook](../../operations/runbooks/retention-enforcement.md)
- `k8s/base/retention-cronjobs.yaml`