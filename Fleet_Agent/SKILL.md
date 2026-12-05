---
name: hhc01-claim-review
description: Use when reviewing a fictional ClaimShift household contents claim under demo policy HHC-01 version 1.
---

# Fleet skill location

This file is an index for the hand-in. The canonical policy skill is:

**`Fleet_Agent/skills/hhc01-claim-review/SKILL.md`**

Fleet stores each skill in its own folder (`memories/skills/<skill-name>`), and only a skill's `name` and `description` are loaded until the skill is used. Install every folder below as a separate skill, including its resource files.

## All seven skills (install each in Fleet)

| Order | Skill | Path | Resource files |
|---|---|---|---|
| 1 | claim-intake | `skills/claim-intake/SKILL.md` | — |
| 2 and 4 | escalation-gate | `skills/escalation-gate/SKILL.md` | `stop_checks.json` |
| 3 | evidence-inspector | `skills/evidence-inspector/SKILL.md` | `system_one_checks.json` |
| 5 | hhc01-claim-review | `skills/hhc01-claim-review/SKILL.md` | `HHC-01-active.md` (the lessons) |
| 6 | independent-checker | `skills/independent-checker/SKILL.md` | — |
| scheduled | claims-curator | `skills/claims-curator/SKILL.md` | — |
| scheduled | desk-digest | `skills/desk-digest/SKILL.md` | — |

Lessons: `skills/hhc01-claim-review/HHC-01-active.md`. Learning loop: `Learning_Loop.md`. Policy text: `DEMO_POLICY.md`.
