#!/usr/bin/env python3
"""Validate the coordination ledger and a PR's path lease using only stdlib."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = ROOT / "registry" / "coordination.json"
LIVE = {"claimed", "in_progress", "in_review"}
KNOWN_STATES = {"unassigned", "ready", "claimed", "in_progress", "blocked", "in_review", "accepted", "merged", "closed"}
ERRORS = []
NOTES = []


def fail(message):
    ERRORS.append(message)


def unique_ids(items, label):
    seen = set()
    for item in items:
        value = item.get("id")
        if not value:
            fail(f"{label}: entry has no id")
        elif value in seen:
            fail(f"{label}: duplicate id {value}")
        seen.add(value)
    return seen


def normalize(path):
    if not isinstance(path, str) or not path:
        return None
    p = PurePosixPath(path)
    if p.is_absolute() or ".." in p.parts or path.startswith("./"):
        return None
    return str(p)


def overlaps(a, b):
    a = a.rstrip("/")
    b = b.rstrip("/")
    return a == b or a.startswith(b + "/") or b.startswith(a + "/")


def has_scope(file_path, scopes):
    for raw in scopes:
        scope = normalize(raw)
        if not scope:
            continue
        if scope.endswith("/**"):
            prefix = scope[:-3].rstrip("/")
            if file_path == prefix or file_path.startswith(prefix + "/"):
                return True
        elif scope.endswith("/"):
            if file_path == scope[:-1] or file_path.startswith(scope):
                return True
        elif file_path == scope:
            return True
    return False


def changed_files(base_ref, head_ref):
    proc = subprocess.run(
        ["git", "diff", "--name-only", f"{base_ref}...{head_ref}"],
        cwd=ROOT, text=True, capture_output=True, check=False,
    )
    if proc.returncode:
        fail(f"could not compute PR diff: {proc.stderr.strip()}")
        return []
    return sorted({line.strip() for line in proc.stdout.splitlines() if line.strip()})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pr-branch", help="Require a live work-item claim for this branch")
    parser.add_argument("--base-ref", help="Base ref for changed-path validation")
    parser.add_argument("--head-ref", help="Head ref for changed-path validation")
    args = parser.parse_args()

    try:
        data = json.loads(REGISTRY.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"coordination registry error: {exc}", file=sys.stderr)
        return 2

    agents = data.get("agents", [])
    requirements = data.get("requirements", [])
    artifacts = data.get("artifacts", [])
    work_items = data.get("work_items", [])
    agent_ids = unique_ids(agents, "agents")
    requirement_ids = unique_ids(requirements, "requirements")
    artifact_ids = unique_ids(artifacts, "artifacts")
    work_ids = unique_ids(work_items, "work_items")
    del work_ids

    agents_by_id = {a.get("id"): a for a in agents}
    artifacts_by_id = {a.get("id"): a for a in artifacts}
    work_by_id = {w.get("id"): w for w in work_items}

    artifact_requirement_refs = {a.get("id"): set(a.get("requirement_ids", [])) for a in artifacts}
    for req in requirements:
        refs = req.get("artifact_ids", [])
        if not req.get("statement") or not req.get("verification"):
            fail(f"requirement {req.get('id')} needs a statement and verification criterion")
        if not refs:
            fail(f"requirement {req.get('id')} has no artifact mapping")
        for ref in refs:
            if ref not in artifact_ids:
                fail(f"requirement {req.get('id')} references missing artifact {ref}")
            elif req.get("id") not in artifact_requirement_refs.get(ref, set()):
                fail(f"artifact {ref} does not map back to requirement {req.get('id')}")
    for artifact in artifacts:
        refs = artifact.get("requirement_ids", [])
        if not refs:
            fail(f"artifact {artifact.get('id')} is orphaned from requirements")
        for ref in refs:
            if ref not in requirement_ids:
                fail(f"artifact {artifact.get('id')} references missing requirement {ref}")
            elif artifact.get("id") not in next((r.get("artifact_ids", []) for r in requirements if r.get("id") == ref), []):
                fail(f"artifact {artifact.get('id')} reverse mapping is not reciprocal for {ref}")

    paths = {}
    hashes = {}
    for artifact in artifacts:
        raw_path = artifact.get("path")
        path = normalize(raw_path)
        if not path:
            fail(f"artifact {artifact.get('id')} has unsafe or missing path {raw_path!r}")
            continue
        if path in paths:
            fail(f"duplicate canonical artifact path {path}: {paths[path]} and {artifact.get('id')}")
        paths[path] = artifact.get("id")
        full = ROOT / path
        if not full.is_file():
            fail(f"artifact {artifact.get('id')} path does not exist: {path}")
            continue
        digest = hashlib.sha256(full.read_bytes()).hexdigest()
        if digest in hashes:
            other = hashes[digest]
            if not (artifact.get("duplicate_exception") and other.get("duplicate_exception")):
                fail(f"exact duplicate artifact content: {other.get('id')} and {artifact.get('id')}")
        else:
            hashes[digest] = artifact
        declared = artifact.get("sha256")
        if declared and declared != digest:
            fail(f"artifact {artifact.get('id')} sha256 does not match its file")

    live_items = [w for w in work_items if w.get("status") in LIVE]
    branch_names = set()
    lease_owner = []
    for item in work_items:
        state = item.get("status")
        if state not in KNOWN_STATES:
            fail(f"work item {item.get('id')} has invalid status {state!r}")
        for dep in item.get("depends_on", []):
            if dep not in work_by_id:
                fail(f"work item {item.get('id')} depends on missing work item {dep}")
        if state in LIVE:
            agent = item.get("primary_agent")
            if agent not in agents_by_id:
                fail(f"live work item {item.get('id')} has no registered primary agent")
            elif agents_by_id[agent].get("status") not in ("active", "active_for_current_pull_request"):
                fail(f"live work item {item.get('id')} primary agent {agent} is not active")
            branch = item.get("branch")
            if not branch:
                fail(f"live work item {item.get('id')} has no branch")
            elif branch in branch_names:
                fail(f"duplicate live branch claim: {branch}")
            branch_names.add(branch)
            owned = item.get("owned_paths", [])
            if not owned:
                fail(f"live work item {item.get('id')} has no exclusive path lease")
            normalized = []
            for raw in owned:
                p = normalize(raw)
                if not p:
                    fail(f"work item {item.get('id')} has unsafe path scope {raw!r}")
                else:
                    normalized.append(p)
            for i, left in enumerate(normalized):
                for right in normalized[i+1:]:
                    if overlaps(left, right):
                        fail(f"work item {item.get('id')} has overlapping self-claims: {left} and {right}")
                for prior_item, prior_path in lease_owner:
                    if overlaps(left, prior_path):
                        fail(f"live path lease conflict: {prior_item} claims {prior_path}; {item.get('id')} claims {left}")
                lease_owner.append((item.get("id"), left))
            if not item.get("acceptance"):
                fail(f"live work item {item.get('id')} has no acceptance criteria")
        for art in item.get("artifact_ids", []):
            if art not in artifacts_by_id:
                fail(f"work item {item.get('id')} references missing artifact {art}")
        for req in item.get("scope", []):
            if req not in requirement_ids and not req.startswith("ISS-"):
                fail(f"work item {item.get('id')} references unknown requirement/issue {req}")

    # Detect dependency cycles.
    visiting, visited = set(), set()
    def visit(item_id):
        if item_id in visiting:
            fail(f"dependency cycle includes {item_id}")
            return
        if item_id in visited:
            return
        visiting.add(item_id)
        for dep in work_by_id.get(item_id, {}).get("depends_on", []):
            if dep in work_by_id:
                visit(dep)
        visiting.remove(item_id)
        visited.add(item_id)
    for item_id in work_by_id:
        visit(item_id)

    if args.pr_branch:
        matches = [w for w in live_items if w.get("branch") == args.pr_branch]
        if len(matches) != 1:
            fail(f"PR branch {args.pr_branch!r} must match exactly one live work-item claim; found {len(matches)}")
        elif args.base_ref and args.head_ref:
            files = changed_files(args.base_ref, args.head_ref)
            scopes = matches[0].get("owned_paths", [])
            outside = [f for f in files if not has_scope(f, scopes)]
            if outside:
                fail("PR changes files outside its lease: " + ", ".join(outside))
            NOTES.append(f"PR path lease checked: {len(files)} changed path(s), {matches[0].get('id')}")
    elif args.base_ref or args.head_ref:
        fail("both --base-ref and --head-ref are required with PR path checking")

    for note in NOTES:
        print(f"NOTE: {note}")
    if ERRORS:
        print(f"coordination validation: {len(ERRORS)} failure(s)")
        for error in ERRORS:
            print(f"FAIL: {error}")
        return 1
    print(f"coordination validation: passed ({len(agents)} agent(s), {len(work_items)} work item(s), {len(artifacts)} artifact(s), {len(requirements)} requirement(s))")
    if any(a.get("semantic_dedup_review") != "complete" for a in artifacts):
        print("NOTE: semantic deduplication review remains pending; this checker only detects IDs, paths, and exact byte-identical artifacts.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
