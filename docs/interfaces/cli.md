# CLI Interface

Command-line interface for UCIES Ω∞ Constitutional Governance Framework.

## Installation

```bash
# From PyPI
pip install ucies-cli

# From source
pip install -e ./cli

# Docker
docker run --rm -it ucies/cli:latest --help
```

## Configuration

### Config File (`~/.ucies/config.yaml`)

```yaml
api:
  base_url: "https://api.ucies.example.com"
  timeout: 30

auth:
  identity: "user:A2:ucies:assessment:execute"
  # Or use environment variable UCIES_CALLER_IDENTITY

output:
  format: "table"  # table, json, yaml, text
  color: true

cache:
  enabled: true
  ttl: 300
```

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `UCIES_API_URL` | API base URL | `http://localhost:8000` |
| `UCIES_CALLER_IDENTITY` | Caller identity header | Required |
| `UCIES_OUTPUT_FORMAT` | Output format | `table` |
| `UCIES_CONFIG` | Config file path | `~/.ucies/config.yaml` |
| `UCIES_VERBOSE` | Verbose output | `false` |

---

## Commands

### Global Options

```bash
ucies [GLOBAL_OPTIONS] COMMAND [ARGS]...

Global Options:
  --api-url TEXT        API base URL
  --identity TEXT       Caller identity (X-Caller-Identity)
  --format [table|json|yaml|text]  Output format
  --config PATH         Config file path
  --verbose             Verbose output
  --help                Show help
  --version             Show version
```

---

### Assessment Commands

#### `ucies assess` - Run Assessment

```bash
ucies assess [OPTIONS] TARGET

Run constitutional assessment.

Options:
  --type [FULL|TARGETED|RAPID|DOMAIN|REMEDIATION]  Assessment type (default: FULL)
  --gate GATE_ID                                      Specific gates to run (repeatable)
  --target-type [knowledge|model|process|evidence]   Target type
  --target-id TEXT                                    Target identifier
  --metadata JSON                                     Additional metadata
  --wait / --no-wait                                  Wait for completion (default: true)
  --output FILE                                       Write result to file

Examples:
  # Full assessment on knowledge item
  ucies assess --type FULL knowledge:kn-abc123

  # Rapid assessment (critical gates only)
  ucies assess --type RAPID model:model-xyz

  # Targeted gates only
  ucies assess --gate G1 --gate G5 --gate G11 knowledge:kn-123

  # With custom metadata
  ucies assess --metadata '{"ticket": "JIRA-123"}' knowledge:kn-456
```

#### `ucies assess status` - Check Assessment Status

```bash
ucies assess status ASSESSMENT_ID

Check assessment status and results.

Options:
  --watch                    Watch for completion
  --interval SECONDS         Poll interval (default: 5)
```

#### `ucies assess list` - List Assessments

```bash
ucies assess list [OPTIONS]

List assessments with filters.

Options:
  --type [FULL|TARGETED|RAPID|DOMAIN|REMEDIATION]  Filter by type
  --status [PENDING|RUNNING|COMPLETED|FAILED]      Filter by status
  --from DATE                                        From date (YYYY-MM-DD)
  --to DATE                                          To date (YYYY-MM-DD)
  --limit INTEGER                                    Max results (default: 50)
```

#### `ucies assess report` - Get Assessment Report

```bash
ucies assess report ASSESSMENT_ID [OPTIONS]

Get assessment report.

Options:
  --format [json|markdown|html|yaml|text]  Report format (default: markdown)
  --output FILE                            Write to file
```

---

### Evidence Commands

#### `ucies evidence submit` - Submit Evidence

```bash
ucies evidence submit [OPTIONS] FILE

Submit evidence to MEM-E.

Options:
  --status [asserted|inferred|hypothesized|simulated|remembered|observed|measured|computed|derived|projected|extrapolated|interpolated|hallucinated|unknown]
  --domain TEXT                          Domain (required)
  --tags TEXT                            Comma-separated tags
  --derived-from EVIDENCE_ID             Parent evidence IDs (repeatable)
  --assumptions TEXT                     Assumptions (JSON array)
  --assessment-id TEXT                   Associated assessment
```

#### `ucies evidence get` - Get Evidence

```bash
ucies evidence get EVIDENCE_ID [OPTIONS]

Retrieve evidence by ID.

Options:
  --verify                    Verify integrity
  --output FILE               Write to file
```

#### `ucies evidence verify` - Verify Evidence

```bash
ucies evidence verify [OPTIONS]

Verify evidence integrity.

Options:
  --assessment-id TEXT        Verify all evidence for assessment
  --evidence-id TEXT          Verify specific evidence
  --all                       Verify all evidence in store
```

#### `ucies evidence list` - List Evidence

```bash
ucies evidence list [OPTIONS]

List evidence with filters.

Options:
  --domain TEXT               Filter by domain
  --status TEXT               Filter by epistemic status
  --assessment-id TEXT        Filter by assessment
  --from DATE                 From date
  --to DATE                   To date
  --limit INTEGER             Max results
```

---

### Knowledge Commands

#### `ucies knowledge create` - Create Knowledge

```bash
ucies knowledge create [OPTIONS]

Create new knowledge item (DRAFT state).

Options:
  --title TEXT                Title (required)
  --content TEXT              Content (required)
  --domain TEXT               Domain (required)
  --scope TEXT                Scope (required)
  --epistemic-status TEXT     Epistemic status (required)
  --evidence-ids TEXT         Evidence IDs (comma-separated)
  --canonical-key TEXT        Canonical key for uniqueness
```

#### `ucies knowledge transition` - Transition State

```bash
ucies knowledge transition KNOWLEDGE_ID NEW_STATE [OPTIONS]

Transition knowledge state.

Options:
  --rationale TEXT            Reason for transition
  --supersedes KNOWLEDGE_ID   Supersession link
```

Valid transitions: DRAFT→PROPOSED, PROPOSED→VALIDATING, VALIDATING→VALIDATED|QUARANTINED, VALIDATED→PUBLISHED|SUPERSEDED, PUBLISHED→SUPERSEDED|DEPRECATED|RETRACTED, etc.

#### `ucies knowledge get` - Get Knowledge

```bash
ucies knowledge get KNOWLEDGE_ID [OPTIONS]

Retrieve knowledge item.

Options:
  --lineage                   Show full provenance lineage
  --output FILE               Write to file
```

#### `ucies knowledge query` - Query Knowledge

```bash
ucies knowledge query [OPTIONS]

Query knowledge items.

Options:
  --state [DRAFT|PROPOSED|VALIDATING|VALIDATED|PUBLISHED|SUPERSEDED|DEPRECATED|RETRACTED|QUARANTINED|ARCHIVED|EXTERNAL|INTERNAL|SYNTHETIC]
  --domain TEXT
  --scope TEXT
  --canonical-key TEXT
  --limit INTEGER
```

---

### Gate Commands

#### `ucies gate evaluate` - Evaluate Single Gate

```bash
ucies gate evaluate GATE_ID [OPTIONS]

Evaluate a single gate.

Options:
  --assessment-id TEXT        Assessment context
  --evidence-ids TEXT         Evidence IDs (comma-separated)
```

#### `ucies gate list` - List Gates

```bash
ucies gate list

List all 16 CACA gates with law mappings.
```

---

### Review Commands

#### `ucies review create` - Create Review

```bash
ucies review create [OPTIONS]

Create review for assessment.

Options:
  --assessment-id TEXT        Assessment ID (required)
  --priority [CONSTITUTIONAL|HIGH|STANDARD]  Priority (default: STANDARD)
```

#### `ucies review decide` - Record Decision

```bash
ucies review decide REVIEW_ID DECISION [OPTIONS]

Record review decision.

Options:
  --rationale TEXT            Decision rationale (required)
  --condition JSON            Condition (repeatable, for CONDITIONAL_PASS)
  --waiver JSON               Waiver (repeatable)
```

Decisions: APPROVE, CONDITIONAL_PASS, REJECT, ESCALATE

#### `ucies review examine` - Examine Evidence

```bash
ucies review examine REVIEW_ID [OPTIONS]

Examine evidence for review.

Options:
  --output FILE               Write evidence package to file
```

#### `ucies review list` - List Reviews

```bash
ucies review list [OPTIONS]

List reviews.

Options:
  --status [PENDING_ASSIGNMENT|PENDING|UNDER_REVIEW|ESCALATED|COMPLETED]
  --priority [CONSTITUTIONAL|HIGH|STANDARD]
  --reviewer TEXT             Filter by reviewer
```

---

### Remediation Commands

#### `ucies remediation plan` - Generate Plan

```bash
ucies remediation plan ASSESSMENT_ID [OPTIONS]

Generate remediation plan for failed assessment.

Options:
  --failed-gates TEXT         Comma-separated failed gates
```

#### `ucies remediation execute` - Execute Action

```bash
ucies remediation execute PLAN_ID ACTION_ID [OPTIONS]

Execute remediation action.

Options:
  --evidence-ids TEXT         Result evidence IDs (comma-separated)
```

#### `ucies remediation verify` - Verify Plan

```bash
ucies remediation verify PLAN_ID

Verify remediation plan completion.
```

#### `ucies remediation list` - List Plans

```bash
ucies remediation list [OPTIONS]

List remediation plans.

Options:
  --status [DRAFT|PENDING_APPROVAL|APPROVED|IN_PROGRESS|VERIFIED|FAILED|CLOSED]
```

---

### Constitutional Halt Commands

#### `ucies halt status` - Check Halt Status

```bash
ucies halt status

Check constitutional halt status.
```

#### `ucies halt lift` - Lift Halt

```bash
ucies halt lift [OPTIONS]

Lift constitutional halt (A5+ required).

Options:
  --assessment-id TEXT        Assessment that triggered halt
  --reason TEXT               Reason for lifting
  --review-id TEXT            Review ID that authorized lift
```

---

### Domain Commands

#### `ucies domain sync` - Sync Domain

```bash
ucies domain sync DOMAIN [OPTIONS]

Sync external domain knowledge.

Options:
  --source TEXT               Source URI
  --concept TEXT              Specific concept to sync
```

#### `ucies domain import` - Import to Knowledge

```bash
ucies domain import DOMAIN_ID [OPTIONS]

Import domain knowledge to MEM-K (requires G8/G9 validation).

Options:
  --concept TEXT              Concept to import
```

---

### Health Commands

#### `ucies health` - Health Check

```bash
ucies health [OPTIONS]

Check system health.

Options:
  --live                      Liveness probe
  --ready                     Readiness probe
  --detailed                  Detailed health info
```

---

### Config Commands

#### `ucies config show` - Show Config

```bash
ucies config show

Show current configuration.
```

#### `ucies config set` - Set Config

```bash
ucies config set KEY VALUE

Set configuration value.
```

---

## Examples

### Complete Assessment Workflow

```bash
# 1. Submit evidence
ucies evidence submit data.csv --status measured --domain ml --tags "training,validation" --assessment-id asm-123

# 2. Run rapid assessment
ucies assess --type RAPID model:model-v1

# 3. Check status
ucies assess status asm-abc123 --watch

# 4. Get report
ucies assess report asm-abc123 --format markdown --output report.md

# 5. If failed, create remediation
ucies remediation plan asm-abc123 --failed-gates G5,G11

# 6. Execute remediation
ucies remediation execute rem-xyz act-1 --evidence-ids ev-new1,ev-new2

# 7. Verify
ucies remediation verify rem-xyz
```

### Review Workflow

```bash
# 1. Create review (auto-triggered on failure, or manual)
ucies review create --assessment-id asm-abc123 --priority CONSTITUTIONAL

# 2. Examine evidence
ucies review examine rev-xyz789 --output evidence.json

# 3. Record decision
ucies review decide rev-xyz789 CONDITIONAL_PASS \
  --rationale "Fix epistemic status propagation" \
  --condition '{"description": "Fix G5 propagation", "gate_id": "G5", "method": "GATE_RE_EVALUATION"}'
```

### Knowledge Management

```bash
# 1. Create draft
ucies knowledge create \
  --title "Cooling Threshold" \
  --content "Temp must not exceed 25C" \
  --domain infrastructure \
  --scope ucies:datacenter:cooling \
  --epistemic-status measured \
  --evidence-ids ev-1,ev-2 \
  --canonical-key ucies:cooling:threshold

# 2. Submit for validation
ucies knowledge transition kn-abc123 PROPOSED --rationale "Ready for validation"

# 3. After gates pass, publish
ucies knowledge transition kn-abc123 PUBLISHED --rationale "A4 approval granted"
```

---

## Output Formats

### Table (Default)
```
┌──────────────┬──────────────┬────────┬────────────┐
│ Gate         │ Name         │ Passed │ Duration   │
├──────────────┼──────────────┼────────┼────────────┤
│ G1           │ Provenance   │ ✅     │ 150ms      │
│ G5           │ Epistemic    │ ❌     │ 320ms      │
└──────────────┴──────────────┴────────┴────────────┘
```

### JSON
```json
{
  "gate_results": {
    "G1": {"passed": true, "duration_ms": 150},
    "G5": {"passed": false, "duration_ms": 320}
  }
}
```

### YAML
```yaml
gate_results:
  G1:
    passed: true
    duration_ms: 150
  G5:
    passed: false
    duration_ms: 320
```

### Text
```
G1  Provenance Chain              ✅  150ms
G5  Epistemic Integrity           ❌  320ms  EPISTEMIC_VIOLATION
```

---

## Exit Codes

| Code | Meaning |
|------|---------|
| 0 | Success |
| 1 | General error |
| 2 | Invalid arguments |
| 3 | Authentication failed |
| 4 | Authorization failed |
| 5 | Constitutional halt active |
| 6 | Assessment failed |
| 7 | Validation error |
| 8 | Not found |
| 9 | Timeout |

---

## Shell Completion

```bash
# Bash
eval "$(_UCIES_COMPLETE=bash_source ucies)"

# Zsh
eval "$(_UCIES_COMPLETE=zsh_source ucies)"

# Fish
eval (env _UCIES_COMPLETE=fish_source ucies)
```
