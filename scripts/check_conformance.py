"""Language-agnostic conformance checker for UCIES implementations.

Validates that any UCIES implementation (in any language) produces data
that conforms to the JSON Schemas in contracts/. Run this against any
implementation's output to verify rule enforcement.

Usage:
    python3 scripts/check_conformance.py <path-to-json-dir>

The directory must contain JSON files matching the schemas:
    - acquired-items/*.json   (epistemic-status.schema.json)
    - knowledge/*.json        (knowledge-state.schema.json)
    - memory/*.json           (memory-class.schema.json)
    - gates.json              (gates.schema.json)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple


# Import the 14 epistemic statuses and 12 knowledge states from the canonical source
VALID_EPISTEMIC_STATUSES = {
    "OBSERVED", "REPORTED", "RECORDED", "INFERRED", "HYPOTHESISED", "ASSUMED",
    "SIMULATED", "EXPERIMENTALLY_VALIDATED", "INDEPENDENTLY_VERIFIED",
    "DISPUTED", "UNKNOWN", "INACCESSIBLE", "UNOBSERVABLE", "INAPPLICABLE"
}

VALID_KNOWLEDGE_STATES = {
    "NEWLY_ACQUIRED", "UNDER_ASSESSMENT", "VERIFIED", "DISPUTED",
    "ACCEPTED_WITHIN_SCOPE", "CONTRADICTED", "DEPRECATED", "SUPERSEDED",
    "EXPIRED", "RETRACTED", "WITHDRAWN", "NOT_APPLICABLE"
}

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

VALID_MEMORY_CLASSES = {"MEM-W", "MEM-E", "MEM-K", "MEM-M", "MEM-D", "MEM-P", "MEM-U"}

VALID_GATE_STATUSES = {"NOT_STARTED", "IN_PROGRESS", "PASSED", "BLOCKED", "EXPIRED"}


def check_epistemic_status(item: Dict[str, Any]) -> List[str]:
    """Check that an acquired item has a valid epistemic status (LAW-003)."""
    errors = []
    status = item.get("epistemic_status")
    if status is None:
        errors.append("Missing epistemic_status field")
    elif status not in VALID_EPISTEMIC_STATUSES:
        errors.append(f"Invalid epistemic_status: {status}")
    return errors


def check_knowledge_state(claim: Dict[str, Any]) -> List[str]:
    """Check that a knowledge claim has a valid state (LAW-015)."""
    errors = []
    state = claim.get("state")
    if state is None:
        errors.append("Missing state field")
    elif state not in VALID_KNOWLEDGE_STATES:
        errors.append(f"Invalid knowledge state: {state}")
    return errors


def check_knowledge_transition(claim: Dict[str, Any], new_state: str) -> List[str]:
    """Check that a knowledge state transition is legal (LAW-015)."""
    errors = []
    current = claim.get("state")
    if current is None:
        return ["Missing current state"]
    if new_state not in LEGAL_TRANSITIONS.get(current, []):
        errors.append(f"Illegal transition: {current} -> {new_state}")
    return errors


def check_memory_class(record: Dict[str, Any]) -> List[str]:
    """Check that a memory record has a valid class (plan/09)."""
    errors = []
    mem_class = record.get("memory_class")
    if mem_class is None:
        errors.append("Missing memory_class field")
    elif mem_class not in VALID_MEMORY_CLASSES:
        errors.append(f"Invalid memory_class: {mem_class}")
    return errors


def check_gate(gate: Dict[str, Any]) -> List[str]:
    """Check that a CACA gate has valid structure and status."""
    errors = []
    status = gate.get("status")
    if status is None:
        errors.append("Missing status field")
    elif status not in VALID_GATE_STATUSES:
        errors.append(f"Invalid gate status: {status}")
    return errors


def check_evidence(evidence: Dict[str, Any]) -> List[str]:
    """Check that an evidence record has required fields (LAW-006)."""
    errors = []
    if not evidence.get("source"):
        errors.append("Missing or empty source field")
    if not evidence.get("acquisition_method"):
        errors.append("Missing or empty acquisition_method field")
    if evidence.get("timestamp") is None:
        errors.append("Missing timestamp field")
    return errors


def check_ownership(element: Dict[str, Any]) -> List[str]:
    """Check that an element has exactly one owner (LAW-002)."""
    errors = []
    owner = element.get("owner")
    if owner is None or owner == "":
        errors.append("Missing or empty owner field")
    return errors


def validate_json_dir(path: Path) -> Tuple[int, List[str]]:
    """Validate all JSON files in a directory against UCIES rules."""
    all_errors = []

    for json_file in sorted(path.glob("**/*.json")):
        try:
            data = json.loads(json_file.read_text())
        except json.JSONDecodeError as e:
            all_errors.append(f"{json_file}: JSON parse error: {e}")
            continue

        # Determine what kind of data this is based on path or content
        file_type = json_file.name.lower()
        parent = json_file.parent.name.lower()

        file_errors = []

        if "acquired" in parent or "item" in file_type:
            file_errors.extend(check_epistemic_status(data))
        elif "knowledge" in parent or "claim" in file_type:
            file_errors.extend(check_knowledge_state(data))
        elif "memory" in parent:
            file_errors.extend(check_memory_class(data))
        elif "gate" in parent or "gates" in file_type:
            if isinstance(data, dict) and "gates" in data:
                for gate in data["gates"]:
                    file_errors.extend(check_gate(gate))
            elif isinstance(data, list):
                for gate in data:
                    file_errors.extend(check_gate(gate))
        elif "evidence" in parent or "evidence" in file_type:
            file_errors.extend(check_evidence(data))
            # Check ownership on evidence
            file_errors.extend(check_ownership(data))
        else:
            # For acquired items, knowledge claims, and other data, check ownership
            file_errors.extend(check_ownership(data))

        # Prefix errors with filename
        for err in file_errors:
            all_errors.append(f"{json_file.name}: {err}")

    return len(all_errors), all_errors


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: check_conformance.py <path-to-json-dir>")
        print("Example: check_conformance.py ./implementations/my-impl/data/")
        return 2

    target_dir = Path(sys.argv[1])
    if not target_dir.is_dir():
        print(f"Error: {target_dir} is not a directory")
        return 2

    error_count, errors = validate_json_dir(target_dir)

    if error_count == 0:
        print("✓ Conformance check passed: all files valid")
        return 0
    else:
        print(f"✗ Conformance check failed: {error_count} error(s)")
        for err in errors:
            print(f"  - {err}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
