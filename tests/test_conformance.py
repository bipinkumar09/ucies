"""Tests for the language-agnostic conformance checker.

Covers the bug fix (error aggregation per-file) and validates the core checks.
"""

import json
import sys
from pathlib import Path

# Add scripts/ to path so we can import check_conformance
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from check_conformance import (
    check_epistemic_status,
    check_evidence,
    check_gate,
    check_knowledge_state,
    check_memory_class,
    check_ownership,
    validate_json_dir,
)

# ---------------------------------------------------------------------------
# Epistemic status checks (LAW-003)
# ---------------------------------------------------------------------------


def test_valid_epistemic_status():
    item = {"id": "AIT-0001", "epistemic_status": "OBSERVED", "owner": "test"}
    errors = check_epistemic_status(item)
    assert errors == []


def test_invalid_epistemic_status():
    item = {"id": "AIT-0002", "epistemic_status": "INVALID", "owner": "test"}
    errors = check_epistemic_status(item)
    assert len(errors) == 1
    assert "Invalid epistemic_status" in errors[0]


def test_missing_epistemic_status():
    item = {"id": "AIT-0003", "owner": "test"}
    errors = check_epistemic_status(item)
    assert len(errors) == 1
    assert "Missing epistemic_status" in errors[0]


# ---------------------------------------------------------------------------
# Knowledge state checks (LAW-015)
# ---------------------------------------------------------------------------


def test_valid_knowledge_state():
    claim = {"id": "KNO-0001", "state": "NEWLY_ACQUIRED", "owner": "test"}
    errors = check_knowledge_state(claim)
    assert errors == []


def test_invalid_knowledge_state():
    claim = {"id": "KNO-0002", "state": "INVALID_STATE", "owner": "test"}
    errors = check_knowledge_state(claim)
    assert len(errors) == 1
    assert "Invalid knowledge state" in errors[0]


# ---------------------------------------------------------------------------
# Memory class checks (plan/09)
# ---------------------------------------------------------------------------


def test_valid_memory_class():
    record = {"id": "MEM-E-0001", "memory_class": "MEM-E", "owner": "test"}
    errors = check_memory_class(record)
    assert errors == []


def test_invalid_memory_class():
    record = {"id": "MEM-X-0001", "memory_class": "MEM-X", "owner": "test"}
    errors = check_memory_class(record)
    assert len(errors) == 1
    assert "Invalid memory_class" in errors[0]


# ---------------------------------------------------------------------------
# Gate checks (LAW-036)
# ---------------------------------------------------------------------------


def test_valid_gate():
    gate = {"id": "G1", "name": "Baseline", "status": "PASSED"}
    errors = check_gate(gate)
    assert errors == []


def test_invalid_gate_status():
    gate = {"id": "G2", "name": "Test", "status": "INVALID"}
    errors = check_gate(gate)
    assert len(errors) == 1
    assert "Invalid gate status" in errors[0]


# ---------------------------------------------------------------------------
# Evidence checks (LAW-006)
# ---------------------------------------------------------------------------


def test_valid_evidence():
    evidence = {
        "id": "EV-0001",
        "source": "Test source",
        "acquisition_method": "manual",
        "timestamp": "2026-12-05T10:00:00Z",
        "owner": "test",
    }
    errors = check_evidence(evidence)
    assert errors == []


def test_missing_evidence_source():
    evidence = {
        "id": "EV-0002",
        "source": "",
        "acquisition_method": "manual",
        "timestamp": "2026-12-05T10:00:00Z",
        "owner": "test",
    }
    errors = check_evidence(evidence)
    assert len(errors) == 1
    assert "source" in errors[0].lower()


# ---------------------------------------------------------------------------
# Ownership checks (LAW-002)
# ---------------------------------------------------------------------------


def test_valid_ownership():
    element = {"id": "test", "owner": "test-owner"}
    errors = check_ownership(element)
    assert errors == []


def test_missing_ownership():
    element = {"id": "test", "owner": ""}
    errors = check_ownership(element)
    assert len(errors) == 1
    assert "owner" in errors[0].lower()


# ---------------------------------------------------------------------------
# Bug fix: validate_json_dir error aggregation
# This test would FAIL without the bug fix (errors from file 1 were
# duplicated with file 2's prefix).
# ---------------------------------------------------------------------------


def test_validate_json_dir_error_aggregation(tmp_path):
    """Bug fix: errors from each file must be prefixed only with that file's name."""
    # Create two files with errors
    acquired_dir = tmp_path / "acquired"
    acquired_dir.mkdir()

    file1 = acquired_dir / "item-1.json"
    file1.write_text(
        json.dumps(
            {
                "id": "AIT-0001",
                "epistemic_status": "INVALID_1",
                "owner": "test",
            }
        )
    )

    file2 = acquired_dir / "item-2.json"
    file2.write_text(
        json.dumps(
            {
                "id": "AIT-0002",
                "epistemic_status": "INVALID_2",
                "owner": "test",
            }
        )
    )

    error_count, errors = validate_json_dir(tmp_path)

    # Should have 2 errors (one per file), not 4 (file1 errors duplicated for file2)
    assert error_count == 2

    # Each error should be prefixed with its own filename only
    item1_errors = [e for e in errors if e.startswith("item-1.json:")]
    item2_errors = [e for e in errors if e.startswith("item-2.json:")]

    assert len(item1_errors) == 1
    assert len(item2_errors) == 1
    assert "INVALID_1" in item1_errors[0]
    assert "INVALID_2" in item2_errors[0]


def test_validate_json_dir_mixed_valid_invalid(tmp_path):
    """Validate a directory with both valid and invalid files."""
    acquired_dir = tmp_path / "acquired"
    acquired_dir.mkdir()

    # Valid file
    valid_file = acquired_dir / "valid.json"
    valid_file.write_text(
        json.dumps(
            {
                "id": "AIT-0001",
                "epistemic_status": "OBSERVED",
                "source": "Test",
                "timestamp": "2026-12-05T10:00:00Z",
                "owner": "test",
            }
        )
    )

    # Invalid file
    invalid_file = acquired_dir / "invalid.json"
    invalid_file.write_text(
        json.dumps(
            {
                "id": "AIT-0002",
                "epistemic_status": "INVALID",
                "source": "Test",
                "timestamp": "2026-12-05T10:00:00Z",
                "owner": "test",
            }
        )
    )

    error_count, errors = validate_json_dir(tmp_path)

    # Should have 1 error (only the invalid file)
    assert error_count == 1
    assert "invalid.json" in errors[0]
    assert not any(e.startswith("valid.json:") for e in errors)


def test_validate_json_dir_empty_dir(tmp_path):
    """Empty directory should produce no errors."""
    empty_dir = tmp_path / "empty"
    empty_dir.mkdir()

    error_count, errors = validate_json_dir(empty_dir)
    assert error_count == 0
    assert errors == []
