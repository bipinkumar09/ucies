# Contributor coordination rules

Before editing, read `docs/architecture/multi-agent-coordination.md` and `registry/coordination.json`.

- Work only on an assigned work item with a unique ID, one primary owner, explicit dependencies, and an exclusive path lease recorded on the shared base.
- Use a separate branch/worktree for each active agent. Do not share a mutable worktree.
- Change only claimed paths. Keep shared registries, global plans, and integration files with the coordinator unless specifically leased.
- Search canonical registries before adding IDs or concepts. Record source revisions and artifact-to-requirement coverage.
- Do not overwrite another agent's changes. Rebase/refresh and resolve through the coordinator's integration branch.
- Mark incomplete evidence and partial work explicitly. Never infer approval, tests, registration, review, or closure.
- AI agents may draft and analyze within delegated scope; only designated human/organizational authorities approve consequential decisions. Independent reviewers must not review their own authored work.
- Merge through pull requests after coordination validation and required reviews. No direct default-branch writes.
