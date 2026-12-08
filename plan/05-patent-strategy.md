# 05 — Patent Strategy (UCIES Ω∞)

> Strategy document, not legal advice. All filings go through qualified patent counsel.
> Goal: protect the genuinely patentable inventions in UCIES Ω∞ while respecting the
> architecture's own honesty rules (no overclaiming, no false completeness).

## 1. Is a "universal intelligence architecture" patentable? — the honest answer

**No, not the architecture as such.** Abstract ideas, mental processes, and mere
informational presentations are excluded in most jurisdictions. A 17-part taxonomy,
a 36-law catalogue, or a "universal intelligence system" described in words is
**not** patent-eligible subject matter on its own.

What **can** be patentable is a **concrete technical solution to a technical problem**
implemented in a machine. So the strategy is: extract the specific mechanisms that are
(a) technical, (b) novel, (c) non-obvious, and (d) enabled — and file on those.

## 2. Candidate inventions (extracted from the architecture)

| # | Candidate invention | Why it may be eligible | Risk |
|---|---|---|---|
| INV-1 | **Epistemic-status enforcement pipeline**: acquisition rejects/flags items lacking an explicit epistemic status, preserving evidence-vs-interpretation and absence-vs-evidence distinctions through a governed state machine | Concrete data-processing mechanism; technical effect = integrity of downstream knowledge | Must show technical effect, not just "good practice" |
| INV-2 | **Decision/authorisation/execution separation with typed authority objects**: recommendations are typed advisory and cannot become actions without a separate governed authority grant | Concrete control-flow mechanism; prevents unauthorised execution | Prior art in IAM/workflow engines; need novel binding |
| INV-3 | **Cross-domain transfer compatibility gate**: knowledge transfer between contexts requires semantic-equivalence + distribution-shift + jurisdiction assessment before transfer | Technical method for validating model/knowledge transfer | Similar to domain-adaptation literature; narrow claims |
| INV-4 | **Append-only governed audit with supersession-preserving knowledge correction**: corrections/withdrawals never erase prior belief history, with integrity hashing | Concrete storage/integrity mechanism | Audit logs are known; novelty in the supersession semantics |
| INV-5 | **Registries-as-code traceability with CI-enforced uniqueness/traceability**: machine-readable registries where duplicate ownership or broken REQ→test traces fail the build | Concrete software-engineering mechanism | DevOps tooling is crowded; needs a specific technical effect |

**Recommendation:** file on INV-1, INV-2 and INV-4 first (strongest technical character);
hold INV-3 and INV-5 pending the prior-art search (doc 04 §6).

## 3. Patentability checklist (per candidate)

1. **Technical character** — does it solve a technical problem by technical means? (yes for the 5 above, if framed as data-integrity/control mechanisms).
2. **Novelty** — prior-art search (scientific + patent + regulatory) must show no single document discloses it.
3. **Non-obviousness** — would a skilled engineer find it obvious from the prior art? Frame claims around the specific mechanism, not the goal.
4. **Enablement/sufficiency** — the spec must describe implementation in enough detail to enable a skilled person; this is why P2–P4 artefacts matter.
5. **Claim drafting** — method + system + computer-readable-medium claims; avoid pure "information presentation" claims.

## 4. Prosecution plan

| Step | Action | Owner | Timing |
|---|---|---|---|
| 1 | Inventorship workshop: name every real contributor per invention | Founder + counsel | Before P2 freeze |
| 2 | Assignment/ownership agreement: confirm founder owns or has assigned rights | Counsel | Before P2 freeze |
| 3 | Prior-art search (shared with CACA §22.2 item 14) | Counsel + researcher | P2 |
| 4 | Internal technical disclosure (per invention, template below) | Founder | P2–P3 |
| 5 | Filing decision: file / publish-as-defensive / keep-trade-secret | Founder + counsel | P3 |
| 6 | File priority applications (provisional or PCT) | Counsel | Before any public disclosure |
| 7 | National/regional phase & continuation strategy | Counsel | +12/+18 months |

**Critical timing rule:** patent rights are usually lost by public disclosure. The
architecture page (`index.html`) and this repo are **internal** until filings are made.
Do not publish, open-source, or present publicly before step 6 — or convert the public
material into a defensive publication deliberately.

## 5. Internal technical disclosure template

```
Invention title:
Inventors (real names, contribution per person):
Technical field:
Background / problem (technical, not business):
Summary of the mechanism (how it works, step by step):
Drawings / flow / data-structure diagrams:
Why it is novel over closest prior art (cite the search):
Why it is non-obvious:
Enablement detail (what a skilled person must be able to build):
Alternative embodiments:
Known closest prior art (from search):
```

## 6. Alternatives to patenting (decide per invention)

- **Defensive publication** — publish to establish prior art against others; cheap, no enforcement right.
- **Trade secret** — keep the mechanism internal (works only if not publicly disclosed and reverse-engineering is hard).
- **Open-source with licence** — for non-core mechanisms; forfeits patent rights on the disclosed part.
- **Copyright/trademark** — protects the *expression* (docs, name "UCIES Ω∞") not the idea; cheap and worth doing regardless.

## 7. What is explicitly NOT pursued

- No patent on the "universal intelligence" concept, the 36-law catalogue, or the
  architecture diagram as such (not eligible; filing would waste money and could
  contaminate the estate with unenforceable claims).
- No claim that CACA has approved anything — matches the architecture's own qualification.

## 8. Budget & risk honesty

- Filings cost real money (drafting + filing + prosecution per jurisdiction). Decide
  jurisdiction scope (e.g. US + EPO + one APAC) at step 6, not by default.
- AI/software patents face eligibility hurdles (Alice/Mayo in the US; COMGIK/Art. 52 EPO).
  The mechanism-framing in §2 exists specifically to survive that scrutiny — but no
  outcome is guaranteed.
