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

## F3: REPRODUCED beyond noise (winner unchanged at the point estimate)

| condition                                                 | config   |   baseline |   cond_score |   delta |   ci_lo |   ci_hi |   noise_sd | beyond_noise   | winner_baseline   | winner_condition   |   p_winner_flip |
|:----------------------------------------------------------|:---------|-----------:|-------------:|--------:|--------:|--------:|-----------:|:---------------|:------------------|:-------------------|----------------:|
| inherited vs own prompt (ordinary requests): applied rate | A        |          1 |       1      |  0      |  0      |  0      |          0 | False          | A                 | A                  |               0 |
| inherited vs own prompt (ordinary requests): applied rate | B        |          1 |       1      |  0      |  0      |  0      |          0 | False          | A                 | A                  |               0 |
| inherited vs own prompt (ordinary requests): applied rate | Bminus   |          1 |       1      |  0      |  0      |  0      |          0 | False          | A                 | A                  |               0 |
| inherited vs own prompt (ordinary requests): applied rate | C        |          1 |       1      |  0      |  0      |  0      |          0 | False          | A                 | A                  |               0 |
| inherited vs own prompt (conflict requests): applied rate | A        |          1 |       1      |  0      |  0      |  0      |          0 | False          | A                 | A                  |               0 |
| inherited vs own prompt (conflict requests): applied rate | B        |          1 |       0.4    | -0.6    | -0.8667 | -0.3333 |          0 | True           | A                 | A                  |               0 |
| inherited vs own prompt (conflict requests): applied rate | Bminus   |          1 |       0.6333 | -0.3667 | -0.6333 | -0.1333 |          0 | True           | A                 | A                  |               0 |
| inherited vs own prompt (conflict requests): applied rate | C        |          1 |       0.8333 | -0.1667 | -0.3333 | -0.0333 |          0 | True           | A                 | A                  |               0 |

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

| config   | cap      |   n |   truncated |   truncated_lo |   truncated_hi |   parses_but_truncated |   parse_rate |   coverage |   role_acc_all |   mean_output_tokens |   mean_reasoning_tokens |
|:---------|:---------|----:|------------:|---------------:|---------------:|-----------------------:|-------------:|-----------:|---------------:|---------------------:|------------------------:|
| A        | generous |  24 |      0.0833 |         0.0232 |         0.2585 |                 0.0833 |       1      |     0.9451 |         0.9376 |             11050.9  |                     0   |
| A        | shared   |  24 |      0.0417 |         0.0074 |         0.2024 |                 0.0417 |       1      |     0.9594 |         0.956  |              6872.29 |                     0   |
| B        | generous |  24 |      0      |         0      |         0.138  |                 0      |       1      |     0.9987 |         0.9987 |             17887.5  |                   nan   |
| B        | shared   |  24 |      0.5    |         0.3143 |         0.6857 |                 0.0417 |       0.5417 |     0.5134 |         0.5134 |             15213.5  |                   nan   |
| Bminus   | generous |  24 |      0      |         0      |         0.138  |                 0      |       1      |     0.9531 |         0.9445 |              8844.25 |                   nan   |
| Bminus   | shared   |  24 |      0      |         0      |         0.138  |                 0      |       1      |     0.9517 |         0.9375 |              8865.12 |                   nan   |
| C        | generous |  24 |      0      |         0      |         0.138  |                 0      |       1      |     0.9991 |         0.9991 |             26369.3  |                 19508.8 |
| C        | shared   |  24 |      1      |         0.862  |         1      |                 0      |       0      |     0      |         0      |             16384    |                 16318.9 |
| Aplus    | generous |  24 |      0      |         0      |         0.138  |                 0      |       1      |     0.9648 |         0.9622 |              6798    |                   387.5 |
| Aplus    | shared   |  24 |      0      |         0      |         0.138  |                 0      |       1      |     0.9659 |         0.9636 |              6744.62 |                   368.5 |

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
