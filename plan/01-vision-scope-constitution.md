# 01 — Vision, Scope & Constitutional Compliance

## 1. Product vision

UCIES Ω∞ is a **universal, domain-independent intelligence infrastructure**: a software
platform that acquires information, discovers unknowns, understands context, evaluates
evidence, constructs knowledge, reasons, learns, measures improvement, adapts and evolves —
across authorised entities, systems, domains and environments.

It is **not** a single application. It is three things delivered in sequence:

1. **A governed reference architecture** (already drafted — `index.html`, 17 parts, 34 sections).
2. **A working platform** — starting with a bounded pilot (P5) covering the full 14-stage
   information-to-evolution lifecycle for one real domain (UJIS as the first domain tenant).
3. **An assessed and, where eligible, protected IP estate** (CACA approval + patent filings).

## 2. Scope

### 2.1 In scope (Phase 0–9 horizon)

- The 5 primary processes (Acquisition, Evaluation, Learning, Improvement, Evolution).
- The 35-capability catalogue (as *catalogue entries*, not as 35 services).
- The 12 service families — implemented **once**, per the ownership rule, exposed by governed contracts.
- The 20-layer reference model as the architectural responsibility map (L0–L19).
- The 18 mandatory registries (doc 02) — the backbone of traceability.
- Epistemic status model, knowledge lifecycle states, decision/execution/authorisation split.
- CACA framework (8 principles, 15 areas, 16 gates) executed against the actual artefacts.
- Domain integration contract — first applied to UJIS.

### 2.2 Explicitly out of scope (for the baseline; governed extensibility later)

- Constitutional amendments (UCOS authority only — Rule 7, A7 level).
- Autonomous execution of unauthorised actions (A4 ceiling in pilot; A5+ post-assessment).
- Inter-planetary / interstellar operating scopes — extensibility placeholders only,
  never advertised as operational capability (the architecture itself says so).
- Replacing domain authority: UCIES never owns UJIS legal logic, healthcare decisions, etc.
- Any claim that CACA has verified UCOS/UJIS repositories — that verification **is** the work.

### 2.3 Success criteria for the whole programme

| Horizon | Criterion |
|---|---|
| Design | Architecture approved baseline: all 16 CACA gates passed or formally excepted |
| Pilot (P5) | All 10 mandatory pilot tests pass (doc 03 §4), including failure tests |
| Domain (P6) | UJIS integration demonstrated within declared boundaries |
| Legal | Patent applications filed for all eligible inventions; non-eligible ones published as defensive prior art |

## 3. Constitutional compliance plan

Each of the 10 mandatory constitutional rules → how the implementation satisfies it:

| # | Rule | Implementation mechanism |
|---|---|---|
| 1 | UCOS is highest authority | UCOS registry namespace reserved read-only; UCIES cannot write constitutional records |
| 2 | UCIES within UCOS boundaries | Every UCIES service call passes through UCOS-governed identity/authorisation layer |
| 3 | Domains own domain knowledge | Domain tenant model: domain knowledge stores are domain-owned; UCIES holds only governed views |
| 4 | One canonical owner | Ownership Registry; CI check rejects duplicate owners (doc 02 §3) |
| 5 | Reuse ≠ ownership transfer | Capability contracts declare `owner` + `consumers`; consumers get read/use, not authorship |
| 6 | Intelligence ≠ authority | Recommendation objects are typed `advisory`; decision/authorisation/execution are separate services with separate authority scopes |
| 7 | No unilateral constitution change | Architecture Registry entries for L0 are write-protected outside UCOS process |
| 8 | Traceable, auditable, governed | Append-only audit log on every state transition; Change Registry; no in-place mutation of governed records |
| 9 | Legal/privacy/security constraints | Policy Registry + exception gate: a capability cannot activate without applicable policies approved |
| 10 | Spec ≠ implementation | Architecture Registry links every REQ to *code repository paths + test IDs*, not to documents |

## 4. Stakeholders & governance roles

| Role | Responsibility | Owner of |
|---|---|---|
| Constitutional authority (UCOS) | Constitution, laws, precedence rules | UCOS |
| Architecture authority | Baseline approval, layer model | CACA-approved body |
| Capability owners (one per capability) | Spec, tests, exclusions | Designated per CAP-xxx |
| Service owners (one per SVC family) | Contract, SLI/SLO, retirement | Designated per SVC-xxx |
| Domain owners (e.g. UJIS) | Domain logic, domain authority | Domain systems |
| Assurance (CACA) | Gates, independent review | CACA |
| Patent counsel + inventor group | Filings, inventorship | External counsel + founder |

**Open item O-01:** actual human and organizational authority assignments for UCOS, UJIS
and CACA bodies must be verified by the owner before P0 close. The identity classes and
role schema are now documented; no person or organization has been assigned here.

**Source reconciliation note (ISS-021):** the current repository now contains the UCIES
planning suite, but no canonical UCOS/UJIS repositories were identified. `index.html`
§29.1 describes UJIS as jurisdictional/legal/judicial intelligence; the referenced prior
conversation describes UJIS as Jyotish. This is an unresolved identity conflict, not a
decision to merge the two meanings. The source owner must confirm the intended system and
provide canonical repository revisions before P0/P6 integration claims are made.

## 5. Assumptions & limitations (no false completeness)

- The UCIES spec (`index.html`) is a *proposed baseline*, not an approved one; planning here
  treats it as the working design of record until CACA completes.
- No UCOS/UJIS repositories were available during planning; integration contracts are
  specified from the architecture text and must be reconciled when the repos exist.
- This is a software programme plan; legal advice on patent matters comes from qualified
  counsel (doc 05 is strategy, not legal advice).
