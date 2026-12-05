# UCIES Language-Agnostic Conformance

Any implementation of UCIES in **any programming language** must enforce the same rules. The rules are defined in:

1. **JSON Schemas** (`contracts/`) — machine-readable data contracts
2. **Pseudocode invariants** (`contracts/CONFORMANCE.md`) — language-independent enforcement logic
3. **Conformance checker** (`scripts/check_conformance.py`) — validates any implementation's output

## Validating an implementation

To verify that your UCIES implementation (in any language) conforms to the rules:

1. Export data as JSON files in the structure expected by the conformance checker:
   ```
   my-implementation-data/
   ├── acquired-items/
   │   ├── item-001.json
   │   └── item-002.json
   ├── knowledge/
   │   ├── claim-001.json
   │   └── claim-002.json
   ├── memory/
   │   ├── record-001.json
   │   └── record-002.json
   └── gates.json
   ```

2. Run the conformance checker:
   ```bash
   python3 scripts/check_conformance.py my-implementation-data/
   ```

3. If the checker exits with code 0, your implementation conforms. If it exits with code 1, fix the reported errors.

## JSON Schema validation (optional)

For stronger validation, use any JSON Schema validator (e.g., `jsonschema` for Python, `ajv` for JavaScript, `gojsonschema` for Go) against the schemas in `contracts/`:

- `contracts/ontology/epistemic-status.schema.json` — validates acquired items
- `contracts/ontology/knowledge-state.schema.json` — validates knowledge claims
- `contracts/memory-class.schema.json` — validates memory records
- `contracts/gates.schema.json` — validates CACA gate structure

Example with `ajv` (Node.js):
```javascript
const Ajv = require("ajv");
const schema = require("./contracts/ontology/epistemic-status.schema.json");
const ajv = new Ajv();
const validate = ajv.compile(schema);
const valid = validate(myData);
if (!valid) console.error(validate.errors);
```

## Implementing the rules

Any implementation must enforce these invariants:

### 1. Epistemic status (LAW-003)
Every acquired item must have an `epistemic_status` from the 14 valid values. Reject items without a valid status.

### 2. Knowledge state machine (LAW-015)
Knowledge claims follow a 12-state FSM. Reject transitions not in the `legal_transitions` map.

### 3. Memory class separation (LAW-034)
7 memory classes. No cross-class joins allowed. Access only through governed interfaces.

### 4. CACA gates (LAW-036)
16 gates must be PASSED before a capability can operate. Reject operations without a passed gate.

### 5. Evidence integrity (LAW-006)
Every evidence record must have non-empty source, acquisition_method, and timestamp.

### 6. Ownership (LAW-002)
Every element must have exactly one canonical owner.

### 7. Retention (plan/11)
Working memory (MEM-W): session-scoped. All other classes: retain indefinitely.

## Example implementations

### Rust

```rust
use serde::{Deserialize, Serialize};

#[derive(Debug, Deserialize, Serialize)]
struct AcquiredItem {
    id: String,
    epistemic_status: String,
    source: String,
    timestamp: String,
    owner: String,
}

const VALID_STATUSES: &[&str] = &[
    "OBSERVED", "REPORTED", "RECORDED", "INFERRED", "HYPOTHESISED", "ASSUMED",
    "SIMULATED", "EXPERIMENTALLY_VALIDATED", "INDEPENDENTLY_VERIFIED",
    "DISPUTED", "UNKNOWN", "INACCESSIBLE", "UNOBSERVABLE", "INAPPLICABLE"
];

fn validate_item(item: &AcquiredItem) -> Result<(), String> {
    if !VALID_STATUSES.contains(&item.epistemic_status.as_str()) {
        return Err(format!("Invalid epistemic_status: {}", item.epistemic_status));
    }
    if item.source.is_empty() {
        return Err("Missing source".to_string());
    }
    if item.owner.is_empty() {
        return Err("Missing owner".to_string());
    }
    Ok(())
}
```

### Go

```go
package ucies

import "fmt"

type AcquiredItem struct {
    ID              string `json:"id"`
    EpistemicStatus string `json:"epistemic_status"`
    Source          string `json:"source"`
    Timestamp       string `json:"timestamp"`
    Owner           string `json:"owner"`
}

var ValidStatuses = map[string]bool{
    "OBSERVED": true, "REPORTED": true, "RECORDED": true, "INFERRED": true,
    "HYPOTHESISED": true, "ASSUMED": true, "SIMULATED": true,
    "EXPERIMENTALLY_VALIDATED": true, "INDEPENDENTLY_VERIFIED": true,
    "DISPUTED": true, "UNKNOWN": true, "INACCESSIBLE": true,
    "UNOBSERVABLE": true, "INAPPLICABLE": true,
}

func ValidateItem(item AcquiredItem) error {
    if !ValidStatuses[item.EpistemicStatus] {
        return fmt.Errorf("invalid epistemic_status: %s", item.EpistemicStatus)
    }
    if item.Source == "" {
        return fmt.Errorf("missing source")
    }
    if item.Owner == "" {
        return fmt.Errorf("missing owner")
    }
    return nil
}
```

### Java

```java
import java.util.Set;

public class UCIESValidator {
    private static final Set<String> VALID_STATUSES = Set.of(
        "OBSERVED", "REPORTED", "RECORDED", "INFERRED", "HYPOTHESISED", "ASSUMED",
        "SIMULATED", "EXPERIMENTALLY_VALIDATED", "INDEPENDENTLY_VERIFIED",
        "DISPUTED", "UNKNOWN", "INACCESSIBLE", "UNOBSERVABLE", "INAPPLICABLE"
    );

    public static void validateItem(AcquiredItem item) throws ValidationException {
        if (!VALID_STATUSES.contains(item.getEpistemicStatus())) {
            throw new ValidationException("Invalid epistemic_status: " + item.getEpistemicStatus());
        }
        if (item.getSource() == null || item.getSource().isEmpty()) {
            throw new ValidationException("Missing source");
        }
        if (item.getOwner() == null || item.getOwner().isEmpty()) {
            throw new ValidationException("Missing owner");
        }
    }
}
```

The same rules apply to every language. Use the JSON Schemas and conformance checker to verify your implementation.
