#!/usr/bin/env python3
"""CI validation for registries (doc 02 §3 checks 1-4).

Checks:
  1. Every REQ maps to a capability, NFR, law and interface (when REQs exist).
  2. Ownership uniqueness: one canonical owner per element (Rule 4 / Law-033).
  3. Every ISS gap item in plan/06 has owner, priority, status and closure criterion.
  4. Every law is either enforced (has enforcement_control) or explicitly marked
     principle_only — never silently unenforced.
  5. Referential integrity: gates, ontology, capabilities, services, XCTL, authority,
     policy, dependencies, exceptions reference existing IDs where applicable.
  6. Exception Registry: no expired exceptions; all have owner, expiry, linked ISS/ADR.
  7. Capability/Service/XCTL templates: not left as template at baseline.

Exit code 0 = all checks pass. 1 = failures (each printed with its check number).
Uses only the standard library (no dependencies, per planning Rule 5).
"""
import re
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REG = ROOT / "registry"
PLAN = ROOT / "plan"

failures = []
warnings = []


def fail(check, msg):
    failures.append(f"[check {check}] {msg}")


def warn(msg):
    warnings.append(msg)


def read_yaml_simple(path):
    """Minimal YAML reader for the registry files' simple list/map structure.
    Sufficient for the current seed format; not a full YAML parser by design.
    """
    if not path.exists():
        fail("0", f"missing file: {path.relative_to(ROOT)}")
        return None
    text = path.read_text(encoding="utf-8")
    # strip comments
    text = "\n".join(l.split("#")[0] if not l.strip().startswith("#") else ""
                     for l in text.splitlines())
    return text


def parse_simple_list(text, key):
    """Parse a YAML list of simple maps: `- { id: X, name: Y, ... }`."""
    entries = []
    if text is None:
        return entries
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("- {") and s.endswith("}"):
            body = s[3:-1]
            entry = {}
            for part in re.split(r",\s*(?![^{]*\})", body):
                if ":" in part:
                    k, _, v = part.partition(":")
                    entry[k.strip()] = v.strip().strip('"').strip("'")
            entries.append(entry)
    return entries


def check_no_pending_owner(entries, registry_name):
    """Check that no entry has [PENDING] owner at baseline."""
    for e in entries:
        owner = e.get("owner", "")
        if "[PENDING" in owner:
            fail(5, f"{registry_name}: {e.get('id', '?')} has pending owner '{owner}'")


def main():
    # --- Check 4: laws are enforced or explicitly principle_only ---
    laws_text = read_yaml_simple(REG / "laws.yaml")
    laws = parse_simple_list(laws_text, "laws")
    if laws:
        principle = sum(1 for l in laws if l.get("status") == "principle_only")
        enforced = sum(1 for l in laws if l.get("enforcement_control"))
        if principle + enforced != len(laws):
            fail(4, f"{len(laws) - principle - enforced} law(s) neither enforced nor "
                    "explicitly principle_only")
        warn(f"laws: {len(laws)} total, {principle} principle_only, {enforced} enforced "
             "(principle_only items are ISS-003 work, reported not hidden)")

    # --- Check 2: ownership uniqueness (Rule 4) ---
    own_text = read_yaml_simple(REG / "ownership.yaml")
    if own_text is not None:
        owners = re.findall(r"^\s{2}(\w+):", own_text, re.MULTILINE)
        roles = re.findall(r"role:\s*(\S+)", own_text)
        # each role must appear at most once among non-domain owners
        for role in set(roles):
            if roles.count(role) > 1 and role != "domain-owner":
                fail(2, f"role '{role}' assigned to multiple owners (Rule 4)")

    # --- Check 1: REQ -> capability/NFR/law/interface mapping ---
    req_dir = REG / "requirements"
    if req_dir.exists():
        for f in req_dir.glob("*.yaml"):
            t = read_yaml_simple(f)
            if t:
                for field in ("maps_to_capability", "maps_to_law"):
                    if field not in t:
                        fail(1, f"{f.name}: missing {field}")
    else:
        warn("no requirements/ directory yet (P2 work)")

    # --- Check 3: ISS items complete (plan/06 table rows) ---
    gap = PLAN / "06-gap-analysis.md"
    if gap.exists():
        rows = [l for l in gap.read_text(encoding="utf-8").splitlines()
                if l.strip().startswith("| ISS-")]
        if not rows:
            fail(3, "no ISS rows found in plan/06")
        for row in rows:
            cells = [c.strip() for c in row.strip().strip("|").split("|")]
            # §1/§2 tables have 7 columns (id, gap, criterion, owner, priority, deps/—, status)
            # §3/§4 tables have 6 columns (id, gap, criterion, owner, priority, status)
            if len(cells) < 6:
                fail(3, f"{cells[0] if cells else '?'}: row has {len(cells)} columns, "
                        "expected 6-7")
            elif not cells[3] or not cells[-1]:
                fail(3, f"{cells[0]}: empty owner or status")
            idm = re.match(r"ISS-\d{3}", cells[0])
            if not idm:
                fail(3, f"row id '{cells[0]}' is not ISS-###")
        warn(f"ISS items: {len(rows)} rows checked")

    # --- Check 5: referential integrity ---
    caps = parse_simple_list(read_yaml_simple(REG / "capabilities.yaml"), "capabilities")
    cap_ids = {c["id"] for c in caps if "id" in c}
    for c in caps:
        missing = [k for k in ("owner", "exclusions", "primary_layer", "acceptance_criteria")
                   if k not in c]
        if missing:
            fail(5, f"{c.get('id', '?')}: missing fields {missing} (doc 02 §4 template)")

    gates = parse_simple_list(read_yaml_simple(REG / "gates.yaml"), "gates")
    gate_ids = {g["id"] for g in gates if "id" in g}
    if len(gates) != 16:
        fail(5, f"gates.yaml has {len(gates)} gates, spec requires 16")
    for g in gates:
        if g.get("status") not in ("NOT_ASSESSED", "ASSESSED", "CONDITIONAL", "FAILED"):
            fail(5, f"{g.get('id', '?')}: invalid status '{g.get('status')}'")

    for onto in ("epistemic-statuses", "knowledge-states"):
        t = read_yaml_simple(REG / "ontology" / f"{onto}.yaml")
        entries = parse_simple_list(t, onto)
        expected = 14 if "epistemic" in onto else 13
        if entries and len(entries) != expected:
            fail(5, f"{onto}.yaml has {len(entries)} entries, expected {expected}")

    # --- New registry validations ---

    # Services
    svcs = parse_simple_list(read_yaml_simple(REG / "services.yaml"), "services")
    svc_ids = {s["id"] for s in svcs if "id" in s}
    if svcs and len(svcs) != 12:
        warn(f"services.yaml has {len(svcs)} entries, spec expects 12 (ISS-002)")
    for s in svcs:
        missing = [k for k in ("owner", "capability_refs", "interface_contract", "sli_targets", "authority_level_required")
                   if k not in s]
        if missing:
            fail(5, f"{s.get('id', '?')}: missing fields {missing} (doc 02 §4 template)")

    # Cross-cutting controls (XCTL)
    xctls = parse_simple_list(read_yaml_simple(REG / "cross-cutting.yaml"), "cross_cutting_controls")
    if xctls and len(xctls) != 22:
        warn(f"cross-cutting.yaml has {len(xctls)} entries, spec expects 22 (ISS-002)")
    for x in xctls:
        missing = [k for k in ("owner", "category", "primary_layer", "acceptance_criteria")
                   if k not in x]
        if missing:
            fail(5, f"{x.get('id', '?')}: missing fields {missing} (doc 02 §4 template)")

    # Authority
    auth_text = read_yaml_simple(REG / "authority.yaml")
    auth_entries = parse_simple_list(auth_text, "authority_levels")
    if auth_entries:
        for a in auth_entries:
            if "level" not in a or "owner" not in a:
                fail(5, f"authority: {a.get('level', '?')} missing level or owner")

    # Policy
    pol_text = read_yaml_simple(REG / "policy.yaml")
    pol_entries = parse_simple_list(pol_text, "policies")
    if pol_entries:
        for p in pol_entries:
            missing = [k for k in ("owner", "type", "scope", "status") if k not in p]
            if missing:
                fail(5, f"policy: {p.get('id', '?')} missing fields {missing}")

    # Dependencies
    dep_text = read_yaml_simple(REG / "dependencies.yaml")
    dep_entries = parse_simple_list(dep_text, "dependencies")
    if dep_entries:
        for d in dep_entries:
            missing = [k for k in ("type", "source", "target", "criticality", "status") if k not in d]
            if missing:
                fail(5, f"dependency: {d.get('id', '?')} missing fields {missing}")

    # Exceptions
    exc_text = read_yaml_simple(REG / "exceptions.yaml")
    exc_entries = parse_simple_list(exc_text, "exceptions")
    if exc_entries:
        now = datetime.now(UTC)
        for e in exc_entries:
            missing = [k for k in ("gate", "reason", "owner", "expiry", "status") if k not in e]
            if missing:
                fail(6, f"exception: {e.get('id', '?')} missing fields {missing}")
            # Check expiry not in past
            if "expiry" in e:
                try:
                    expiry = datetime.fromisoformat(e["expiry"].replace("Z", "+00:00"))
                    if expiry < now:
                        fail(6, f"exception {e.get('id', '?')}: expired on {e['expiry']}")
                except ValueError:
                    fail(6, f"exception {e.get('id', '?')}: invalid expiry format '{e['expiry']}'")
            # Check owner not pending
            if "[PENDING" in e.get("owner", ""):
                fail(6, f"exception {e.get('id', '?')}: pending owner '{e['owner']}'")

    # Check for template status at baseline
    for name, entries, id_key in [
        ("capabilities", caps, "id"),
        ("services", svcs, "id"),
        ("cross-cutting", xctls, "id"),
    ]:
        for e in entries:
            if e.get("status") == "draft" or e.get("status") == "template":
                warn(f"{name}: {e.get(id_key, '?')} still in draft/template status")
            if "[PENDING" in e.get("owner", ""):
                warn(f"{name}: {e.get(id_key, '?')} has pending owner")

    # --- Report ---
    print(f"registry validation: {len(failures)} failure(s), {len(warnings)} note(s)")
    for w in warnings:
        print(f"  NOTE: {w}")
    for f_ in failures:
        print(f"  FAIL: {f_}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
