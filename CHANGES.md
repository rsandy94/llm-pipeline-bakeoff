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

## 2026-12-20: post-freeze analysis (no API calls; frozen prompts, schemas, keyword lists, extraction rules and config untouched)
Everything below is computed from cached responses. No scored generation number changed; no rerun.
1. `src/post_freeze.py` (new), run by `python tasks.py all` before `analyze`:
   - `results/f2_by_role.csv`: F2 correct->wrong and wrong->correct changes by the column's TRUE role, per keyword list and config.
   - `results/parse_failure_causes.md`: raw failure examples, cause classes, failure rate by whether the table description contains ": ", schema facts.
   - `results/a_truncation_tails.md`: last 40 lines of A's generous-cap truncations plus a repetition check.
2. `results/b_thinking_estimate.csv` (new) and extra columns `est_thinking_tokens`, `est_thinking_n_pairs`,
   `est_thinking_is_lower_bound` on B rows of `results/f1_truncation.csv`: estimate = output_tokens(B) - output_tokens(B-) on the
   same table, cap and repeat. An ESTIMATE (Haiku usage has no thinking field); a lower bound when B was truncated.
3. Winner columns in `headline.csv` and `f4_judge_winner.csv` now report `tie` when the top scores are equal (previously the
   alphabetically first config was picked). Effect: F3 baseline winners were shown as `A` and are now `tie`. A tie broken or created
   is not counted as a winner change in `summary.md`. `p_winner_flip` (bootstrap argmax) is unchanged and still breaks exact ties arbitrarily, so it is not meaningful for F3.
4. `results/f4_position_bias.csv` (new): share of DECISIVE (non-tie) pairwise verdicts that picked the first-shown output, with Wilson 95% CIs, per judge, per judge x pair, and overall.
5. `claims.md` gained rows for the new numbers; `tests/test_core.py` gained a tie test.
