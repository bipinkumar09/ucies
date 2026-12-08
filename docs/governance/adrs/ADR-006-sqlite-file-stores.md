# ADR-006: SQLite File-Backed Stores per Memory Class

**Status**: Accepted
**Date**: 2025-04-15
**Deciders**: A6 Governance Board
**Consulted**: A4 Lead Reviewers, A5 Constitutional Officers, Storage Team

## Context

UCIES requires seven distinct memory classes (MEM-W/E/K/M/D/P/U) with different:
- Retention periods (session → permanent)
- Encryption requirements
- Access patterns (append-only vs. read-heavy)
- Compliance obligations

Options considered:
1. **Single PostgreSQL** with table partitioning
2. **Multiple SQLite files** (one per memory class)
3. **Distributed database** (Cassandra, CockroachDB)
4. **Object store** (S3) with metadata DB

## Decision

Use **separate SQLite files** for each memory class, stored on persistent volumes.

### Rationale

| Factor | SQLite Files | PostgreSQL | Distributed DB | Object Store |
|--------|-------------|------------|----------------|--------------|
| **Append-only semantics** | Native (WAL mode) | Requires triggers | Complex | Not native |
| **Per-class encryption** | Independent keys | Column-level (complex) | Complex | Per-object |
| **Retention enforcement** | File-level TTL | Row-level policies | Complex | Lifecycle policies |
| **Operational simplicity** | High (file ops) | Medium (DBA) | Low (cluster) | Medium |
| **Portability** | Single file | Dump/restore | Complex | API-dependent |
| **Constitutional audit** | File hash chain | Log mining | Complex | Manifest-based |
| **Cost** | Near zero | Medium | High | Medium |

### Key Design Points

1. **WAL Mode**: All databases use `PRAGMA journal_mode=WAL` for concurrent readers
2. **Encryption**: SQLCipher (AES-256-GCM) with per-class keys from KMS
3. **Append-only**: `PRAGMA user_version` tracks schema; inserts only, no updates/deletes
4. **Integrity**: Merkle tree over row hashes, root stored in MEM-D
5. **Backup**: File-level snapshot + WAL checkpoint

## Consequences

### Positive
- **Complete isolation**: Failure in one class doesn't affect others
- **Independent encryption**: Compromise of one key ≠ all data
- **Simple retention**: Delete/move files by age
- **Auditability**: File hash = complete state proof
- **Portability**: Copy files for forensics, migration, backup
- **Zero dependencies**: No database server to manage

### Negative
- **No cross-class transactions**: Intentional (constitutional separation)
- **Manual scaling**: Vertical only (larger PVC)
- **No built-in replication**: Handled at volume/PV level
- **Schema migrations**: Per-file, coordinated

### Neutral
- **Connection pooling**: Per-class pool (7 pools max)
- **Query complexity**: Simple by design (constitutional requirement)

## Implementation

```python
# src/ucies/storage/manager.py
class MemoryClassStore:
    def __init__(self, memory_class: MemoryClass, path: Path, encryption_key: bytes):
        self.db = connect_encrypted(path, encryption_key)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA foreign_keys=ON")
        self._init_schema()
    
    def append(self, record: EvidenceRecord) -> str:
        # Insert only, return content-addressable hash
        ...
    
    def verify_integrity(self) -> IntegrityReport:
        # Merkle root verification
        ...
```

### Kubernetes
- 7 PVCs (one per class)
- Retention via CronJob + file age
- Encryption keys from SealedSecrets/Vault

## References
- [Memory Classes Architecture](../../architecture/memory-classes.md)
- [Retention Enforcement Runbook](../../operations/runbooks/retention-enforcement.md)
- LAW-035 (Retention), LAW-031/032 (Encryption)