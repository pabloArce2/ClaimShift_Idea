# Correction → lesson → approval → case D

## Sequence

```mermaid
sequenceDiagram
    participant CS as ClaimShift
    participant SOR as Claim record
    participant ADJ as Adjuster
    participant CUR as claims-curator

    CS->>SOR: agent_proposal
    ADJ->>SOR: correction + reason (confirmed)
    CS->>SOR: lesson_candidate
    CUR->>SOR: read candidates
    CUR->>ADJ: lesson draft PENDING_APPROVAL (#claims-desk)
    ADJ->>CUR: APPROVE_LESSON HHC-01-L01
    CUR->>SOR: lesson active in HHC-01-active.md
    CS->>SOR: CLM-004 cites HHC-01-L01
```

## SoR fields (per claim)

| Field | Set by |
|-------|--------|
| `agent_proposal` | ClaimShift after checker PASS |
| `adjuster_decision` | Human |
| `correction_reason` | Human |
| `lesson_candidate` | ClaimShift on mismatch |
| `lesson_id` | Curator after approval |
| `final_simulated_status` | Human / demo script |

## Approval commands (Slack)

- `APPROVE_LESSON HHC-01-L01` — activates lesson in `lessons/HHC-01-active.md`
- `REJECT_LESSON HHC-01-L01 <reason>` — archives draft

## Demo script C → D

### CLM-003 (case C) — teaches the mistake

1. Run claim **before** `HHC-01-L01` is `APPROVED` (or temporarily set lesson status `PENDING` in `HHC-01-active.md`).
2. Expected **wrong** agent path (for story): photo + receipt → mistaken `PROPOSE_PAYMENT`.
3. Adjuster corrects to `ADJUSTER_REVIEW` with reason in table above.
4. Curator drafts `HHC-01-L01`; adjuster `APPROVE_LESSON`.

### CLM-004 (case D) — proves the loop

1. Set `HHC-01-L01` to `APPROVED`.
2. Similar water-stained cushion, receipt present, gradual-leak description.
3. Expected: `ADJUSTER_REVIEW`, decision basis cites **HHC-01-L01** and CLM-003, payout `Not calculated`.
4. `independent-checker` regression row CLM-004 must PASS.

## Week 10–12 mapping

| Mechanism | Reading |
|-----------|---------|
| Atomic observations, code/policy chooses route | TypeSafe System One (w10) |
| Adjuster approval threshold | Masad self-driving company (w10) |
| Correction → offline lesson, small injected memory | Anthropic agent memory / dreaming (w11) |
| Flag + curator agent | Chase knowledge factory (w12) |
| Honest outcome signal (paid amount, reopen) | Block / Dorsey (w12) |
| Compounding firm learning | Nadella token capital (w10) |