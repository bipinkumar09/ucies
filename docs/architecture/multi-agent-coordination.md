# Multi-agent coordination architecture

**Purpose:** Let multiple human and AI contributors work concurrently on UCIES with controlled ownership, isolated changes, evidence traceability, conflict detection, duplicate review, and completeness gates.

**Guarantee boundary:** “Zero conflict, zero duplicate, zero missing, zero partial” is an acceptance target within a declared task/repository scope, not an absolute guarantee across unknown systems or semantic meaning. Exact ID/path/content conflicts can be mechanically blocked. Semantic overlap, hidden omissions, and incomplete reasoning require independent review and bounded acceptance criteria. The system must report `BLOCKED`/`INCOMPLETE` rather than claim zero when evidence is absent.

## 1. Coordination roles and authority

- **Coordinator:** decomposes scope, assigns unique work-item IDs and exclusive paths, records dependencies, checks coverage, and performs integration. The coordinator cannot approve their own independent review.
- **Primary agent:** exactly one accountable executor per active work item. It may be a named human or a separately registered AI-agent identity. A human sponsor/organizational owner remains accountable for consequential decisions.
- **Contributors:** explicitly listed helpers with scoped paths and responsibilities. Contribution does not transfer canonical ownership.
- **Independent reviewers:** separate security, architecture, and legal roles with conflict checks and agreements. Reviewers do not self-approve authored work.
- **Decision authority:** owner/source authority decides canonical policy, law, identity, and exception questions. An agent cannot grant itself authority.

## 2. Canonical work-item record

Every task must have a unique ID, issue/requirement scope, one primary agent, explicit contributors, status, exact owned file/path scopes, dependency IDs, source revisions, inputs, outputs, acceptance criteria, verification/evidence references, reviewer role, and closure authority. Each execution, allocation, and coordination branch claim records the owning repository's full name; PR checks match both repository and branch so a fork cannot impersonate a registered branch. `registry/coordination.json` is the machine-readable record.

Allowed work states: `unassigned`, `ready`, `claimed`, `in_progress`, `blocked`, `in_review`, `accepted`, `merged`, `closed`. Only `claimed`, `in_progress`, and `in_review` hold exclusive path leases. A blocked task releases its lease only after the coordinator records the handoff and saves the work branch.

## 3. Conflict prevention and isolation

1. Create a separate branch and worktree per active work item. Never have multiple agents edit the same working directory.
2. The coordinator merges the path claim into the shared base before an agent begins; competing claims are serialized by the coordinator.
3. Assign exact files where practical. Directory scopes are exclusive to one work item and conflict with any nested file claim.
4. Shared registries, global architecture, issue-status tables, and integration files are reserved for a named integration work item; contributors submit proposals against their own files.
5. Agents may change only paths declared in their active claim. The pull-request check compares the diff to the claim and rejects out-of-scope paths.
6. Branches pin their base revision. Before merge, refresh against the current base and re-run registry/coverage/conflict checks. Resolve conflicts in a coordinator-owned integration branch; do not overwrite another agent's work.
7. Merge only through pull requests. No direct push to the protected/default branch.

## 4. Duplicate prevention and canonical ownership

- Allocate stable namespaced IDs before creating artifacts. IDs are never reused.
- Each artifact has one canonical path, owner, source revision, status, and coverage mapping. A canonical path or ID cannot be claimed twice.
- Registry checks reject duplicate IDs, duplicate canonical paths, overlapping live path leases, and exact duplicate artifact SHA-256 values unless an authorized exception explains why byte-identical copies are required.
- Before adding a capability, law, service, control, or requirement, search its canonical registry and compare scope/inputs/outputs/authority. Record `duplicate`, `overlap`, `extends`, or `distinct` disposition with evidence.
- Semantic duplication cannot be proven absent by a hash. It requires architecture/source-owner review and a recorded decision. Unresolved semantic overlap blocks acceptance.

## 5. Missing-work and partial-work controls

- Maintain a bounded requirement inventory. Every in-scope requirement maps to one or more canonical artifacts and at least one verification/evidence item where applicable; every artifact maps back to its requirement(s). Orphans on either side are reported.
- Mandatory artifact fields, source references, dependencies, owner roles, acceptance criteria, status, and evidence references must be present before review.
- Use precise lifecycle states: draft/proposed → source-reconciled → reviewed → approved → registered → implemented → verified. A later state requires separate evidence.
- `partial`, `incomplete`, `not_run`, `not_assessed`, `blocked`, and `unverified` are explicit states, never silently converted to complete.
- A gate cannot accept a work item while mandatory acceptance criteria are open, source revisions are missing, evidence is absent, or required reviewer disposition is pending.
- Decompose oversized tasks. Do not mark a partially complete artifact accepted merely because one subtask is done.

## 6. Dependency and integration process

1. Intake and scope the request; define exclusions and source-of-truth revisions.
2. Decompose into work items; identify dependencies and detect cycles before assignment. `depends_on` records an acceptance/order dependency: a live item cannot start until each such work item is accepted, merged, or closed under the configured evidence rules.
3. Reserve unique paths and primary owners in `registry/coordination.json`.
4. Execute in isolated worktrees with bounded permissions and evidence capture.
5. Submit scoped PRs; automated checks verify registry shape, path lease, ID/path/hash uniqueness, dependency integrity, and requirement/artifact coverage.
6. Coordinator runs semantic overlap review and resolves integration conflicts in a separate integration change.
7. Independent reviewers assess their separate scopes and record findings.
8. Close/merge work only after acceptance evidence and authorized disposition; update the ledger atomically.

`code_dependencies` is a separate, non-acceptance relation for implementation that imports or calls an interface owned by another still-open work item. It must identify the source work item and the exact canonical artifact IDs it uses. The validator checks that each artifact belongs to that source owner and that its path exists in the consumer PR's pinned base tree. This proves only that the referenced source is present for integration. It does not mark the source accepted, verified, approved, or production-ready, and it does not replace `depends_on` when acceptance ordering is required.

## 7. Required measurable indicators

For a named release scope, report:

- Active path-lease overlaps: **0**.
- Duplicate canonical IDs and paths: **0**.
- Exact duplicate artifact hashes without exception: **0**.
- Unresolved semantic overlap findings: **0** before acceptance.
- In-scope requirements without artifact/evidence mapping: **0** before completeness gate.
- Open mandatory acceptance criteria: **0** before work-item acceptance.
- Required independent reviews not completed: **0** before the corresponding gate.

These are scoped gate thresholds; they do not establish global mathematical completeness. Any unknown or unassessed area must be listed as a limitation.

## 8. Pull execution plan

This plan governs each bounded pull request. It is a coordination control, not proof that a task is complete or authority to approve a release.

### Before work is assigned

1. The coordinator pins the base commit and records the request, exclusions, source revisions, acceptance criteria, dependencies, and required evidence.
2. Split work until each item has one outcome, one primary agent, a unique `WI-*` ID, a unique branch/worktree, and a non-overlapping path lease. Reserve shared ledgers, issue registers, global architecture indexes, and integration files to the coordinator. Contributors request ledger changes as proposals rather than editing the same shared file.
3. Register each in-scope requirement and artifact before execution. Check canonical IDs and paths, search for semantic overlap, and record a disposition. Dependencies must exist and form a directed acyclic graph. Independent items can run in parallel only if their path leases and dependencies permit it.
4. If the allocation cannot establish disjoint path ownership, stop assignment and re-decompose; do not let agents race on a shared checkout or shared manifest.

### During execution

1. Each agent works only in its isolated worktree and leased paths. A discovered out-of-scope change becomes a new proposal/work item; it is not silently included.
2. Each artifact records its source revision, requirement IDs, status, owner role, and evidence needed for its next state. Unknown facts remain `pending`, `not assessed`, or `blocked`; draft text cannot satisfy external review, agreement, legal, source-owner, or test evidence.
3. The coordinator updates allocation state through a single-writer integration process. To reduce merge races, each contributor owns a separate claim manifest; the coordinator alone composes `registry/coordination.json`. A lease is granted only after checking it against all active claims on the same base revision.
4. Recheck leases whenever base revision or scope changes. A lost/overlapping lease blocks the affected work until reallocation.

### Pull request and integration gates

1. Submit one PR per bounded work item, with the base SHA, work-item ID, requirement IDs, changed paths, artifact IDs, verification evidence, limitations, and explicit incomplete items in the description.
2. Required automated checks reject duplicate IDs, paths, exact content hashes, unknown dependencies, cycles, missing artifact files, missing requirement mappings, out-of-lease paths, inactive owners, and incomplete acceptance declarations. Manual architecture review records semantic overlap disposition; the hash check is not a semantic-dedup guarantee.
3. The integration owner reviews the diff against the claim, re-runs checks on the refreshed base, checks requirement-to-artifact-to-evidence traceability in both directions, and records unresolved conflicts and residual scope. Conflicts are resolved by the integration owner in a new commit; never discard a contributor's change without recording the resolution.
4. A designated independent reviewer must be separate from the author and must record scope, conflicts, findings, and disposition. Security, architecture, and legal reviews are separate roles and decisions. A PR may be merged only when its defined acceptance criteria and required evidence are satisfied and authorized branch protections pass.
5. Merge records the exact commit and evidence. Only then may the coordinator update item status to `merged`; “accepted,” “registered,” “verified,” issue closure, CACA passage, and production authorization are distinct state transitions requiring their own evidence and authority.

An integration branch may contain stacked execution PRs only when its base-registered coordinator item is explicitly marked `integration_branch: true`. The integration PR validator checks every changed path against exactly one active work-item lease and requires that lease to list the path's canonical artifact. Once the coordination ledger exists on the base, an integration PR cannot add or edit claims; allocation and status changes use their dedicated PR paths. The first bootstrap PR has no trusted base ledger, so this aggregate check is not enforced by the base-branch workflow until that workflow and ledger are merged. Bootstrap scope therefore remains an explicit integration review responsibility.

### Completeness contract

For every declared release or issue scope, publish a finite inventory and report counts for requirements, artifacts, evidence, owners, and blockers. The acceptance gate fails closed unless every in-scope requirement has a canonical owner, artifact, and applicable verification evidence; every artifact traces back to scope; every dependency resolves; every mandatory criterion is satisfied; and all required independent dispositions exist. Unknown or unbounded scope is not marked complete. The targets of zero overlaps, duplicate IDs/paths, unexplained exact duplicates, orphan requirements/artifacts, unresolved mandatory criteria, and missing required reviews apply only to that declared scope. Absolute global zero-conflict/zero-omission guarantees cannot be established; unknowns and residual risks must remain visible.

## 9. Two-stage reservation and release protocol

A work-item claim must be merged into the current protected base **before implementation begins**. This serializes reservations and makes concurrent agents see the same active-lease inventory.

1. **Allocation PR:** the coordinator adds exactly one `claimed` work item with a unique ID, execution branch, primary agent, dependency list, requirement IDs, acceptance criteria, and exclusive path leases. It may reserve planned artifacts with stable IDs and `status: planned`. The allocation PR uses `allocation_pr_branch`, changes only `registry/coordination.json`, and cannot alter any existing live claim. The coordination check rejects overlap with active base leases. Merge this reservation PR before the worker starts.
2. **Execution PR:** the contributor uses the registered execution branch and only the leased paths. Its base must contain the matching live claim with the same paths. The PR check rejects paths absent from the artifact ledger, unclaimed artifact IDs, unleased paths, missing base claims, and dropped active claims. The contributor does not edit the shared coordination ledger; the coordinator owns that file.
3. **Integration/release PR:** after implementation is reviewed, the coordinator updates the claim through a separate, ledger-only `coordination_pr_branch`. Once authenticated evidence verification is implemented and enabled, terminal states must require every declared acceptance criterion to have a passing reference to verified evidence, no open mandatory blockers, evidenced semantic-dedup review for every mapped artifact, and each required review scope to have an approved independent disposition backed by authenticated evidence. A `closed` state additionally requires closure authority and authenticated closure evidence. The lease releases only when the terminal transition merges.
4. An allocation PR that is stale against new base claims must refresh and pass checks again. GitHub serializes merges to the same ledger; a merge conflict or a failed lease check means reallocation, not force-pushing or proceeding under the stale lease.

A bootstrap PR may introduce the coordination ledger once. The checker treats a missing base ledger as bootstrap only; after it exists, execution PRs without a pre-registered claim fail.

**Current verifier limitation:** the repository does not yet authenticate evidence sources, reviewer identities, or independence claims. A ledger value such as `status: verified`, `independent: true`, or a reviewer ID is an assertion, not authenticated proof. The validator therefore blocks `verified`/`approved` artifact states, approved review dispositions, blocker resolution, lease-releasing handoffs, and every terminal work-item transition until authenticated evidence verification is implemented and enabled. It also compares the full base/head ledger and rejects changes to any work item other than the selected live claim; existing evidence is append-only. Do not mark a work item accepted, merged, or closed through a hand-edited ledger entry.

The coordination workflow runs from the base-branch version and reads the proposed tree as Git objects; it does not execute pull-request code. This protects a check from the same pull request editing its checker. Repository branch rules must require this check and require independent review for changes to the checker or workflow before that trust boundary is effective. The bootstrap pull request that first adds this workflow cannot receive this base-branch check until after the workflow exists on the base branch.
