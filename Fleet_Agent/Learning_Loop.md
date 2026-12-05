# Learning loop: correction → lesson → approval → changed behaviour

ClaimShift improves when real work shows it a mistake. An adjuster's correction becomes a narrow, reviewed lesson. The proof is a claim that **changes route** once the lesson is approved, while nearby claims stay the same.

## Sequence

```mermaid
sequenceDiagram
    participant CS as ClaimShift
    participant SOR as Claim record
    participant ADJ as Adjuster
    participant CUR as claims-curator
    participant MEM as Fleet memory

    CS->>SOR: proposal (CLM-003: PROPOSE_PAYMENT €25)
    ADJ->>SOR: CORRECTION → ADJUSTER_REVIEW + reason
    CS->>SOR: lesson_candidate (confirmed)
    Note over CUR: 22:00 UTC or "@ClaimShift review lessons"
    CUR->>SOR: read candidates + traces
    CUR->>ADJ: HHC-01-L01 draft, PENDING_APPROVAL (no memory edit)
    ADJ->>CS: APPROVE_LESSON HHC-01-L01
    CS->>MEM: status APPROVED + line in AGENTS.md index
    MEM->>ADJ: Fleet asks: approve memory edit?
    ADJ->>MEM: Approve (second gate)
    CS->>SOR: replay regression set, post before/after
    CS->>SOR: CLM-004 now ADJUSTER_REVIEW citing L01
```

## Two human gates, and a scheduled run that never blocks

1. **`APPROVE_LESSON <id>`** in Slack: an adjuster agrees with the lesson's content.
2. **Fleet's memory-edit approval** (on by default): a person approves the actual file change.

The nightly curator only *drafts* in Slack. Fleet's docs warn that a scheduled run needing memory approval pauses until someone approves, so ClaimShift never edits memory on a schedule. Activation happens in the interactive run that the adjuster's `APPROVE_LESSON` starts.

## Where the lesson lives

| Layer | File | Loaded |
|---|---|---|
| Raw record | Claim records (`claim_record_*` or `RECORD:` blocks in Slack) | On demand |
| Candidate notes | `lesson_candidate` entries on each corrected claim | By the curator |
| Lesson details | `skills/hhc01-claim-review/HHC-01-active.md` (trigger, instruction, scope, source) | When routing |
| Small index | *Active lessons* section of `AGENTS.md` | **Every run** (Fleet inserts AGENTS.md into the system prompt) |

## Demo script

| Step | Claim | Lesson state | Expected |
|---|---|---|---|
| 1 | CLM-004 | PENDING | `PROPOSE_PAYMENT` €100 |
| 2 | CLM-003 | PENDING | `PROPOSE_PAYMENT` €25 → adjuster posts the correction |
| 3 | `@ClaimShift review lessons` | → draft | HHC-01-L01 posted as `PENDING_APPROVAL` |
| 4 | `APPROVE_LESSON HHC-01-L01` + memory approval | → APPROVED | Index line added; regression table posted |
| 5 | CLM-004 again | APPROVED | `ADJUSTER_REVIEW (LESSON:HHC-01-L01)`: **same claim, new route** |
| 6 | CLM-012 | APPROVED | Still `PROPOSE_PAYMENT` €70: the lesson does not over-reach |
| 7 | CLM-002 | APPROVED | Still `PROPOSE_PAYMENT` €60 |

In the project repository, `python3 -m engine replay` prints the same comparison and the test suite asserts it. For the local engine, each new lesson also needs its trigger added to `engine/lessons.py` (a few lines, written in check answers).

## Measuring whether the loop helps

A lesson is good if it lowers overrides without raising errors elsewhere. The digest tracks:

| Signal | Source | What it tells you |
|---|---|---|
| Override rate | Proposal vs adjuster decision on each record | Falling → the desk is learning; rising → a lesson is needed or wrong |
| Regression replay | Fixed set in `config.json` | A new lesson did not break claims that were right |
| Payout formula errors | Independent checker | Should stay at 0: arithmetic is code, not judgement |
| Reopened claims and appeals | Final status on each record | Whether a decision held up later: the honest outcome signal |
| Time to first response, time to decision | Record timestamps | The customer-facing value |

## Mapping to the readings

See `Readings_Map.md` in the project repository for the full map. In short: agents flag and a curator updates (LangChain's knowledge factory); memory is consolidated offline and people approve what is injected (Anthropic's agent memory); the firm owns its learning loop independent of any one model (Nadella); and the record of corrections becomes the company's intelligence instead of a management layer (Dorsey).
