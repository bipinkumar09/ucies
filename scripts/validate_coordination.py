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
ARTIFACT_STATES = {"planned", "draft", "proposed", "source_reconciled", "reviewed", "approved", "registered", "implemented", "verified", "partial", "not_run", "not_assessed", "blocked", "unverified"}
EVIDENCE_REQUIRED_ARTIFACT_STATES = {"reviewed", "approved", "registered", "implemented", "verified"}
TERMINAL_WORK_STATES = {"accepted", "merged", "closed"}
# No authenticated evidence-source adapter is wired into this validator yet.
# Keep terminal transitions disabled until a trusted verifier is implemented.
AUTHENTICATED_EVIDENCE_VERIFICATION_ENABLED = False
COORDINATION_MUTABLE_FIELDS = {
    "status", "acceptance_results", "review_dispositions", "open_blockers",
    "blocker_dispositions", "closure_evidence_ref", "closure_authority",
}
COORDINATION_REQUIRED_FIELDS = (
    "scope", "owned_paths", "acceptance", "artifact_ids", "required_review_scopes",
)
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


BRANCH_FIELDS = ("branch", "allocation_pr_branch", "coordination_pr_branch")


def branch_claim_matches(item, branch_field, branch_name, repository_full_name):
    return (
        item.get(branch_field) == branch_name
        and item.get(f"{branch_field}_repository_full_name") == repository_full_name
    )


def read_git_json(revision, path):
    proc = subprocess.run(["git", "show", f"{revision}:{path}"], cwd=ROOT, text=True, capture_output=True, check=False)
    if proc.returncode:
        return None
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        fail(f"{revision}:{path} is not valid JSON")
        return None


def read_git_bytes(revision, path):
    proc = subprocess.run(["git", "show", f"{revision}:{path}"], cwd=ROOT, capture_output=True, check=False)
    return proc.stdout if proc.returncode == 0 else None


def changed_files(base_ref, head_ref):
    proc = subprocess.run(
        ["git", "diff", "--no-renames", "--name-only", f"{base_ref}...{head_ref}"],
        cwd=ROOT, text=True, capture_output=True, check=False,
    )
    if proc.returncode:
        fail(f"could not compute PR diff: {proc.stderr.strip()}")
        return []
    return sorted({line.strip() for line in proc.stdout.splitlines() if line.strip()})


def validate_aggregate_pr_paths(files, work_items, artifacts):
    """Validate an integration branch against one active lease per changed file."""
    errors = []
    artifacts_by_path = {artifact.get("path"): artifact for artifact in artifacts}
    active_items = [item for item in work_items if item.get("status") in LIVE]
    for path in files:
        artifact = artifacts_by_path.get(path)
        if artifact is None:
            errors.append(f"integration PR changes a path missing from the artifact ledger: {path}")
            continue
        owners = [item for item in active_items if has_scope(path, item.get("owned_paths", []))]
        if len(owners) != 1:
            errors.append(
                f"integration PR path {path} must be covered by exactly one active lease; found {len(owners)}"
            )
            continue
        owner = owners[0]
        if artifact.get("id") not in owner.get("artifact_ids", []):
            errors.append(
                f"integration PR artifact {artifact.get('id')} for {path} is not declared by its lease owner {owner.get('id')}"
            )
    return errors


def validate_unique_artifact_ownership(work_items):
    """Require each canonical artifact ID to have one work-item owner."""
    errors = []
    owners = {}
    for item in work_items:
        item_id = item.get("id")
        seen = set()
        for artifact_id in item.get("artifact_ids", []):
            if not isinstance(artifact_id, str) or not artifact_id:
                continue
            if artifact_id in seen:
                errors.append(f"work item {item_id} lists artifact {artifact_id} more than once")
                continue
            seen.add(artifact_id)
            previous_owner = owners.get(artifact_id)
            if previous_owner is not None and previous_owner != item_id:
                errors.append(
                    f"artifact {artifact_id} has multiple work-item owners: {previous_owner} and {item_id}"
                )
            else:
                owners[artifact_id] = item_id
    return errors


def validate_code_dependencies(item, work_items, artifacts):
    """Validate source-code references without treating them as acceptance dependencies."""
    errors = []
    dependencies = item.get("code_dependencies", [])
    if not isinstance(dependencies, list):
        return [f"work item {item.get('id')} code_dependencies must be a list"]

    work_by_id = {work.get("id"): work for work in work_items}
    artifacts_by_id = {artifact.get("id"): artifact for artifact in artifacts}
    seen_work_items = set()
    for dependency in dependencies:
        if not isinstance(dependency, dict):
            errors.append(f"work item {item.get('id')} has a malformed code dependency")
            continue
        dependency_id = dependency.get("work_item_id")
        refs = dependency.get("artifact_ids")
        if not isinstance(dependency_id, str) or not dependency_id:
            errors.append(f"work item {item.get('id')} code dependency requires work_item_id")
            continue
        if dependency_id == item.get("id"):
            errors.append(f"work item {item.get('id')} cannot depend on its own code artifacts")
        if dependency_id in seen_work_items:
            errors.append(f"work item {item.get('id')} repeats code dependency {dependency_id}")
        seen_work_items.add(dependency_id)
        source = work_by_id.get(dependency_id)
        if source is None:
            errors.append(f"work item {item.get('id')} has code dependency on missing work item {dependency_id}")
        if (
            not isinstance(refs, list)
            or not refs
            or any(not isinstance(ref, str) or not ref for ref in refs)
        ):
            errors.append(f"work item {item.get('id')} code dependency {dependency_id} requires artifact_ids")
            continue
        if len(refs) != len(set(refs)):
            errors.append(f"work item {item.get('id')} repeats artifact IDs in code dependency {dependency_id}")
        for artifact_id in refs:
            artifact = artifacts_by_id.get(artifact_id)
            if artifact is None:
                errors.append(f"work item {item.get('id')} code dependency references missing artifact {artifact_id}")
            elif source is not None and artifact_id not in source.get("artifact_ids", []):
                errors.append(
                    f"work item {item.get('id')} code dependency artifact {artifact_id} is not owned by {dependency_id}"
                )
    return errors


def code_dependency_artifacts_available(item, work_items, artifacts, content_reader):
    """Require every referenced source artifact to exist at the caller's pinned tree."""
    errors = []
    artifacts_by_id = {artifact.get("id"): artifact for artifact in artifacts}
    for dependency in item.get("code_dependencies", []):
        if not isinstance(dependency, dict):
            continue  # Shape validation reports this separately.
        for artifact_id in dependency.get("artifact_ids", []):
            artifact = artifacts_by_id.get(artifact_id)
            if artifact is None:
                continue  # Reference validation reports this separately.
            path = normalize(artifact.get("path"))
            if not path or content_reader(path) is None:
                errors.append(
                    f"work item {item.get('id')} code dependency artifact {artifact_id} is unavailable at pinned base: {artifact.get('path')}"
                )
    return errors


def integration_validation_scope(item, head_data, base_data):
    """Use only base-registered integration claims once a ledger is established."""
    if base_data is None:
        return item.get("integration_branch") is True, head_data, []

    base_item = next((work for work in base_data.get("work_items", []) if work.get("id") == item.get("id")), None)
    base_integration = bool(base_item and base_item.get("integration_branch") is True)
    head_integration = item.get("integration_branch") is True
    errors = []
    if head_integration != base_integration:
        errors.append("integration-branch designation must already exist on the PR base")
    if base_integration and head_data != base_data:
        errors.append("integration PR cannot add or change coordination claims; use an allocation or coordination PR")
    return base_integration, base_data if base_integration else head_data, errors


def validate_coordination_transition(base_item, head_item, base_evidence, head_evidence):
    """Prevent a ledger-only update from weakening its registered work claim."""
    errors = []
    for field in COORDINATION_REQUIRED_FIELDS:
        if not base_item.get(field):
            errors.append(f"base work item is missing required immutable field {field}")
        if not head_item.get(field):
            errors.append(f"coordination update cannot remove required field {field}")

    base_static = {key: value for key, value in base_item.items() if key not in COORDINATION_MUTABLE_FIELDS}
    head_static = {key: value for key, value in head_item.items() if key not in COORDINATION_MUTABLE_FIELDS}
    if base_static != head_static:
        errors.append("coordination update changed immutable work-item scope, ownership, acceptance, artifact, or review fields")

    base_evidence_by_id = {record.get("id"): record for record in base_evidence}
    head_evidence_by_id = {record.get("id"): record for record in head_evidence}
    for evidence_id, base_record in base_evidence_by_id.items():
        if head_evidence_by_id.get(evidence_id) != base_record:
            errors.append(f"coordination update changed or removed existing evidence {evidence_id}")

    removed_blockers = set(base_item.get("open_blockers", [])) - set(head_item.get("open_blockers", []))
    blocker_dispositions = head_item.get("blocker_dispositions", [])
    for blocker in removed_blockers:
        if not AUTHENTICATED_EVIDENCE_VERIFICATION_ENABLED:
            errors.append(f"coordination update cannot resolve blocker until authenticated evidence verification is implemented: {blocker}")
            continue
        resolved = any(
            disposition.get("blocker") == blocker
            and disposition.get("result") == "resolved"
            and disposition.get("evidence_ref") in base_evidence_by_id
            and base_evidence_by_id[disposition.get("evidence_ref")].get("status") == "verified"
            for disposition in blocker_dispositions
        )
        if not resolved:
            errors.append(f"coordination update removed blocker without pre-existing verified evidence: {blocker}")

    if base_item.get("status") in LIVE and head_item.get("status") not in LIVE | TERMINAL_WORK_STATES:
        errors.append("a live path lease cannot be released until authenticated handoff verification is implemented")

    if head_item.get("status") in TERMINAL_WORK_STATES:
        if not AUTHENTICATED_EVIDENCE_VERIFICATION_ENABLED:
            errors.append("terminal work-item transitions are blocked until authenticated evidence verification is implemented")
        for result in head_item.get("acceptance_results", []):
            if result.get("result") == "pass":
                ref = result.get("evidence_ref")
                if ref not in base_evidence_by_id or base_evidence_by_id[ref].get("status") != "verified":
                    errors.append(f"terminal transition must use pre-existing verified acceptance evidence: {result.get('criterion')}")
        for review in head_item.get("review_dispositions", []):
            if review.get("status") == "approved":
                ref = review.get("evidence_ref")
                if ref not in base_evidence_by_id or base_evidence_by_id[ref].get("status") != "verified":
                    errors.append(f"terminal transition must use pre-existing verified review evidence: {review.get('scope')}")
    if not AUTHENTICATED_EVIDENCE_VERIFICATION_ENABLED:
        for review in head_item.get("review_dispositions", []):
            if review.get("status") == "approved":
                errors.append(f"review disposition cannot be marked approved before authenticated reviewer verification: {review.get('scope')}")
    return errors


def validate_coordination_ledger_transition(base_data, head_data, work_item_id):
    """Allow one claimed work item to change; preserve every other ledger record."""
    errors = []
    if set(base_data) != set(head_data):
        errors.append("coordination update changed the ledger's top-level fields")
    for key in set(base_data) | set(head_data):
        if key not in {"work_items", "evidence"} and base_data.get(key) != head_data.get(key):
            errors.append(f"coordination update changed unrelated ledger field {key}")

    base_items = base_data.get("work_items", [])
    head_items = head_data.get("work_items", [])
    base_ids = [item.get("id") for item in base_items]
    head_ids = [item.get("id") for item in head_items]
    if base_ids != head_ids:
        errors.append("coordination update added, removed, or reordered work items")
    if base_ids.count(work_item_id) != 1 or head_ids.count(work_item_id) != 1:
        errors.append(f"coordination update must preserve exactly one claim for {work_item_id}")
    else:
        for base_item, head_item in zip(base_items, head_items):
            if base_item.get("id") == work_item_id:
                errors.extend(validate_coordination_transition(
                    base_item, head_item,
                    base_data.get("evidence", []), head_data.get("evidence", []),
                ))
            elif base_item != head_item:
                errors.append(f"coordination update changed unrelated work item {base_item.get('id')}")

    base_evidence = base_data.get("evidence", [])
    head_evidence = head_data.get("evidence", [])
    if head_evidence[:len(base_evidence)] != base_evidence:
        errors.append("coordination update changed, removed, or reordered existing evidence")
    return errors


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pr-branch", help="Require a live work-item claim for this branch")
    parser.add_argument("--pr-repository", help="Repository full name containing the PR head branch")
    parser.add_argument("--base-ref", help="Base ref for changed-path validation")
    parser.add_argument("--head-ref", help="Head ref for changed-path validation")
    args = parser.parse_args()

    if args.head_ref:
        data = read_git_json(args.head_ref, "registry/coordination.json")
        if data is None:
            print(f"coordination registry error: {args.head_ref}:registry/coordination.json is unavailable", file=sys.stderr)
            return 2
    else:
        try:
            data = json.loads(REGISTRY.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"coordination registry error: {exc}", file=sys.stderr)
            return 2

    agents = data.get("agents", [])
    requirements = data.get("requirements", [])
    artifacts = data.get("artifacts", [])
    evidence = data.get("evidence", [])
    work_items = data.get("work_items", [])
    agent_ids = unique_ids(agents, "agents")
    requirement_ids = unique_ids(requirements, "requirements")
    artifact_ids = unique_ids(artifacts, "artifacts")
    evidence_ids = unique_ids(evidence, "evidence")
    evidence_by_id = {e.get("id"): e for e in evidence}
    for record in evidence:
        if not record.get("source") or record.get("status") not in {"observed", "verified", "unverified"}:
            fail(f"evidence {record.get('id')} needs a source and valid status")
        if record.get("status") == "verified" and not AUTHENTICATED_EVIDENCE_VERIFICATION_ENABLED:
            fail(f"evidence {record.get('id')} cannot be marked verified before authenticated evidence verification is implemented")
    work_ids = unique_ids(work_items, "work_items")
    del work_ids
    for error in validate_unique_artifact_ownership(work_items):
        fail(error)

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
        status = artifact.get("status")
        if status not in ARTIFACT_STATES:
            fail(f"artifact {artifact.get('id')} has invalid status {status!r}")
        if status in EVIDENCE_REQUIRED_ARTIFACT_STATES and not AUTHENTICATED_EVIDENCE_VERIFICATION_ENABLED:
            fail(f"artifact {artifact.get('id')} cannot be {status} before authenticated evidence verification is implemented")
        refs = artifact.get("evidence_refs", [])
        if status in EVIDENCE_REQUIRED_ARTIFACT_STATES and not refs:
            fail(f"artifact {artifact.get('id')} status {status} requires evidence_refs")
        for ref in refs:
            if ref not in evidence_ids:
                fail(f"artifact {artifact.get('id')} references missing evidence {ref}")
            elif evidence_by_id[ref].get("status") != "verified":
                fail(f"artifact {artifact.get('id')} requires verified evidence {ref}")
        if artifact.get("semantic_dedup_review") == "complete":
            ref = artifact.get("semantic_dedup_evidence_ref")
            if ref not in evidence_ids or evidence_by_id.get(ref, {}).get("status") != "verified":
                fail(f"artifact {artifact.get('id')} semantic dedup review requires a verified evidence reference")
        if status in EVIDENCE_REQUIRED_ARTIFACT_STATES and artifact.get("semantic_dedup_review") != "complete":
            fail(f"artifact {artifact.get('id')} status {status} requires completed semantic dedup review")
        raw_path = artifact.get("path")
        path = normalize(raw_path)
        if not path:
            fail(f"artifact {artifact.get('id')} has unsafe or missing path {raw_path!r}")
            continue
        if path in paths:
            fail(f"duplicate canonical artifact path {path}: {paths[path]} and {artifact.get('id')}")
        paths[path] = artifact.get("id")
        candidate_content = read_git_bytes(args.head_ref, path) if args.head_ref else None
        full = ROOT / path
        exists = candidate_content is not None if args.head_ref else full.is_file()
        if not exists:
            if status == "planned" and any(w.get("status") in LIVE and has_scope(path, w.get("owned_paths", [])) for w in work_items):
                continue
            fail(f"artifact {artifact.get('id')} path does not exist: {path}")
            continue
        content = candidate_content if args.head_ref else full.read_bytes()
        digest = hashlib.sha256(content).hexdigest()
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
        for error in validate_code_dependencies(item, work_items, artifacts):
            fail(error)
        state = item.get("status")
        if not AUTHENTICATED_EVIDENCE_VERIFICATION_ENABLED:
            for review in item.get("review_dispositions", []):
                if review.get("status") == "approved":
                    fail(f"work item {item.get('id')} cannot record an approved review disposition before authenticated reviewer verification")
        if state not in KNOWN_STATES:
            fail(f"work item {item.get('id')} has invalid status {state!r}")
        for dep in item.get("depends_on", []):
            if dep not in work_by_id:
                fail(f"work item {item.get('id')} depends on missing work item {dep}")
            elif state in LIVE and work_by_id[dep].get("status") not in TERMINAL_WORK_STATES:
                fail(f"live work item {item.get('id')} started before dependency {dep} was accepted/merged/closed")
        if state in TERMINAL_WORK_STATES:
            if not AUTHENTICATED_EVIDENCE_VERIFICATION_ENABLED:
                fail(f"terminal work item {item.get('id')} is blocked until authenticated evidence verification is implemented")
            criteria = item.get("acceptance", [])
            results = item.get("acceptance_results", [])
            passed = set()
            for result in results:
                ref = result.get("evidence_ref")
                if result.get("result") == "pass" and ref in evidence_ids and evidence_by_id[ref].get("status") == "verified":
                    passed.add(result.get("criterion"))
            missing = [criterion for criterion in criteria if criterion not in passed]
            if missing:
                fail(f"terminal work item {item.get('id')} has unpassed or unevidenced acceptance criteria: {len(missing)}")
            if item.get("open_blockers"):
                fail(f"terminal work item {item.get('id')} still has open blockers")
            reviews = item.get("review_dispositions", [])
            for scope in item.get("required_review_scopes", []):
                matching = [r for r in reviews if r.get("scope") == scope and r.get("status") == "approved" and r.get("independent") is True and r.get("author_conflict") is False and r.get("evidence_ref") in evidence_ids and evidence_by_id[r.get("evidence_ref")].get("status") == "verified" and r.get("reviewer_id")]
                if not matching:
                    fail(f"terminal work item {item.get('id')} lacks independent approved review evidence for {scope}")
            if state in TERMINAL_WORK_STATES:
                for artifact_id in item.get("artifact_ids", []):
                    artifact = artifacts_by_id.get(artifact_id, {})
                    if artifact.get("semantic_dedup_review") != "complete" or artifact.get("semantic_dedup_evidence_ref") not in evidence_ids:
                        fail(f"terminal work item {item.get('id')} has artifact without evidenced semantic dedup review: {artifact_id}")
        if state == "closed":
            ref = item.get("closure_evidence_ref")
            if not item.get("closure_authority") or ref not in evidence_ids or evidence_by_id[ref].get("status") != "verified":
                fail(f"closed work item {item.get('id')} requires closure authority and verified evidence")
        if state in LIVE:
            agent = item.get("primary_agent")
            if agent not in agents_by_id:
                fail(f"live work item {item.get('id')} has no registered primary agent")
            elif agents_by_id[agent].get("status") not in ("active", "active_for_current_pull_request"):
                fail(f"live work item {item.get('id')} primary agent {agent} is not active")
            branch = item.get("branch")
            if not branch:
                fail(f"live work item {item.get('id')} has no branch")
            elif not item.get("branch_repository_full_name"):
                fail(f"live work item {item.get('id')} has no branch repository identity")
            elif branch in branch_names:
                fail(f"duplicate live branch claim: {branch}")
            branch_names.add(branch)
        for field in BRANCH_FIELDS:
            if item.get(field) and not item.get(f"{field}_repository_full_name"):
                fail(f"work item {item.get('id')} has {field} without its repository identity")
        if state in LIVE:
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
            elif req.startswith("ISS-") and f"{req}-SCOPE" not in requirement_ids:
                fail(f"work item {item.get('id')} issue scope {req} has no mapped scope requirement")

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
        if not args.pr_repository:
            fail("PR repository identity is required to verify branch ownership")
        execution_matches = [w for w in live_items if branch_claim_matches(w, "branch", args.pr_branch, args.pr_repository)]
        allocation_matches = [w for w in live_items if branch_claim_matches(w, "allocation_pr_branch", args.pr_branch, args.pr_repository)]
        coordination_matches = [w for w in work_items if branch_claim_matches(w, "coordination_pr_branch", args.pr_branch, args.pr_repository)]
        same_name_claims = [w for w in work_items if any(w.get(field) == args.pr_branch for field in BRANCH_FIELDS)]
        if args.pr_repository and same_name_claims and not (execution_matches or allocation_matches or coordination_matches):
            fail(f"PR head repository {args.pr_repository!r} does not match the repository registered for branch {args.pr_branch!r}")
        claim_matches = execution_matches + allocation_matches + coordination_matches
        if len(claim_matches) != 1:
            fail(f"PR branch {args.pr_branch!r} must match exactly one execution, allocation, or coordination-update claim; found {len(claim_matches)}")
        elif args.base_ref and args.head_ref:
            files = changed_files(args.base_ref, args.head_ref)
            item = claim_matches[0]
            base_data = read_git_json(args.base_ref, "registry/coordination.json")
            aggregate_integration, coverage_data, integration_errors = integration_validation_scope(item, data, base_data)
            for error in integration_errors:
                fail(error)
            if coordination_matches:
                if files != ["registry/coordination.json"]:
                    fail("coordination status PR may change only registry/coordination.json")
                base_item = next((w for w in (base_data or {}).get("work_items", []) if w.get("id") == item.get("id") and w.get("status") in LIVE), None)
                if base_data is None or base_item is None:
                    fail(f"coordination status PR requires a live base claim for {item.get('id')}")
                else:
                    for error in validate_coordination_ledger_transition(base_data, data, item.get("id")):
                        fail(error)
                NOTES.append(f"Coordination status transition checked: {item.get('id')} -> {item.get('status')}")
            elif allocation_matches:
                if base_data is None:
                    fail("allocation PR requires an established coordination ledger on its base branch")
                else:
                    base_items = {w.get("id"): w for w in base_data.get("work_items", [])}
                    head_items = {w.get("id"): w for w in work_items}
                    if item.get("id") in base_items:
                        fail(f"allocation PR work item {item.get('id')} already exists on base")
                    for prior in base_data.get("work_items", []):
                        if prior.get("status") in LIVE and head_items.get(prior.get("id")) != prior:
                            fail(f"allocation PR modified existing live claim {prior.get('id')}")
                    new_live = [w for w in work_items if w.get("status") in LIVE and w.get("id") not in base_items]
                    if len(new_live) != 1 or new_live[0].get("id") != item.get("id"):
                        fail("allocation PR must add exactly one new live work-item claim")
                    if files != ["registry/coordination.json"]:
                        fail("allocation PR may change only registry/coordination.json; source edits must wait for the registered execution claim")
                    for prior in base_data.get("work_items", []):
                        if prior.get("status") in LIVE:
                            for new_path in item.get("owned_paths", []):
                                if any(overlaps(new_path, old_path) for old_path in prior.get("owned_paths", [])):
                                    fail(f"allocation overlaps base lease held by {prior.get('id')}: {new_path}")
                    NOTES.append(f"Allocation lease checked: {item.get('id')} reserves paths before implementation")
            elif base_data is None:
                NOTES.append("Bootstrap PR: no base coordination ledger exists yet; subsequent execution PRs require a pre-registered allocation claim.")
            else:
                base_claims = [w for w in base_data.get("work_items", []) if w.get("id") == item.get("id") and w.get("branch") == args.pr_branch and w.get("status") in LIVE]
                if len(base_claims) != 1:
                    fail(f"execution PR lacks exactly one live, pre-registered base claim for {item.get('id')}; create and merge an allocation claim first")
                elif base_claims[0].get("branch_repository_full_name") != item.get("branch_repository_full_name"):
                    fail(f"execution PR changed the registered repository identity for {item.get('id')}")
                elif set(base_claims[0].get("owned_paths", [])) != set(item.get("owned_paths", [])):
                    fail(f"execution PR changed the pre-registered path lease for {item.get('id')}")
                head_by_id = {w.get("id"): w for w in work_items}
                for prior in base_data.get("work_items", []):
                    if prior.get("status") in LIVE and prior.get("id") != item.get("id"):
                        current = head_by_id.get(prior.get("id"))
                        if not current or current.get("status") not in LIVE | TERMINAL_WORK_STATES:
                            fail(f"execution PR dropped active base claim {prior.get('id')}")
            if not allocation_matches and not coordination_matches:
                if aggregate_integration:
                    for error in validate_aggregate_pr_paths(
                        files,
                        coverage_data.get("work_items", []),
                        coverage_data.get("artifacts", []),
                    ):
                        fail(error)
                    NOTES.append(f"Integration PR path coverage checked: {len(files)} changed path(s), {item.get('id')}")
                else:
                    scopes = item.get("owned_paths", [])
                    outside = [f for f in files if not has_scope(f, scopes)]
                    if outside:
                        fail("PR changes files outside its lease: " + ", ".join(outside))
                    declared_artifacts = set(item.get("artifact_ids", []))
                    unindexed = [f for f in files if f not in paths]
                    if unindexed:
                        fail("PR changes files missing from canonical artifact ledger: " + ", ".join(unindexed))
                    unclaimed_artifacts = [paths[f] for f in files if f in paths and paths[f] not in declared_artifacts]
                    if unclaimed_artifacts:
                        fail("PR changes artifacts absent from work-item artifact_ids: " + ", ".join(unclaimed_artifacts))
                    NOTES.append(f"PR path lease checked: {len(files)} changed path(s), {item.get('id')}")
            if args.base_ref:
                for error in code_dependency_artifacts_available(
                    item, work_items, artifacts,
                    lambda path: read_git_bytes(args.base_ref, path),
                ):
                    fail(error)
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
