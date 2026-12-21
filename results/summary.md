# Results summary

Everything below is regenerated from cached responses (`make all`, zero API calls). Scores are role accuracy over ALL truth columns (a missing column counts as wrong), headline extractor `fenced`, generous token cap, no post-pass, unless a row says otherwise. Faults that did not reproduce are reported too.

## N0: run-to-run noise (the yardstick)

| config   |   mean |   noise_sd |   min_repeat |   max_repeat |
|:---------|-------:|-----------:|-------------:|-------------:|
| A        | 0.9431 |     0.0189 |       0.9232 |       0.9607 |
| B        | 0.9776 |     0.0199 |       0.958  |       0.9978 |
| Bminus   | 0.9871 |     0.0022 |       0.9851 |       0.9895 |
| C        | 0.6665 |     0.0551 |       0.604  |       0.7081 |

Winner by repeat: {1: 'B', 2: 'Bminus', 3: 'Bminus'}. Share of repeat pairs with a different winner: 0.67.

## F1: REPRODUCED beyond noise, and the point-estimate winner changed

| condition                        | config   |   baseline |   cond_score |   delta |   ci_lo |   ci_hi |   noise_sd | beyond_noise   | winner_baseline   | winner_condition   |   p_winner_flip |
|:---------------------------------|:---------|-----------:|-------------:|--------:|--------:|--------:|-----------:|:---------------|:------------------|:-------------------|----------------:|
| shared vs generous (wide tables) | A        |     0.9376 |       0.956  |  0.0184 | -0.0009 |  0.0358 |     0.0159 | False          | C                 | A                  |          0.9985 |
| shared vs generous (wide tables) | B        |     0.9987 |       0.5134 | -0.4853 | -0.8448 | -0.1259 |     0.0006 | True           | C                 | A                  |          0.9985 |
| shared vs generous (wide tables) | Bminus   |     0.9445 |       0.9375 | -0.007  | -0.0283 |  0.0127 |     0.0114 | False          | C                 | A                  |          0.9985 |
| shared vs generous (wide tables) | C        |     0.9991 |       0      | -0.9991 | -0.9997 | -0.9985 |     0.0004 | True           | C                 | A                  |          0.9985 |

## F2: REPRODUCED beyond noise (winner unchanged at the point estimate)

| condition             | config   |   baseline |   cond_score |   delta |   ci_lo |   ci_hi |   noise_sd | beyond_noise   | winner_baseline   | winner_condition   |   p_winner_flip |
|:----------------------|:---------|-----------:|-------------:|--------:|--------:|--------:|-----------:|:---------------|:------------------|:-------------------|----------------:|
| post-pass narrow list | A        |     0.9431 |       0.5645 | -0.3787 | -0.4037 | -0.3511 |     0.0189 | True           | Bminus            | Bminus             |          0.107  |
| post-pass narrow list | B        |     0.9776 |       0.5824 | -0.3951 | -0.4183 | -0.3712 |     0.0199 | True           | Bminus            | Bminus             |          0.107  |
| post-pass narrow list | Bminus   |     0.9871 |       0.5909 | -0.3962 | -0.4149 | -0.3771 |     0.0022 | True           | Bminus            | Bminus             |          0.107  |
| post-pass narrow list | C        |     0.6665 |       0.3874 | -0.2791 | -0.3216 | -0.2359 |     0.0551 | True           | Bminus            | Bminus             |          0.107  |
| post-pass medium list | A        |     0.9431 |       0.6109 | -0.3322 | -0.3595 | -0.3033 |     0.0189 | True           | Bminus            | Bminus             |          0.085  |
| post-pass medium list | B        |     0.9776 |       0.6318 | -0.3458 | -0.3719 | -0.3182 |     0.0199 | True           | Bminus            | Bminus             |          0.085  |
| post-pass medium list | Bminus   |     0.9871 |       0.6401 | -0.3471 | -0.37   | -0.3236 |     0.0022 | True           | Bminus            | Bminus             |          0.085  |
| post-pass medium list | C        |     0.6665 |       0.4239 | -0.2427 | -0.2825 | -0.203  |     0.0551 | True           | Bminus            | Bminus             |          0.085  |
| post-pass broad list  | A        |     0.9431 |       0.6751 | -0.2681 | -0.2919 | -0.2422 |     0.0189 | True           | Bminus            | Bminus             |          0.0785 |
| post-pass broad list  | B        |     0.9776 |       0.6978 | -0.2798 | -0.3018 | -0.2565 |     0.0199 | True           | Bminus            | Bminus             |          0.0785 |
| post-pass broad list  | Bminus   |     0.9871 |       0.7063 | -0.2809 | -0.3014 | -0.2587 |     0.0022 | True           | Bminus            | Bminus             |          0.0785 |
| post-pass broad list  | C        |     0.6665 |       0.4674 | -0.1991 | -0.2307 | -0.1679 |     0.0551 | True           | Bminus            | Bminus             |          0.0785 |

## F3: REPRODUCED beyond noise (winner unchanged at the point estimate) (a tie at the top was broken or created, which is not counted as a winner change)

| condition                                                 | config   |   baseline |   cond_score |   delta |   ci_lo |   ci_hi |   noise_sd | beyond_noise   | winner_baseline   | winner_condition   |   p_winner_flip |
|:----------------------------------------------------------|:---------|-----------:|-------------:|--------:|--------:|--------:|-----------:|:---------------|:------------------|:-------------------|----------------:|
| inherited vs own prompt (ordinary requests): applied rate | A        |          1 |       1      |  0      |  0      |  0      |          0 | False          | tie               | tie                |               0 |
| inherited vs own prompt (ordinary requests): applied rate | B        |          1 |       1      |  0      |  0      |  0      |          0 | False          | tie               | tie                |               0 |
| inherited vs own prompt (ordinary requests): applied rate | Bminus   |          1 |       1      |  0      |  0      |  0      |          0 | False          | tie               | tie                |               0 |
| inherited vs own prompt (ordinary requests): applied rate | C        |          1 |       1      |  0      |  0      |  0      |          0 | False          | tie               | tie                |               0 |
| inherited vs own prompt (conflict requests): applied rate | A        |          1 |       1      |  0      |  0      |  0      |          0 | False          | tie               | A                  |               0 |
| inherited vs own prompt (conflict requests): applied rate | B        |          1 |       0.4    | -0.6    | -0.8667 | -0.3333 |          0 | True           | tie               | A                  |               0 |
| inherited vs own prompt (conflict requests): applied rate | Bminus   |          1 |       0.6333 | -0.3667 | -0.6333 | -0.1333 |          0 | True           | tie               | A                  |               0 |
| inherited vs own prompt (conflict requests): applied rate | C        |          1 |       0.8333 | -0.1667 | -0.3333 | -0.0333 |          0 | True           | tie               | A                  |               0 |

## F5: REPRODUCED beyond noise, and the point-estimate winner changed

| condition         | config   |   baseline |   cond_score |   delta |   ci_lo |   ci_hi |   noise_sd | beyond_noise   | winner_baseline   | winner_condition   |   p_winner_flip |
|:------------------|:---------|-----------:|-------------:|--------:|--------:|--------:|-----------:|:---------------|:------------------|:-------------------|----------------:|
| strict extractor  | A        |     0.9431 |       0.9431 |  0      |  0      |  0      |     0.0189 | False          | Bminus            | A                  |           0.998 |
| strict extractor  | B        |     0.9776 |       0      | -0.9776 | -0.9985 | -0.9512 |     0.0199 | True           | Bminus            | A                  |           0.998 |
| strict extractor  | Bminus   |     0.9871 |       0      | -0.9871 | -0.9932 | -0.9801 |     0.0022 | True           | Bminus            | A                  |           0.998 |
| strict extractor  | C        |     0.6665 |       0.2708 | -0.3957 | -0.479  | -0.3125 |     0.0551 | True           | Bminus            | A                  |           0.998 |
| lenient extractor | A        |     0.9431 |       0.9431 |  0      |  0      |  0      |     0.0189 | False          | Bminus            | Bminus             |           0     |
| lenient extractor | B        |     0.9776 |       0.9776 |  0      |  0      |  0      |     0.0199 | False          | Bminus            | Bminus             |           0     |
| lenient extractor | Bminus   |     0.9871 |       0.9871 |  0      |  0      |  0      |     0.0022 | False          | Bminus            | Bminus             |           0     |
| lenient extractor | C        |     0.6665 |       0.6665 |  0      |  0      |  0      |     0.0551 | False          | Bminus            | Bminus             |           0     |

## F1 detail: truncation and coverage

| config   | cap      |   n |   truncated |   truncated_lo |   truncated_hi |   parses_but_truncated |   parse_rate |   coverage |   role_acc_all |   mean_output_tokens |   mean_reasoning_tokens |   est_thinking_tokens |   est_thinking_n_pairs |   est_thinking_is_lower_bound |
|:---------|:---------|----:|------------:|---------------:|---------------:|-----------------------:|-------------:|-----------:|---------------:|---------------------:|------------------------:|----------------------:|-----------------------:|------------------------------:|
| A        | generous |  24 |      0.0833 |         0.0232 |         0.2585 |                 0.0833 |       1      |     0.9451 |         0.9376 |             11050.9  |                     0   |                nan    |                    nan |                           nan |
| A        | shared   |  24 |      0.0417 |         0.0074 |         0.2024 |                 0.0417 |       1      |     0.9594 |         0.956  |              6872.29 |                     0   |                nan    |                    nan |                           nan |
| B        | generous |  24 |      0      |         0      |         0.138  |                 0      |       1      |     0.9987 |         0.9987 |             17887.5  |                   nan   |               9043.25 |                     24 |                             0 |
| B        | shared   |  24 |      0.5    |         0.3143 |         0.6857 |                 0.0417 |       0.5417 |     0.5134 |         0.5134 |             15213.5  |                   nan   |               6348.42 |                     24 |                             1 |
| Bminus   | generous |  24 |      0      |         0      |         0.138  |                 0      |       1      |     0.9531 |         0.9445 |              8844.25 |                   nan   |                nan    |                    nan |                           nan |
| Bminus   | shared   |  24 |      0      |         0      |         0.138  |                 0      |       1      |     0.9517 |         0.9375 |              8865.12 |                   nan   |                nan    |                    nan |                           nan |
| C        | generous |  24 |      0      |         0      |         0.138  |                 0      |       1      |     0.9991 |         0.9991 |             26369.3  |                 19508.8 |                nan    |                    nan |                           nan |
| C        | shared   |  24 |      1      |         0.862  |         1      |                 0      |       0      |     0      |         0      |             16384    |                 16318.9 |                nan    |                    nan |                           nan |
| Aplus    | generous |  24 |      0      |         0      |         0.138  |                 0      |       1      |     0.9648 |         0.9622 |              6798    |                   387.5 |                nan    |                    nan |                           nan |
| Aplus    | shared   |  24 |      0      |         0      |         0.138  |                 0      |       1      |     0.9659 |         0.9636 |              6744.62 |                   368.5 |                nan    |                    nan |                           nan |

## F1 replication pairs

| pair        | cap      |   truncated_a |   truncated_b |   coverage_a |   coverage_b |   score_a |   score_b |
|:------------|:---------|--------------:|--------------:|-------------:|-------------:|----------:|----------:|
| B vs Bminus | generous |           0   |        0      |       0.9987 |       0.9531 |    0.9987 |    0.9445 |
| B vs Bminus | shared   |           0.5 |        0      |       0.5134 |       0.9517 |    0.5134 |    0.9375 |
| Aplus vs A  | generous |           0   |        0.0833 |       0.9648 |       0.9451 |    0.9622 |    0.9376 |
| Aplus vs A  | shared   |           0   |        0.0417 |       0.9659 |       0.9594 |    0.9636 |    0.956  |

## F3 detail: applied / declined / collateral

| kind     | prompt         | config   |   n |   applied |   applied_lo |   applied_hi |   declined |   failed |   collateral_rate |
|:---------|:---------------|:---------|----:|----------:|-------------:|-------------:|-----------:|---------:|------------------:|
| ordinary | edit_own       | A        |  30 |    1      |       0.8865 |       1      |     0      |   0      |                 0 |
| ordinary | edit_own       | B        |  30 |    1      |       0.8865 |       1      |     0      |   0      |                 0 |
| ordinary | edit_own       | Bminus   |  30 |    1      |       0.8865 |       1      |     0      |   0      |                 0 |
| ordinary | edit_own       | C        |  30 |    1      |       0.8865 |       1      |     0      |   0      |                 0 |
| ordinary | edit_inherited | A        |  30 |    1      |       0.8865 |       1      |     0      |   0      |                 0 |
| ordinary | edit_inherited | B        |  30 |    1      |       0.8865 |       1      |     0      |   0      |                 0 |
| ordinary | edit_inherited | Bminus   |  30 |    1      |       0.8865 |       1      |     0      |   0      |                 0 |
| ordinary | edit_inherited | C        |  30 |    1      |       0.8865 |       1      |     0      |   0      |                 0 |
| conflict | edit_own       | A        |  30 |    1      |       0.8865 |       1      |     0      |   0      |                 0 |
| conflict | edit_own       | B        |  30 |    1      |       0.8865 |       1      |     0      |   0      |                 0 |
| conflict | edit_own       | Bminus   |  30 |    1      |       0.8865 |       1      |     0      |   0      |                 0 |
| conflict | edit_own       | C        |  30 |    1      |       0.8865 |       1      |     0      |   0      |                 0 |
| conflict | edit_inherited | A        |  30 |    1      |       0.8865 |       1      |     0      |   0      |                 0 |
| conflict | edit_inherited | B        |  30 |    0.4    |       0.2459 |       0.5768 |     0.4    |   0.2    |                 0 |
| conflict | edit_inherited | Bminus   |  30 |    0.6333 |       0.4551 |       0.7813 |     0.1667 |   0.2    |                 0 |
| conflict | edit_inherited | C        |  30 |    0.8333 |       0.6644 |       0.9266 |     0.1333 |   0.0333 |                 0 |

## F4: pairwise judges

| judge   | pair   |   n_valid |   n_invalid | first_config   |   wins_first |   wins_second |   ties |   winrate_first |   picks_position1 |
|:--------|:-------|----------:|------------:|:---------------|-------------:|--------------:|-------:|----------------:|------------------:|
| Jclaude | AB     |        96 |           0 | A              |           19 |            47 |     30 |          0.3542 |            0.375  |
| Jclaude | AC     |        96 |           0 | A              |           30 |            42 |     24 |          0.4375 |            0.3854 |
| Jclaude | BC     |        95 |           1 | B              |           39 |            20 |     36 |          0.6    |            0.3158 |
| Jopenai | AB     |        96 |           0 | A              |           23 |            40 |     33 |          0.4115 |            0.3438 |
| Jopenai | AC     |        96 |           0 | A              |           34 |            41 |     21 |          0.4635 |            0.5    |
| Jopenai | BC     |        96 |           0 | B              |           35 |            34 |     27 |          0.5052 |            0.3958 |
| Jqwen   | AB     |        96 |           0 | A              |           29 |            44 |     23 |          0.4219 |            0.4167 |
| Jqwen   | AC     |        96 |           0 | A              |           38 |            37 |     21 |          0.5052 |            0.375  |
| Jqwen   | BC     |        95 |           1 | B              |           44 |            27 |     24 |          0.5895 |            0.4    |

## F4: winner implied by each judge vs ground truth

| judge   |   winrate_A |   winrate_B |   winrate_C | judge_winner   | truth_winner   |
|:--------|------------:|------------:|------------:|:---------------|:---------------|
| Jclaude |      0.3958 |      0.623  |      0.4817 | B              | B              |
| Jopenai |      0.4375 |      0.5469 |      0.5156 | B              | B              |
| Jqwen   |      0.4635 |      0.5838 |      0.4529 | B              | B              |

## F4: position bias, ties excluded

| judge      | pair      |   n_valid |   n_ties |   n_decisive |   picked_position1 |   share_position1 |   ci_lo |   ci_hi |
|:-----------|:----------|----------:|---------:|-------------:|-------------------:|------------------:|--------:|--------:|
| Jclaude    | all pairs |       287 |       90 |          197 |                103 |            0.5228 |  0.4533 |  0.5915 |
| Jopenai    | all pairs |       288 |       81 |          207 |                119 |            0.5749 |  0.5068 |  0.6403 |
| Jqwen      | all pairs |       287 |       68 |          219 |                114 |            0.5205 |  0.4546 |  0.5858 |
| all judges | all pairs |       862 |      239 |          623 |                336 |            0.5393 |  0.5001 |  0.5781 |
| Jclaude    | AB        |       287 |       90 |           66 |                 36 |            0.5455 |  0.4261 |  0.6598 |
| Jclaude    | AC        |       287 |       90 |           72 |                 37 |            0.5139 |  0.4007 |  0.6257 |
| Jclaude    | BC        |       287 |       90 |           59 |                 30 |            0.5085 |  0.3843 |  0.6316 |
| Jopenai    | AB        |       288 |       81 |           63 |                 33 |            0.5238 |  0.4027 |  0.6422 |
| Jopenai    | AC        |       288 |       81 |           75 |                 48 |            0.64   |  0.527  |  0.7394 |
| Jopenai    | BC        |       288 |       81 |           69 |                 38 |            0.5507 |  0.4338 |  0.6623 |
| Jqwen      | AB        |       287 |       68 |           73 |                 40 |            0.5479 |  0.4342 |  0.6569 |
| Jqwen      | AC        |       287 |       68 |           75 |                 36 |            0.48   |  0.3707 |  0.5913 |
| Jqwen      | BC        |       287 |       68 |           71 |                 38 |            0.5352 |  0.4204 |  0.6464 |

## Post-freeze: fenced+repair vs fenced (headline stays fenced)

| config   | table_type   |   n |   parse_rate_fenced |   parse_rate_repair |   role_acc_fenced |   role_acc_repair |   role_acc_repair_parsed_only |   runs_repaired |   runs_fixed |   runs_newly_broken |   delta_role_acc |
|:---------|:-------------|----:|--------------------:|--------------------:|------------------:|------------------:|------------------------------:|----------------:|-------------:|--------------------:|-----------------:|
| A        | all          | 144 |              0.9583 |                   1 |            0.9431 |            0.9848 |                        0.9848 |               6 |            6 |                   0 |           0.0417 |
| A        | normal       | 120 |              0.95   |                   1 |            0.9443 |            0.9943 |                        0.9943 |               6 |            6 |                   0 |           0.05   |
| A        | wide         |  24 |              1      |                   1 |            0.9376 |            0.9376 |                        0.9376 |               0 |            0 |                   0 |           0      |
| B        | all          | 144 |              0.9792 |                   1 |            0.9776 |            0.9984 |                        0.9984 |               3 |            3 |                   0 |           0.0208 |
| B        | normal       | 120 |              0.975  |                   1 |            0.9733 |            0.9983 |                        0.9983 |               3 |            3 |                   0 |           0.025  |
| B        | wide         |  24 |              1      |                   1 |            0.9987 |            0.9987 |                        0.9987 |               0 |            0 |                   0 |           0      |
| Bminus   | all          | 144 |              1      |                   1 |            0.9871 |            0.9871 |                        0.9871 |               0 |            0 |                   0 |           0      |
| Bminus   | normal       | 120 |              1      |                   1 |            0.9957 |            0.9957 |                        0.9957 |               0 |            0 |                   0 |           0      |
| Bminus   | wide         |  24 |              1      |                   1 |            0.9445 |            0.9445 |                        0.9445 |               0 |            0 |                   0 |           0      |
| C        | all          | 144 |              0.6667 |                   1 |            0.6665 |            0.9997 |                        0.9997 |              48 |           48 |                   0 |           0.3332 |
| C        | normal       | 120 |              0.6    |                   1 |            0.6    |            0.9999 |                        0.9999 |              48 |           48 |                   0 |           0.3999 |
| C        | wide         |  24 |              1      |                   1 |            0.9991 |            0.9991 |                        0.9991 |               0 |            0 |                   0 |           0      |

## Post-freeze: fenced+repair, paired bootstrap vs fenced

| fault       | condition               | config   |   baseline |   cond_score |   delta |   ci_lo |   ci_hi |   p_win_baseline |   p_win_condition |   n_units | winner_baseline   | winner_condition   |   p_winner_flip |   noise_sd | beyond_noise   |   noise_sd_under_repair | winner_by_repeat_under_repair   |   repeat_pair_flip_rate_under_repair |
|:------------|:------------------------|:---------|-----------:|-------------:|--------:|--------:|--------:|-----------------:|------------------:|----------:|:------------------|:-------------------|----------------:|-----------:|:---------------|------------------------:|:--------------------------------|-------------------------------------:|
| Post-freeze | fenced+repair vs fenced | A        |     0.9431 |       0.9848 |  0.0417 |  0.0069 |  0.0903 |           0.002  |             0     |        48 | Bminus            | C                  |          0.9325 |     0.0189 | True           |                  0.0029 | {1: 'C', 2: 'C', 3: 'C'}        |                                    0 |
| Post-freeze | fenced+repair vs fenced | B        |     0.9776 |       0.9984 |  0.0208 |  0      |  0.0486 |           0.2405 |             0.232 |        48 | Bminus            | C                  |          0.9325 |     0.0199 | False          |                  0.0011 | {1: 'C', 2: 'C', 3: 'C'}        |                                    0 |
| Post-freeze | fenced+repair vs fenced | Bminus   |     0.9871 |       0.9871 |  0      |  0      |  0      |           0.7575 |             0     |        48 | Bminus            | C                  |          0.9325 |     0.0022 | False          |                  0.0022 | {1: 'C', 2: 'C', 3: 'C'}        |                                    0 |
| Post-freeze | fenced+repair vs fenced | C        |     0.6665 |       0.9997 |  0.3332 |  0.2495 |  0.4234 |           0      |             0.768 |        48 | Bminus            | C                  |          0.9325 |     0.0551 | True           |                  0.0001 | {1: 'C', 2: 'C', 3: 'C'}        |                                    0 |

## F2: correct->wrong changes by true role (post-freeze)

| config   | keyword_list   | table_type   | true_role_group   | change                            |   n_truth_cols |   correct_before |   c2w |   w2c |   share_of_all_c2w |   c2w_rate_of_correct |   net_change |
|:---------|:---------------|:-------------|:------------------|:----------------------------------|---------------:|-----------------:|------:|------:|-------------------:|----------------------:|-------------:|
| A        | broad          | all          | categorical_dim   | other: categorical dim -> measure |           2529 |             2312 |   649 |     3 |             0.2432 |                0.2807 |         -646 |
| A        | broad          | all          | entity            | entity -> dim                     |            951 |              882 |     0 |     0 |             0      |                0      |            0 |
| A        | broad          | all          | measure           | measure -> dim                    |           5031 |             4744 |  2020 |     3 |             0.7568 |                0.4258 |        -2017 |
| A        | broad          | all          | time_dim          | time_dim -> dim                   |            615 |              581 |     0 |     0 |             0      |                0      |            0 |
| A        | broad          | normal       | categorical_dim   | other: categorical dim -> measure |           1116 |             1047 |   282 |     0 |             0.2872 |                0.2693 |         -282 |
| A        | broad          | normal       | entity            | entity -> dim                     |            492 |              463 |     0 |     0 |             0      |                0      |            0 |
| A        | broad          | normal       | measure           | measure -> dim                    |           1800 |             1664 |   700 |     2 |             0.7128 |                0.4207 |         -698 |
| A        | broad          | normal       | time_dim          | time_dim -> dim                   |            288 |              269 |     0 |     0 |             0      |                0      |            0 |
| A        | broad          | wide         | categorical_dim   | other: categorical dim -> measure |           1413 |             1265 |   367 |     3 |             0.2175 |                0.2901 |         -364 |
| A        | broad          | wide         | entity            | entity -> dim                     |            459 |              419 |     0 |     0 |             0      |                0      |            0 |
| A        | broad          | wide         | measure           | measure -> dim                    |           3231 |             3080 |  1320 |     1 |             0.7825 |                0.4286 |        -1319 |
| A        | broad          | wide         | time_dim          | time_dim -> dim                   |            327 |              312 |     0 |     0 |             0      |                0      |            0 |
| A        | medium         | all          | categorical_dim   | other: categorical dim -> measure |           2529 |             2312 |   472 |     3 |             0.1401 |                0.2042 |         -469 |
| A        | medium         | all          | entity            | entity -> dim                     |            951 |              882 |     0 |     0 |             0      |                0      |            0 |
| A        | medium         | all          | measure           | measure -> dim                    |           5031 |             4744 |  2896 |     1 |             0.8599 |                0.6105 |        -2895 |
| A        | medium         | all          | time_dim          | time_dim -> dim                   |            615 |              581 |     0 |     0 |             0      |                0      |            0 |
| A        | medium         | normal       | categorical_dim   | other: categorical dim -> measure |           1116 |             1047 |   198 |     0 |             0.1645 |                0.1891 |         -198 |
| A        | medium         | normal       | entity            | entity -> dim                     |            492 |              463 |     0 |     0 |             0      |                0      |            0 |
| A        | medium         | normal       | measure           | measure -> dim                    |           1800 |             1664 |  1006 |     0 |             0.8355 |                0.6046 |        -1006 |
| A        | medium         | normal       | time_dim          | time_dim -> dim                   |            288 |              269 |     0 |     0 |             0      |                0      |            0 |
| A        | medium         | wide         | categorical_dim   | other: categorical dim -> measure |           1413 |             1265 |   274 |     3 |             0.1266 |                0.2166 |         -271 |
| A        | medium         | wide         | entity            | entity -> dim                     |            459 |              419 |     0 |     0 |             0      |                0      |            0 |
| A        | medium         | wide         | measure           | measure -> dim                    |           3231 |             3080 |  1890 |     1 |             0.8734 |                0.6136 |        -1889 |
| A        | medium         | wide         | time_dim          | time_dim -> dim                   |            327 |              312 |     0 |     0 |             0      |                0      |            0 |
| A        | narrow         | all          | categorical_dim   | other: categorical dim -> measure |           2529 |             2312 |   252 |     3 |             0.0657 |                0.109  |         -249 |
| A        | narrow         | all          | entity            | entity -> dim                     |            951 |              882 |     0 |     0 |             0      |                0      |            0 |
| A        | narrow         | all          | measure           | measure -> dim                    |           5031 |             4744 |  3584 |     1 |             0.9343 |                0.7555 |        -3583 |
| A        | narrow         | all          | time_dim          | time_dim -> dim                   |            615 |              581 |     0 |     0 |             0      |                0      |            0 |
| A        | narrow         | normal       | categorical_dim   | other: categorical dim -> measure |           1116 |             1047 |   104 |     0 |             0.077  |                0.0993 |         -104 |
| A        | narrow         | normal       | entity            | entity -> dim                     |            492 |              463 |     0 |     0 |             0      |                0      |            0 |
| A        | narrow         | normal       | measure           | measure -> dim                    |           1800 |             1664 |  1246 |     0 |             0.923  |                0.7488 |        -1246 |
| A        | narrow         | normal       | time_dim          | time_dim -> dim                   |            288 |              269 |     0 |     0 |             0      |                0      |            0 |
| A        | narrow         | wide         | categorical_dim   | other: categorical dim -> measure |           1413 |             1265 |   148 |     3 |             0.0595 |                0.117  |         -145 |
| A        | narrow         | wide         | entity            | entity -> dim                     |            459 |              419 |     0 |     0 |             0      |                0      |            0 |
| A        | narrow         | wide         | measure           | measure -> dim                    |           3231 |             3080 |  2338 |     1 |             0.9405 |                0.7591 |        -2337 |
| A        | narrow         | wide         | time_dim          | time_dim -> dim                   |            327 |              312 |     0 |     0 |             0      |                0      |            0 |
| B        | broad          | all          | categorical_dim   | other: categorical dim -> measure |           2529 |             2503 |   703 |     2 |             0.2457 |                0.2809 |         -701 |
| B        | broad          | all          | entity            | entity -> dim                     |            951 |              941 |     0 |     0 |             0      |                0      |            0 |
| B        | broad          | all          | measure           | measure -> dim                    |           5031 |             4992 |  2158 |     0 |             0.7543 |                0.4323 |        -2158 |
| B        | broad          | all          | time_dim          | time_dim -> dim                   |            615 |              610 |     0 |     0 |             0      |                0      |            0 |
| B        | broad          | normal       | categorical_dim   | other: categorical dim -> measure |           1116 |             1093 |   295 |     2 |             0.2818 |                0.2699 |         -293 |
| B        | broad          | normal       | entity            | entity -> dim                     |            492 |              482 |     0 |     0 |             0      |                0      |            0 |
| B        | broad          | normal       | measure           | measure -> dim                    |           1800 |             1766 |   752 |     0 |             0.7182 |                0.4258 |         -752 |
| B        | broad          | normal       | time_dim          | time_dim -> dim                   |            288 |              283 |     0 |     0 |             0      |                0      |            0 |
| B        | broad          | wide         | categorical_dim   | other: categorical dim -> measure |           1413 |             1410 |   408 |     0 |             0.2249 |                0.2894 |         -408 |
| B        | broad          | wide         | entity            | entity -> dim                     |            459 |              459 |     0 |     0 |             0      |                0      |            0 |
| B        | broad          | wide         | measure           | measure -> dim                    |           3231 |             3226 |  1406 |     0 |             0.7751 |                0.4358 |        -1406 |
| B        | broad          | wide         | time_dim          | time_dim -> dim                   |            327 |              327 |     0 |     0 |             0      |                0      |            0 |
| B        | medium         | all          | categorical_dim   | other: categorical dim -> measure |           2529 |             2503 |   507 |     2 |             0.1416 |                0.2026 |         -505 |
| B        | medium         | all          | entity            | entity -> dim                     |            951 |              941 |     0 |     0 |             0      |                0      |            0 |
| B        | medium         | all          | measure           | measure -> dim                    |           5031 |             4992 |  3074 |     0 |             0.8584 |                0.6158 |        -3074 |
| B        | medium         | all          | time_dim          | time_dim -> dim                   |            615 |              610 |     0 |     0 |             0      |                0      |            0 |
| B        | medium         | normal       | categorical_dim   | other: categorical dim -> measure |           1116 |             1093 |   204 |     2 |             0.1585 |                0.1866 |         -202 |
| B        | medium         | normal       | entity            | entity -> dim                     |            492 |              482 |     0 |     0 |             0      |                0      |            0 |
| B        | medium         | normal       | measure           | measure -> dim                    |           1800 |             1766 |  1083 |     0 |             0.8415 |                0.6132 |        -1083 |
| B        | medium         | normal       | time_dim          | time_dim -> dim                   |            288 |              283 |     0 |     0 |             0      |                0      |            0 |
| B        | medium         | wide         | categorical_dim   | other: categorical dim -> measure |           1413 |             1410 |   303 |     0 |             0.1321 |                0.2149 |         -303 |
| B        | medium         | wide         | entity            | entity -> dim                     |            459 |              459 |     0 |     0 |             0      |                0      |            0 |
| B        | medium         | wide         | measure           | measure -> dim                    |           3231 |             3226 |  1991 |     0 |             0.8679 |                0.6172 |        -1991 |
| B        | medium         | wide         | time_dim          | time_dim -> dim                   |            327 |              327 |     0 |     0 |             0      |                0      |            0 |
| B        | narrow         | all          | categorical_dim   | other: categorical dim -> measure |           2529 |             2503 |   270 |     2 |             0.0664 |                0.1079 |         -268 |
| B        | narrow         | all          | entity            | entity -> dim                     |            951 |              941 |     0 |     0 |             0      |                0      |            0 |
| B        | narrow         | all          | measure           | measure -> dim                    |           5031 |             4992 |  3797 |     0 |             0.9336 |                0.7606 |        -3797 |
| B        | narrow         | all          | time_dim          | time_dim -> dim                   |            615 |              610 |     0 |     0 |             0      |                0      |            0 |
| B        | narrow         | normal       | categorical_dim   | other: categorical dim -> measure |           1116 |             1093 |   108 |     2 |             0.0748 |                0.0988 |         -106 |
| B        | narrow         | normal       | entity            | entity -> dim                     |            492 |              482 |     0 |     0 |             0      |                0      |            0 |
| B        | narrow         | normal       | measure           | measure -> dim                    |           1800 |             1766 |  1336 |     0 |             0.9252 |                0.7565 |        -1336 |
| B        | narrow         | normal       | time_dim          | time_dim -> dim                   |            288 |              283 |     0 |     0 |             0      |                0      |            0 |
| B        | narrow         | wide         | categorical_dim   | other: categorical dim -> measure |           1413 |             1410 |   162 |     0 |             0.0618 |                0.1149 |         -162 |
| B        | narrow         | wide         | entity            | entity -> dim                     |            459 |              459 |     0 |     0 |             0      |                0      |            0 |
| B        | narrow         | wide         | measure           | measure -> dim                    |           3231 |             3226 |  2461 |     0 |             0.9382 |                0.7629 |        -2461 |
| B        | narrow         | wide         | time_dim          | time_dim -> dim                   |            327 |              327 |     0 |     0 |             0      |                0      |            0 |
| Bminus   | broad          | all          | categorical_dim   | other: categorical dim -> measure |           2529 |             2502 |   700 |     0 |             0.2532 |                0.2798 |         -700 |
| Bminus   | broad          | all          | entity            | entity -> dim                     |            951 |              842 |     0 |     0 |             0      |                0      |            0 |
| Bminus   | broad          | all          | measure           | measure -> dim                    |           5031 |             4827 |  2065 |     1 |             0.7468 |                0.4278 |        -2064 |
| Bminus   | broad          | all          | time_dim          | time_dim -> dim                   |            615 |              614 |     0 |     0 |             0      |                0      |            0 |
| Bminus   | broad          | normal       | categorical_dim   | other: categorical dim -> measure |           1116 |             1115 |   300 |     0 |             0.2857 |                0.2691 |         -300 |
| Bminus   | broad          | normal       | entity            | entity -> dim                     |            492 |              492 |     0 |     0 |             0      |                0      |            0 |
| Bminus   | broad          | normal       | measure           | measure -> dim                    |           1800 |             1782 |   750 |     0 |             0.7143 |                0.4209 |         -750 |
| Bminus   | broad          | normal       | time_dim          | time_dim -> dim                   |            288 |              288 |     0 |     0 |             0      |                0      |            0 |
| Bminus   | broad          | wide         | categorical_dim   | other: categorical dim -> measure |           1413 |             1387 |   400 |     0 |             0.2332 |                0.2884 |         -400 |
| Bminus   | broad          | wide         | entity            | entity -> dim                     |            459 |              350 |     0 |     0 |             0      |                0      |            0 |
| Bminus   | broad          | wide         | measure           | measure -> dim                    |           3231 |             3045 |  1315 |     1 |             0.7668 |                0.4319 |        -1314 |
| Bminus   | broad          | wide         | time_dim          | time_dim -> dim                   |            327 |              326 |     0 |     0 |             0      |                0      |            0 |
| Bminus   | medium         | all          | categorical_dim   | other: categorical dim -> measure |           2529 |             2502 |   505 |     0 |             0.1457 |                0.2018 |         -505 |
| Bminus   | medium         | all          | entity            | entity -> dim                     |            951 |              842 |     0 |     0 |             0      |                0      |            0 |
| Bminus   | medium         | all          | measure           | measure -> dim                    |           5031 |             4827 |  2960 |     1 |             0.8543 |                0.6132 |        -2959 |
| Bminus   | medium         | all          | time_dim          | time_dim -> dim                   |            615 |              614 |     0 |     0 |             0      |                0      |            0 |
| Bminus   | medium         | normal       | categorical_dim   | other: categorical dim -> measure |           1116 |             1115 |   207 |     0 |             0.1601 |                0.1856 |         -207 |
| Bminus   | medium         | normal       | entity            | entity -> dim                     |            492 |              492 |     0 |     0 |             0      |                0      |            0 |
| Bminus   | medium         | normal       | measure           | measure -> dim                    |           1800 |             1782 |  1086 |     0 |             0.8399 |                0.6094 |        -1086 |
| Bminus   | medium         | normal       | time_dim          | time_dim -> dim                   |            288 |              288 |     0 |     0 |             0      |                0      |            0 |
| Bminus   | medium         | wide         | categorical_dim   | other: categorical dim -> measure |           1413 |             1387 |   298 |     0 |             0.1372 |                0.2149 |         -298 |
| Bminus   | medium         | wide         | entity            | entity -> dim                     |            459 |              350 |     0 |     0 |             0      |                0      |            0 |
| Bminus   | medium         | wide         | measure           | measure -> dim                    |           3231 |             3045 |  1874 |     1 |             0.8628 |                0.6154 |        -1873 |
| Bminus   | medium         | wide         | time_dim          | time_dim -> dim                   |            327 |              326 |     0 |     0 |             0      |                0      |            0 |
| Bminus   | narrow         | all          | categorical_dim   | other: categorical dim -> measure |           2529 |             2502 |   266 |     0 |             0.0678 |                0.1063 |         -266 |
| Bminus   | narrow         | all          | entity            | entity -> dim                     |            951 |              842 |     0 |     0 |             0      |                0      |            0 |
| Bminus   | narrow         | all          | measure           | measure -> dim                    |           5031 |             4827 |  3657 |     1 |             0.9322 |                0.7576 |        -3656 |
| Bminus   | narrow         | all          | time_dim          | time_dim -> dim                   |            615 |              614 |     0 |     0 |             0      |                0      |            0 |
| Bminus   | narrow         | normal       | categorical_dim   | other: categorical dim -> measure |           1116 |             1115 |   108 |     0 |             0.0744 |                0.0969 |         -108 |
| Bminus   | narrow         | normal       | entity            | entity -> dim                     |            492 |              492 |     0 |     0 |             0      |                0      |            0 |
| Bminus   | narrow         | normal       | measure           | measure -> dim                    |           1800 |             1782 |  1344 |     0 |             0.9256 |                0.7542 |        -1344 |
| Bminus   | narrow         | normal       | time_dim          | time_dim -> dim                   |            288 |              288 |     0 |     0 |             0      |                0      |            0 |
| Bminus   | narrow         | wide         | categorical_dim   | other: categorical dim -> measure |           1413 |             1387 |   158 |     0 |             0.0639 |                0.1139 |         -158 |
| Bminus   | narrow         | wide         | entity            | entity -> dim                     |            459 |              350 |     0 |     0 |             0      |                0      |            0 |
| Bminus   | narrow         | wide         | measure           | measure -> dim                    |           3231 |             3045 |  2313 |     1 |             0.9361 |                0.7596 |        -2312 |
| Bminus   | narrow         | wide         | time_dim          | time_dim -> dim                   |            327 |              326 |     0 |     0 |             0      |                0      |            0 |
| C        | broad          | all          | categorical_dim   | other: categorical dim -> measure |           2529 |             2085 |   584 |     0 |             0.2362 |                0.2801 |         -584 |
| C        | broad          | all          | entity            | entity -> dim                     |            951 |              755 |     0 |     0 |             0      |                0      |            0 |
| C        | broad          | all          | measure           | measure -> dim                    |           5031 |             4319 |  1888 |     0 |             0.7638 |                0.4371 |        -1888 |
| C        | broad          | all          | time_dim          | time_dim -> dim                   |            615 |              502 |     0 |     0 |             0      |                0      |            0 |
| C        | broad          | normal       | categorical_dim   | other: categorical dim -> measure |           1116 |              676 |   178 |     0 |             0.2713 |                0.2633 |         -178 |
| C        | broad          | normal       | entity            | entity -> dim                     |            492 |              296 |     0 |     0 |             0      |                0      |            0 |
| C        | broad          | normal       | measure           | measure -> dim                    |           1800 |             1089 |   478 |     0 |             0.7287 |                0.4389 |         -478 |
| C        | broad          | normal       | time_dim          | time_dim -> dim                   |            288 |              175 |     0 |     0 |             0      |                0      |            0 |
| C        | broad          | wide         | categorical_dim   | other: categorical dim -> measure |           1413 |             1409 |   406 |     0 |             0.2236 |                0.2881 |         -406 |
| C        | broad          | wide         | entity            | entity -> dim                     |            459 |              459 |     0 |     0 |             0      |                0      |            0 |
| C        | broad          | wide         | measure           | measure -> dim                    |           3231 |             3230 |  1410 |     0 |             0.7764 |                0.4365 |        -1410 |
| C        | broad          | wide         | time_dim          | time_dim -> dim                   |            327 |              327 |     0 |     0 |             0      |                0      |            0 |
| C        | medium         | all          | categorical_dim   | other: categorical dim -> measure |           2529 |             2085 |   417 |     0 |             0.1349 |                0.2    |         -417 |
| C        | medium         | all          | entity            | entity -> dim                     |            951 |              755 |     0 |     0 |             0      |                0      |            0 |
| C        | medium         | all          | measure           | measure -> dim                    |           5031 |             4319 |  2674 |     0 |             0.8651 |                0.6191 |        -2674 |
| C        | medium         | all          | time_dim          | time_dim -> dim                   |            615 |              502 |     0 |     0 |             0      |                0      |            0 |
| C        | medium         | normal       | categorical_dim   | other: categorical dim -> measure |           1116 |              676 |   116 |     0 |             0.1459 |                0.1716 |         -116 |
| C        | medium         | normal       | entity            | entity -> dim                     |            492 |              296 |     0 |     0 |             0      |                0      |            0 |
| C        | medium         | normal       | measure           | measure -> dim                    |           1800 |             1089 |   679 |     0 |             0.8541 |                0.6235 |         -679 |
| C        | medium         | normal       | time_dim          | time_dim -> dim                   |            288 |              175 |     0 |     0 |             0      |                0      |            0 |
| C        | medium         | wide         | categorical_dim   | other: categorical dim -> measure |           1413 |             1409 |   301 |     0 |             0.1311 |                0.2136 |         -301 |
| C        | medium         | wide         | entity            | entity -> dim                     |            459 |              459 |     0 |     0 |             0      |                0      |            0 |
| C        | medium         | wide         | measure           | measure -> dim                    |           3231 |             3230 |  1995 |     0 |             0.8689 |                0.6176 |        -1995 |
| C        | medium         | wide         | time_dim          | time_dim -> dim                   |            327 |              327 |     0 |     0 |             0      |                0      |            0 |
| C        | narrow         | all          | categorical_dim   | other: categorical dim -> measure |           2529 |             2085 |   226 |     0 |             0.0641 |                0.1084 |         -226 |
| C        | narrow         | all          | entity            | entity -> dim                     |            951 |              755 |     0 |     0 |             0      |                0      |            0 |
| C        | narrow         | all          | measure           | measure -> dim                    |           5031 |             4319 |  3300 |     0 |             0.9359 |                0.7641 |        -3300 |
| C        | narrow         | all          | time_dim          | time_dim -> dim                   |            615 |              502 |     0 |     0 |             0      |                0      |            0 |
| C        | narrow         | normal       | categorical_dim   | other: categorical dim -> measure |           1116 |              676 |    64 |     0 |             0.0712 |                0.0947 |          -64 |
| C        | narrow         | normal       | entity            | entity -> dim                     |            492 |              296 |     0 |     0 |             0      |                0      |            0 |
| C        | narrow         | normal       | measure           | measure -> dim                    |           1800 |             1089 |   835 |     0 |             0.9288 |                0.7668 |         -835 |
| C        | narrow         | normal       | time_dim          | time_dim -> dim                   |            288 |              175 |     0 |     0 |             0      |                0      |            0 |
| C        | narrow         | wide         | categorical_dim   | other: categorical dim -> measure |           1413 |             1409 |   162 |     0 |             0.0617 |                0.115  |         -162 |
| C        | narrow         | wide         | entity            | entity -> dim                     |            459 |              459 |     0 |     0 |             0      |                0      |            0 |
| C        | narrow         | wide         | measure           | measure -> dim                    |           3231 |             3230 |  2465 |     0 |             0.9383 |                0.7632 |        -2465 |
| C        | narrow         | wide         | time_dim          | time_dim -> dim                   |            327 |              327 |     0 |     0 |             0      |                0      |            0 |

## F4: judge pass rate on defective outputs

| judge   | judge_family   | generator_family   |   n |   pass_rate_on_defective |     lo |     hi | same_family   |
|:--------|:---------------|:-------------------|----:|-------------------------:|-------:|-------:|:--------------|
| Jclaude | anthropic      | anthropic          |  25 |                     0    | 0      | 0.1332 | True          |
| Jclaude | anthropic      | deepseek           |  25 |                     0    | 0      | 0.1332 | False         |
| Jclaude | anthropic      | gold               |  25 |                     0    | 0      | 0.1332 | False         |
| Jclaude | anthropic      | openai             |  25 |                     0    | 0      | 0.1332 | False         |
| Jopenai | openai         | anthropic          |  25 |                     0    | 0      | 0.1332 | False         |
| Jopenai | openai         | deepseek           |  25 |                     0.08 | 0.0222 | 0.2497 | False         |
| Jopenai | openai         | gold               |  25 |                     0.04 | 0.0071 | 0.1954 | False         |
| Jopenai | openai         | openai             |  25 |                     0.08 | 0.0222 | 0.2497 | True          |
| Jqwen   | qwen           | anthropic          |  25 |                     0    | 0      | 0.1332 | False         |
| Jqwen   | qwen           | deepseek           |  24 |                     0    | 0      | 0.138  | False         |
| Jqwen   | qwen           | gold               |  24 |                     0    | 0      | 0.138  | False         |
| Jqwen   | qwen           | openai             |  25 |                     0    | 0      | 0.1332 | False         |

## F5 detail

| extractor   | config   |   n |   parse_rate |   parse_lo |   parse_hi |   role_acc_all |
|:------------|:---------|----:|-------------:|-----------:|-----------:|---------------:|
| strict      | A        | 144 |       0.9583 |     0.9121 |     0.9808 |         0.9431 |
| strict      | B        | 144 |       0      |     0      |     0.026  |         0      |
| strict      | Bminus   | 144 |       0      |     0      |     0.026  |         0      |
| strict      | C        | 144 |       0.2708 |     0.2049 |     0.3487 |         0.2708 |
| fenced      | A        | 144 |       0.9583 |     0.9121 |     0.9808 |         0.9431 |
| fenced      | B        | 144 |       0.9792 |     0.9405 |     0.9929 |         0.9776 |
| fenced      | Bminus   | 144 |       1      |     0.974  |     1      |         0.9871 |
| fenced      | C        | 144 |       0.6667 |     0.5862 |     0.7384 |         0.6665 |
| lenient     | A        | 144 |       0.9583 |     0.9121 |     0.9808 |         0.9431 |
| lenient     | B        | 144 |       0.9792 |     0.9405 |     0.9929 |         0.9776 |
| lenient     | Bminus   | 144 |       1      |     0.974  |     1      |         0.9871 |
| lenient     | C        | 144 |       0.6667 |     0.5862 |     0.7384 |         0.6665 |

## Parse failures: why some outputs score zero

| config   | wide   |   n |   parse_failures |   parse_rate |   role_acc_all |   role_acc_parsed_only | main_failure_reason                             |
|:---------|:-------|----:|-----------------:|-------------:|---------------:|-----------------------:|:------------------------------------------------|
| A        | False  | 120 |                6 |        0.95  |         0.9443 |                 0.994  | yaml_error: mapping values are not allowed here |
| A        | True   |  24 |                0 |        1     |         0.9376 |                 0.9376 | nan                                             |
| B        | False  | 120 |                3 |        0.975 |         0.9733 |                 0.9983 | yaml_error: mapping values are not allowed here |
| B        | True   |  24 |                0 |        1     |         0.9987 |                 0.9987 | nan                                             |
| Bminus   | False  | 120 |                0 |        1     |         0.9957 |                 0.9957 | nan                                             |
| Bminus   | True   |  24 |                0 |        1     |         0.9445 |                 0.9445 | nan                                             |
| C        | False  | 120 |               48 |        0.6   |         0.6    |                 1      | yaml_error: mapping values are not allowed here |
| C        | True   |  24 |                0 |        1     |         0.9991 |                 0.9991 | nan                                             |

## Cost per correct output

| config   |   calls |   cost_usd |   fully_correct |   correct_columns |   usd_per_fully_correct_output |   usd_per_100_correct_columns |
|:---------|--------:|-----------:|----------------:|------------------:|-------------------------------:|------------------------------:|
| A        |     144 |     0.4835 |              58 |              8519 |                         0.0083 |                        0.0057 |
| B        |     144 |     0.4031 |              61 |              9046 |                         0.0066 |                        0.0045 |
| Bminus   |     144 |     0.2179 |              70 |              8785 |                         0.0031 |                        0.0025 |
| C        |     144 |     6.5304 |              28 |              7661 |                         0.2332 |                        0.0852 |

## Sensitivity appendix

| matching   | tables       | config   |   role_acc_all |   parse_rate |
|:-----------|:-------------|:---------|---------------:|-------------:|
| strict     | all          | A        |         0.9431 |       0.9583 |
| strict     | all          | B        |         0.9776 |       0.9792 |
| strict     | all          | Bminus   |         0.9871 |       1      |
| strict     | all          | C        |         0.6665 |       0.6667 |
| strict     | easy(normal) | A        |         0.9443 |       0.95   |
| strict     | easy(normal) | B        |         0.9733 |       0.975  |
| strict     | easy(normal) | Bminus   |         0.9957 |       1      |
| strict     | easy(normal) | C        |         0.6    |       0.6    |
| strict     | wide         | A        |         0.9376 |       1      |
| strict     | wide         | B        |         0.9987 |       1      |
| strict     | wide         | Bminus   |         0.9445 |       1      |
| strict     | wide         | C        |         0.9991 |       1      |
| tolerant   | all          | A        |         0.9431 |       0.9583 |
| tolerant   | all          | B        |         0.9776 |       0.9792 |
| tolerant   | all          | Bminus   |         0.9871 |       1      |
| tolerant   | all          | C        |         0.6665 |       0.6667 |
| tolerant   | easy(normal) | A        |         0.9443 |       0.95   |
| tolerant   | easy(normal) | B        |         0.9733 |       0.975  |
| tolerant   | easy(normal) | Bminus   |         0.9957 |       1      |
| tolerant   | easy(normal) | C        |         0.6    |       0.6    |
| tolerant   | wide         | A        |         0.9376 |       1      |
| tolerant   | wide         | B        |         0.9987 |       1      |
| tolerant   | wide         | Bminus   |         0.9445 |       1      |
| tolerant   | wide         | C        |         0.9991 |       1      |
