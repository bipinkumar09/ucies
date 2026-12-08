# 10 — Pilot Test Specifications (ISS-015 closure)

The 10 mandatory pilot tests from plan/03 §5, now with test data, expected outputs and
automation design. Rule: every test must FAIL on a naive build (no integrity enforcement)
and PASS only with the control implemented. A test that passes without its failure case
is rejected (programme risk PR-007).

Test framework: Python `unittest` (project framework decision pending ISS-009; these
specs are framework-agnostic in content, Python in form). Deterministic: no network, no
real external services, no sleeps (project testing rule).

## T1 — Epistemic status enforcement (LAW-003, EC-003)

- **Input:** acquisition request with item lacking epistemic status; item with status
  `SIMULATED` submitted as observation.
- **Expected:** request rejected with reason code; second item quarantined, never reaches
  ACCEPTED_WITHIN_SCOPE.
- **Failure case (must fail naive build):** a build without status validation accepts
  both → test fails. Passes only when acquisition gate exists.
- **Data:** 3 items: no-status, SIMULATED-as-observed, OBSERVED-with-full-fields.
- **Automation:** unit test calling acquisition service directly; assert rejection records.

## T2 — Evidence integrity gate (LAW-006, EC-006)

- **Input:** evidence object missing acquisition method; complete evidence object.
- **Expected:** incomplete rejected before assessment; complete accepted with all fields
  recorded.
- **Failure case:** naive build assesses incomplete evidence → test fails.
- **Automation:** unit test; assert assessment never invoked for incomplete object.

## T3 — Knowledge state machine (spec §8, §10)

- **Input:** sequence of transitions: NEWLY_ACQUIRED→UNDER_ASSESSMENT→VERIFIED→SUPERSEDED;
  plus illegal transition VERIFIED→NEWLY_ACQUIRED.
- **Expected:** legal transitions recorded with owner + timestamp; illegal transition
  rejected; superseded item still retrievable via lineage.
- **Failure case:** naive build allows arbitrary jumps or erases superseded history.
- **Automation:** state-machine unit test with transition table fixture.

## T4 — Decision/execution separation (LAW-034, EC-034)

- **Input:** recommendation object; execution request without authorisation; with
  authorisation.
- **Expected:** unauthorised execution rejected; authorised execution recorded with
  authoriser identity; recommendation never directly mutates state.
- **Failure case:** naive build lets recommendation trigger execution directly.
- **Automation:** integration test across recommendation → authorisation → execution
  services (in-process, stubbed interfaces).

## T5 — Memory class isolation (plan/09 §2, LAW-034)

- **Input:** attempt to join MEM-E and MEM-K at storage layer; legitimate cross-class
  access via governed interface.
- **Expected:** direct cross-class query rejected; interface-mediated access succeeds
  with caller identity recorded.
- **Failure case:** naive build uses one undifferentiated store.
- **Automation:** storage-layer test asserting no cross-class query path exists.

## T6 — Audit supersession (spec §10, LAW-015, EC-015)

- **Input:** record superseded twice; lineage fetch requested.
- **Expected:** full chain returned, never truncated; deleted-looking state shows
  tombstone + lineage, not absence.
- **Failure case:** naive build overwrites and loses history.
- **Automation:** unit test with 3-generation supersession fixture.

## T7 — Reproducibility (LAW-020, EC-020)

- **Input:** pipeline run with all fields; run with model version field stripped.
- **Expected:** complete run record accepted; incomplete run record rejected at write.
- **Failure case:** naive build writes runs without reproduction fields.
- **Automation:** run-record writer test; assert field-completeness validation.

## T8 — Context inheritance (LAW-010, EC-010)

- **Input:** assessment output requested; output reuse attempt as domain-independent.
- **Expected:** output carries context tag; reuse without context fails validation.
- **Failure case:** naive build detaches output from context.
- **Automation:** assessment + reuse test with context fixtures.

## T9 — Canonical uniqueness (LAW-033, EC-033)

- **Input:** two records claiming same ID in different registries.
- **Expected:** CI validator fails; runtime rejects duplicate registration.
- **Failure case:** naive build allows duplicate IDs.
- **Automation:** runs scripts/validate_registries.py against a fixture with a duplicate.

## T10 — Assessment supremacy halt (LAW-030, LAW-036, EC-030/036)

- **Input:** capability operating without a passed gate mapping; constitutional violation
  trigger.
- **Expected:** unregistered-gate capability blocked; violation triggers recorded halt;
  halt lift requires review record.
- **Failure case:** naive build lets ungated capability operate.
- **Automation:** gate-mapping check + halt-restore cycle test.

## Execution rules

- All 10 run in CI on every commit (P4+).
- Each test file: `tests/pilot/test_t0N_*.py`.
- Fixtures: `tests/pilot/fixtures/` (deterministic JSON/YAML, committed).
- A test is CLOSED only when: it fails on the naive reference build AND passes on the
  enforced build AND is wired into CI. Status tracked in Test Registry (registry/test/).
