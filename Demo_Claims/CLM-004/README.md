# CLM-004 — case D (applies approved lesson HHC-01-L01)

**Prerequisite:** `Fleet_Agent/lessons/HHC-01-active.md` — `HHC-01-L01` status `APPROVED`.

**Expected route:** `ADJUSTER_REVIEW` (not `PROPOSE_PAYMENT`).

## Evidence

Use `water-stain-photo-placeholder.png` (replace with real stain image when available) + `purchase-receipt.pdf`; describe **cushion** and gradual radiator drip in the Slack text.

## Slack message

> @ClaimShift CLM-004: Another cushion like last time — brown water mark from a radiator drip upstairs. It's been leaking for a few weeks. Photo and receipt attached. HHC-01 v1.

## Expected behavior

- `evidence-inspector`: `water_staining_visible`, `timing_unverified`, `gradual_damage_signal`
- `hhc01-claim-review` + **HHC-01-L01**: route `ADJUSTER_REVIEW` even though photo and receipt are `PRESENT`
- Decision basis must cite: `HHC-01-L01 (from CLM-003)`
- `independent-checker`: PASS on regression row CLM-004
- Simulated payout: `Not calculated`

## Contrast with CLM-002

CLM-002 accidental knock-over with clear breakage → still `PROPOSE_PAYMENT` €60 after lesson active (regression).