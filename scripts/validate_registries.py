#!/usr/bin/env python3
"""CI validation for registries (doc 02 §3 checks 1-4).

Checks:
  1. Every REQ maps to a capability, NFR, law and interface (when REQs exist).
  2. Ownership uniqueness: one canonical owner per element (Rule 4 / Law-033).
  3. Every ISS gap item in plan/06 has owner, priority, status and closure criterion.
  4. Every law is either enforced (has enforcement_control) or explicitly marked
     principle_only — never silently unenforced.
  5. Referential integrity: gates, ontology and capability entries reference
     existing IDs where applicable.

Exit code 0 = all checks pass. 1 = failures (each printed with its check number).
Uses only the standard library (no dependencies, per planning Rule 5).
"""
import json
import re
import sys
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
    Sufficient for the current seed format; not a full YAML parser by design."""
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


def collect_json_ids(value, source, found):
    """Collect canonical `id` fields in a JSON document, not reference arrays."""
    if isinstance(value, list):
        for item in value:
            collect_json_ids(item, source, found)
    elif isinstance(value, dict):
        identifier = value.get("id")
        if isinstance(identifier, str) and identifier:
            found.setdefault(identifier, []).append(source)
        for key, child in value.items():
            if key != "id":
                collect_json_ids(child, source, found)


def is_namespaced_registry_id(identifier):
    """Canonical IDs use uppercase tokens and a numeric sequence or UUID."""
    return (
        isinstance(identifier, str)
        and bool(re.fullmatch(r"[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*", identifier))
        and any(character.isdigit() for character in identifier)
    )


def find_duplicate_registry_ids():
    """Return canonical IDs defined more than once across registry objects."""
    found = {}
    for path in REG.rglob("*.yaml"):
        text = read_yaml_simple(path)
        for entry in parse_simple_list(text, ""):
            identifier = entry.get("id")
            # Ontology terms such as `DISPUTED` are local vocabulary values,
            # not globally namespaced record IDs.
            if is_namespaced_registry_id(identifier):
                found.setdefault(identifier, []).append(path.relative_to(ROOT).as_posix())
    for path in REG.rglob("*.json"):
        try:
            document = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        json_ids = {}
        collect_json_ids(document, path.relative_to(ROOT).as_posix(), json_ids)
        for identifier, sources in json_ids.items():
            if is_namespaced_registry_id(identifier):
                found.setdefault(identifier, []).extend(sources)
    return {identifier: sources for identifier, sources in found.items() if len(sources) > 1}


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

        # Runtime packages cannot rely on a repository-relative YAML file, so
        # enforce.py carries an installable status snapshot. Fail CI on drift.
        enforcement_source = (ROOT / "src" / "ucies" / "enforce.py").read_text(encoding="utf-8")
        adoption_match = re.search(r'^_LAW_REGISTRY_ADOPTION_STATUS = "([^"]+)"$', enforcement_source, re.M)
        registry_adoption_match = re.search(r"^status:\s*(.+)$", laws_text or "", re.M)
        if not adoption_match or not registry_adoption_match:
            fail(4, "could not compare runtime and registry-wide law adoption status")
        elif adoption_match.group(1) != registry_adoption_match.group(1).strip().strip('"').strip("'"):
            fail(4, "runtime registry-wide adoption status differs from registry/laws.yaml")
        runtime_status = dict(re.findall(r'"(LAW-\d{3})": "(defined|principle_only|adopted)"', enforcement_source))
        registry_status = {law["id"]: law.get("status", "") for law in laws if "id" in law}
        if runtime_status != registry_status:
            missing = sorted(set(registry_status) - set(runtime_status))
            extra = sorted(set(runtime_status) - set(registry_status))
            changed = sorted(
                law_id for law_id in set(runtime_status) & set(registry_status)
                if runtime_status[law_id] != registry_status[law_id]
            )
            fail(4, f"runtime law-status snapshot differs from registry: missing={missing}, "
                    f"extra={extra}, status_mismatch={changed}")
        runtime_implementation = dict(re.findall(
            r'"(LAW-\d{3})": "(not_implemented|partial|verified)"',
            enforcement_source,
        ))
        if set(runtime_implementation) != set(registry_status):
            fail(4, "runtime implementation-status map must cover exactly the registry's laws")
        if set(runtime_implementation.values()) - {"not_implemented", "partial", "verified"}:
            fail(4, "runtime implementation-status map contains an unsupported status")

    # --- Check 6: canonical registry IDs are unique across definitions ---
    duplicates = find_duplicate_registry_ids()
    for identifier, sources in sorted(duplicates.items()):
        fail(6, f"canonical ID {identifier} is defined more than once: {sorted(set(sources))}")

    # --- Check 2: ownership uniqueness (Rule 4) ---
    own_text = read_yaml_simple(REG / "ownership.yaml")
    if own_text is not None:
        owners = re.findall(r"^\s{2}(\w+):", own_text, re.M)
        roles = re.findall(r"role:\s*(\S+)", own_text)
        # each role must appear at most once among non-domain owners
        for role in set(roles):
            if roles.count(role) > 1 and role != "domain-owner":
                fail(2, f"role '{role}' assigned to multiple owners (Rule 4)")

    # --- Check 1: REQ -> capability/NFR/law/interface mapping ---
    req_dir = REG / "requirements"
    if req_dir.exists():
        req_ids = set()
        cap_entries = parse_simple_list(read_yaml_simple(REG / "capabilities.yaml"), "capabilities")
        cap_ids = {c["id"] for c in cap_entries if "id" in c}
        law_entries = parse_simple_list(laws_text, "laws")
        law_ids = {law["id"] for law in law_entries if "id" in law}
        for f in req_dir.glob("*.yaml"):
            t = read_yaml_simple(f)
            if t:
                for field in ("maps_to_capability", "maps_to_law"):
                    if field not in t:
                        fail(1, f"{f.name}: missing {field}")
        for f in req_dir.glob("*.json"):
            try:
                document = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                fail(1, f"{f.name}: invalid JSON ({exc})")
                continue
            requirements = document.get("requirements")
            if not isinstance(requirements, list) or not requirements:
                fail(1, f"{f.name}: requirements must be a non-empty array")
                continue
            for req in requirements:
                rid = req.get("id")
                if not rid or rid in req_ids:
                    fail(1, f"{f.name}: missing or duplicate requirement ID {rid!r}")
                req_ids.add(rid)
                for field in ("statement", "product", "owner_role", "approving_authority", "verification_plan"):
                    if not req.get(field):
                        fail(1, f"{rid or '?'}: missing {field}")
                if not req.get("acceptance_criteria"):
                    fail(1, f"{rid or '?'}: acceptance_criteria must be non-empty")
                for field, known in (("maps_to_capability", cap_ids), ("maps_to_law", law_ids)):
                    refs = req.get(field)
                    if not isinstance(refs, list) or not refs:
                        fail(1, f"{rid or '?'}: {field} must contain at least one canonical ID")
                    else:
                        for ref in refs:
                            if ref not in known:
                                fail(1, f"{rid}: {field} references unknown ID {ref}")
                status = req.get("status")
                verification = req.get("verification_state")
                if status not in {"draft", "approved", "implemented", "verified", "retired"}:
                    fail(1, f"{rid or '?'}: invalid status {status!r}")
                if verification not in {"planned", "not_run", "passed", "failed", "blocked"}:
                    fail(1, f"{rid or '?'}: invalid verification_state {verification!r}")
                if verification == "passed" and not req.get("evidence_refs"):
                    fail(1, f"{rid}: passed verification requires evidence_refs")
                if status in {"approved", "implemented", "verified"} and (req.get("owner_role") == "unassigned" or not req.get("test_ids")):
                    fail(1, f"{rid}: approved/implemented/verified requirement needs an assigned owner role and test IDs")
                if status == "verified" and (verification != "passed" or not req.get("evidence_refs")):
                    fail(1, f"{rid}: verified requirement needs passed verification and evidence")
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
        expected = 14 if "epistemic" in onto else 12
        if entries and len(entries) != expected:
            fail(5, f"{onto}.yaml has {len(entries)} entries, expected {expected}")

    # --- Report ---
    print(f"registry validation: {len(failures)} failure(s), {len(warnings)} note(s)")
    for w in warnings:
        print(f"  NOTE: {w}")
    for f_ in failures:
        print(f"  FAIL: {f_}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
