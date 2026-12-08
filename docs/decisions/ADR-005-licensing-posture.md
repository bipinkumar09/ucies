# ADR-005 — Licensing posture (ISS-019 closure)

Date: 2026-12-05 · Status: ACCEPTED (provisional; revisable at P8) · Deciders: founder placeholder (ISS-008)

## Context

The programme intends patent protection for specific mechanisms (plan/05). Licensing
posture must be decided before any code is written or any disclosure made, because:
(a) an OSS licence grant can conflict with patent filing strategy, (b) the repo's own
files (registries, plans) are the IP estate and their terms matter.

## Decision

1. **Core platform code (P4+):** proprietary for pilot. No open-source licence is
   granted for the implementation. Rationale: patent strategy requires controlled
   disclosure; OSS grants (even permissive ones) interact with filing timelines.
2. **Planning artefacts (plan/, registry/, docs/):** remain in-repo under the project's
   internal terms. If the programme later chooses defensive publication or open
   publication of the architecture (plan/05 §6 alternatives), that is a separate
   decision with its own record — not a default.
3. **Third-party code:** only permissively licensed code (MIT, Apache-2.0, BSD, ISC,
   0BSD, Unlicense, MPL-2.0, CC0, Zlib) may be adopted, with notices recorded
   (THIRD_PARTY_NOTICES.md). GPL/AGPL/LGPL/SSPL and unlicensed code are excluded.
4. **Patent licensing:** any licence of the patented mechanisms is a future business
   decision; nothing in this ADR grants it.

## Consequences

- Positive: clean IP estate; no licence conflicts with filing strategy.
- Negative: no community contribution path during pilot; accepted deliberately.
- Reversal: OSS posture may be revisited post-P8 with a new ADR, after filings are
  decided (doc 05 §4 step 7).

## Alternatives rejected

- Open-source core from day one: conflicts with patent filing timeline (disclosure
  risk) and with the controlled-pilot scope.
- Silent/undefined posture: would be a governance gap; explicit record required.
