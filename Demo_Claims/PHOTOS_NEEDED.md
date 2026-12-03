# Demo photo status

The lamp photo in [CLM-002](CLM-002/damage-photo.png) and the priority photos for CLM-003, CLM-004, CLM-006 and CLM-012 are present. All five are synthetic demo assets; the four new photos were AI-generated on 3 December 2026. Do not present them as real customer evidence. CLM-009 and CLM-010 remain optional photo gaps for a longer live demo.

The local tests do not need photos: each `claim.json` contains the typed answers a model should give. The photos matter for the **live Fleet run**; the typed fixture answers remain the source of truth for local routing tests.

## Priority 1: the learning-loop demo (complete)

| Claim | Save as | The photo must show |
|---|---|---|
| CLM-003 | `CLM-003/damage-photo.png` | A light linen sofa cushion with a large brownish water tide-mark stain, on a sofa, in daylight |
| CLM-004 | `CLM-004/damage-photo.png` | A wool area rug with a dark water tide mark across one corner |
| CLM-012 | `CLM-012/damage-photo.png` | A cotton flat-weave rug with a fresh wet stain, an overturned vase and a few flowers beside it |

## Priority 2: other live claims (CLM-006 complete; CLM-009/010 optional)

| Claim | Save as | The photo must show |
|---|---|---|
| CLM-006 | `CLM-006/damage-photo.png` | A stainless-steel espresso machine with a cracked water tank and drip tray |
| CLM-010 | `CLM-010/damage-photo.png` | A stoneware mug broken into a few pieces |
| CLM-009 | `CLM-009/damage-photo.png` | A shattered ceramic serving bowl on a floor |

## How to make them

- **Stage them.** For example, put a wet tea bag on an old cushion and photograph it. This is the simplest option and clearly fictional.
- **Or generate them** with an image model. Example prompt: *"Smartphone photo, daylight, of a light beige linen sofa cushion on a grey sofa with a large irregular brown water tide-mark stain in the middle, realistic, no text, no people."* Say in the deck that the demo images are generated.
- Use them only for this fictional demo.

## After adding a photo

1. Remove `damage-photo.png` from `missing_assets` in that claim's `claim.json`.
2. Run `python3 -m engine docs` to refresh the READMEs.
3. Run `python3 -m unittest discover -s tests`; the attachment test now checks the file exists.

For the fixture-only claims (CLM-014, CLM-016–CLM-018, CLM-020–CLM-022), also remove `purchase-receipt.pdf` from `missing_assets` and run `python3 scripts/make_receipts.py CLM-0xx` to generate a fictional receipt.
