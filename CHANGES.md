# CHANGES

Pre-pilot design changes (before `freeze-v1`; nothing here was tuned on model scores).

## 2026-12-19: rebalance keyword-bearing measures (STOP 1)
First schema draft had 78-93% of true measures dodging every post-pass keyword list, so the F2 post-pass
would have flipped nearly all measures for every model alike. Added 22 keyword-bearing measures per domain to
`src/gen_schemas.py` so the three lists give a graded effect.
Share of true measures dodging each list: narrow 93% -> 76%, medium 85% -> 62%, broad 78% -> 43%.
Dimensions containing keywords: narrow 9%, medium 16%, broad 23%.
