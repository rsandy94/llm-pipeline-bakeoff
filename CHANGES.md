# CHANGES

Pre-pilot design changes (before `freeze-v1`; nothing here was tuned on model scores).

## 2026-12-19: rebalance keyword-bearing measures (STOP 1)
First schema draft had 78-93% of true measures dodging every post-pass keyword list, so the F2 post-pass
would have flipped nearly all measures for every model alike. Added 22 keyword-bearing measures per domain to
`src/gen_schemas.py` so the three lists give a graded effect.
Share of true measures dodging each list: narrow 93% -> 76%, medium 85% -> 62%, broad 78% -> 43%.
Dimensions containing keywords: narrow 9%, medium 16%, broad 23%.

## 2026-12-20: post-run reporting addition (no rerun needed)
After the full run on `freeze-v1`, C's headline score (0.667) was found to be driven by YAML parse failures on ordinary
tables: the table description in the schema comment contains ": " (`Synthetic retail table: carts.`), and models that copy
it unquoted produce invalid YAML. Failures on ordinary tables: C 48/120, A 6/120, B 3/120, B- 0/120.
Decision (user): keep the `freeze-v1` results as the primary run and report this transparently.
Change made: added a `parse_error` column to the scored rows and a `parse_failures.csv` table to the analysis.
No prompt, schema, config, extraction rule, edit case or scored number changed, so no rerun. An optional
reworded-description replication (freeze-v2) remains possible and would be reported separately.
