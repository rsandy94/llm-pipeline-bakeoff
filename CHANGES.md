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

## 2026-12-20: post-freeze extractor variant `fenced+repair` (free re-score; headline extractor stays `fenced`)
- `src/extract.py`: new mode `fenced+repair` (in `POST_FREEZE_MODES`, not in `MODES`): same extraction as `fenced`, then quotes any plain
  YAML scalar value containing ': ' (lines whose value is already quoted, a flow collection, a block scalar, an anchor/tag or a comment are untouched).
- `src/score.py` scores it without the post-pass only (adds `repaired_lines` to scored rows); no existing scored number changed.
- `src/analyze.py` writes `results/f5_repair.csv` (parse rate and role accuracy per config vs `fenced`, normal/wide/all) and
  `results/f5_repair_compare.csv` (paired bootstrap vs `fenced`, same method as the other faults). It is NOT added to `headline.csv`,
  so the F5 verdict in `summary.md` is unchanged.
- `src/post_freeze.py` adds a table of how each model writes the table-level description (verbatim unquoted / verbatim quoted / reworded).
- No API calls. A reworded-description rerun (freeze-v2) has NOT been run.

## 2026-12-20: figure polish (no API calls; no data changed; figures regenerated from results/*.csv only)
- `src/figures.py` rewritten for presentation: finding-style titles, larger fonts (readable at 800 px), PNG plus JPEG (quality 92) exports, all at least 1600 px wide.
- fig2 now shows wide tables only (160-300 columns), one panel per model, same axes, solid = 64,000-token cap, dashed = shared 16,384-token cap.
- fig4 shows the generator family `gold` as `reference YAML` (display name only; the CSV is unchanged).
- Titles are computed from the CSVs, not typed. Where the requested wording would have overstated the data, the title was adjusted:
  fig3 reads "20-40 points" (the requested "28-40" holds only for the narrow list; medium is 24-35, broad 20-28);
  fig4 reads "No judge-family bias detected" (absence of a detected effect with 24-25 defects per cell, not proof of none);
  fig1 keeps "Every model wins under some pipeline setting" and its subtitle counts Haiku as one model: Haiku wins 5 of 8 columns,
  always with thinking off; Haiku with thinking on is never first.
- The `freeze-v2` rerun with a reworded description was considered and skipped by decision of the user.

## Author edits to figures.py and added judge_intervals.py
- `src/figures.py` replaced with the author's revision: plain model labels (Luna, Haiku thinking / no thinking, DeepSeek),
  fig1 retitled "First place changes with the pipeline setting" with a fixed subtitle, percent axes, legends moved below plots.
  Presentation only, regenerated from CSV, no frozen inputs or scores changed. The fig1 subtitle text ("n = 144 outputs per
  setup; 24 on wide tables") is hard-coded, not computed from the CSVs.
- `src/judge_intervals.py` added: prints judge preference and agreement with bootstrap/Wilson intervals, split by tables where
  C's output failed to parse vs not. Reads `results/*.csv` only, writes nothing, not part of `tasks.py all`.
- README cost section corrected to the actual run: 2,364 calls, synchronous at list price, $24.68, batch not used.
