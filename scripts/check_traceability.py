#!/usr/bin/env python3
"""REQ→Test traceability checker.

P4-15: Verify every law with an enforcement_control (EC-XXX) has at least
one test that references it. Laws with no enforcement_controls (principle_only)
are reported separately but not required to have tests.

Exit code: 0 if all enforceable laws have test coverage, 1 if gaps found.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path


def parse_laws(registry_dir: Path) -> tuple[list[tuple[str, str | None]], list[str]]:
    """Parse laws from registry/laws.yaml (flow-style, not full YAML).

    Returns (enforceable_laws, principle_only_laws) where each enforceable
    law is (law_id, ec_id).
    """
    laws_file = registry_dir / "laws.yaml"
    if not laws_file.exists():
        print(f"ERROR: {laws_file} not found")
        sys.exit(1)

    text = laws_file.read_text()

    # Match all laws: - { id: LAW-XXX, ... }
    all_laws = re.findall(r"- \{ id: (LAW-\d+)", text)

    # Match enforceable ones (have enforcement_control: EC-XXX)
    enforceable_entries = re.findall(
        r"- \{ id: (LAW-\d+).*?enforcement_control: (EC-\d+)",
        text,
    )
    enforceable_ids = {e[0] for e in enforceable_entries}

    enforceable = [(law_id, ec_id) for law_id, ec_id in enforceable_entries]
    principle_only = [law for law in all_laws if law not in enforceable_ids]

    return enforceable, principle_only


def find_test_references(test_dir: Path) -> tuple[set[str], set[str]]:
    """Scan test files for LAW-XXX, EC-XXX, and function names like test_*law_024*.

    Returns (set of law IDs, set of EC IDs) found in tests.
    """
    law_pattern = re.compile(r"LAW-\d{3}")
    ec_pattern = re.compile(r"EC-\d{3,4}")
    # Also match function names like test_enforce_law_024_accountability
    func_pattern = re.compile(r"def test_.*law_(\d{3})")
    # And class names like TestLaw024
    class_pattern = re.compile(r"TestLaw(\d{3})")

    found_laws: set[str] = set()
    found_ecs: set[str] = set()

    for test_file in test_dir.rglob("*.py"):
        try:
            text = test_file.read_text()
            found_laws.update(law_pattern.findall(text))
            found_ecs.update(ec_pattern.findall(text))

            # Extract from function names
            for match in func_pattern.finditer(text):
                num = match.group(1)
                found_laws.add(f"LAW-{num}")

            # Extract from class names
            for match in class_pattern.finditer(text):
                num = match.group(1)
                found_laws.add(f"LAW-{num}")

        except Exception:
            continue

    return found_laws, found_ecs


def check_traceability(registry_dir: Path, test_dir: Path) -> int:
    """Check that every enforceable law has test coverage.

    Returns exit code: 0 = all covered, 1 = gaps found.
    """
    enforceable, principle_only = parse_laws(registry_dir)
    found_laws, found_ecs = find_test_references(test_dir)

    total_enforceable = len(enforceable)
    total_principle = len(principle_only)

    print(f"Laws: {total_enforceable + total_principle} total "
          f"({total_enforceable} enforceable, {total_principle} principle_only)")
    print(f"Test coverage: ", end="")

    gaps = []
    covered = []

    for law_id, ec_id in enforceable:
        law_covered = law_id in found_laws
        ec_covered = ec_id in found_ecs if ec_id else False

        if law_covered or ec_covered:
            covered.append((law_id, law_covered, ec_covered))
        else:
            gaps.append((law_id, ec_id))

    print(f"{len(covered)}/{total_enforceable} enforceable laws covered")
    print(f"Principle-only laws (no test required): {total_principle}")
    print()

    if gaps:
        print(f"⚠️  GAPS: {len(gaps)} enforceable laws without test coverage:")
        for law_id, ec_id in gaps:
            print(f"  - {law_id}: {ec_id}")
        print()
        return 1
    else:
        print("✅ All enforceable laws have test coverage")
        return 0


def main() -> int:
    """Main entry point."""
    root = Path(__file__).parent.parent
    registry_dir = root / "registry"
    test_dir = root / "tests"

    if not test_dir.exists():
        print(f"ERROR: {test_dir} not found")
        return 1

    return check_traceability(registry_dir, test_dir)


if __name__ == "__main__":
    sys.exit(main())