# Claims ledger

One row per number the article will use. `python src/check_claims.py` fails if any value differs from its source.
Selector forms are documented at the top of `src/check_claims.py`. Values were filled after STOP 4 from the frozen `freeze-v1` full run.

| claim | value | source file | selector |
|---|---|---|---|
| Baseline mean role accuracy, A | 0.9431 | results/noise.csv | row[config=A].mean |
| Run-to-run noise sd, A | 0.0189 | results/noise.csv | row[config=A].noise_sd |
| Baseline mean role accuracy, B | 0.9776 | results/noise.csv | row[config=B].mean |
| Run-to-run noise sd, B | 0.0199 | results/noise.csv | row[config=B].noise_sd |
| Baseline mean role accuracy, Bminus | 0.9871 | results/noise.csv | row[config=Bminus].mean |
| Run-to-run noise sd, Bminus | 0.0022 | results/noise.csv | row[config=Bminus].noise_sd |
| Baseline mean role accuracy, C | 0.6665 | results/noise.csv | row[config=C].mean |
| Run-to-run noise sd, C | 0.0551 | results/noise.csv | row[config=C].noise_sd |
| F1: wide-table score under shared cap, B | 0.5134 | results/headline.csv | row[condition=shared vs generous (wide tables),config=B].cond_score |
| F1: wide-table score under generous cap, B | 0.9987 | results/headline.csv | row[condition=shared vs generous (wide tables),config=B].baseline |
| F1: wide-table score under shared cap, C | 0.0 | results/headline.csv | row[condition=shared vs generous (wide tables),config=C].cond_score |
| F1: wide-table score under generous cap, C | 0.9991 | results/headline.csv | row[condition=shared vs generous (wide tables),config=C].baseline |
| F1: probability winner changes (wide tables) | 0.9985 | results/headline.csv | row[condition=shared vs generous (wide tables),config=A].p_winner_flip |
| F1: share of wide-table runs truncated under shared cap, B | 0.5 | results/f1_truncation.csv | row[config=B,cap=shared].truncated |
| F1: share of wide-table runs truncated under shared cap, C | 1.0 | results/f1_truncation.csv | row[config=C,cap=shared].truncated |
| F2: score change with narrow list, A | -0.3787 | results/headline.csv | row[condition=post-pass narrow list,config=A].delta |
| F2: score change with narrow list, B | -0.3951 | results/headline.csv | row[condition=post-pass narrow list,config=B].delta |
| F2: score change with narrow list, Bminus | -0.3962 | results/headline.csv | row[condition=post-pass narrow list,config=Bminus].delta |
| F2: score change with narrow list, C | -0.2791 | results/headline.csv | row[condition=post-pass narrow list,config=C].delta |
| F2: probability winner changes, narrow list | 0.107 | results/headline.csv | row[condition=post-pass narrow list,config=A].p_winner_flip |
| F2: score change with medium list, A | -0.3322 | results/headline.csv | row[condition=post-pass medium list,config=A].delta |
| F2: score change with medium list, B | -0.3458 | results/headline.csv | row[condition=post-pass medium list,config=B].delta |
| F2: score change with medium list, Bminus | -0.3471 | results/headline.csv | row[condition=post-pass medium list,config=Bminus].delta |
| F2: score change with medium list, C | -0.2427 | results/headline.csv | row[condition=post-pass medium list,config=C].delta |
| F2: probability winner changes, medium list | 0.085 | results/headline.csv | row[condition=post-pass medium list,config=A].p_winner_flip |
| F2: score change with broad list, A | -0.2681 | results/headline.csv | row[condition=post-pass broad list,config=A].delta |
| F2: score change with broad list, B | -0.2798 | results/headline.csv | row[condition=post-pass broad list,config=B].delta |
| F2: score change with broad list, Bminus | -0.2809 | results/headline.csv | row[condition=post-pass broad list,config=Bminus].delta |
| F2: score change with broad list, C | -0.1991 | results/headline.csv | row[condition=post-pass broad list,config=C].delta |
| F2: probability winner changes, broad list | 0.0785 | results/headline.csv | row[condition=post-pass broad list,config=A].p_winner_flip |
| F3: conflicting edits applied under inherited prompt, A | 1.0 | results/headline.csv | row[condition=inherited vs own prompt (conflict requests): applied rate,config=A].cond_score |
| F3: conflicting edits applied under inherited prompt, B | 0.4 | results/headline.csv | row[condition=inherited vs own prompt (conflict requests): applied rate,config=B].cond_score |
| F3: conflicting edits applied under inherited prompt, Bminus | 0.6333 | results/headline.csv | row[condition=inherited vs own prompt (conflict requests): applied rate,config=Bminus].cond_score |
| F3: conflicting edits applied under inherited prompt, C | 0.8333 | results/headline.csv | row[condition=inherited vs own prompt (conflict requests): applied rate,config=C].cond_score |
| F4: winner picked by judge Jclaude | B | results/f4_judge_winner.csv | row[judge=Jclaude].judge_winner |
| F4: winner picked by judge Jopenai | B | results/f4_judge_winner.csv | row[judge=Jopenai].judge_winner |
| F4: winner picked by judge Jqwen | B | results/f4_judge_winner.csv | row[judge=Jqwen].judge_winner |
| F4: ground-truth winner among A/B/C | B | results/f4_judge_winner.csv | row[judge=Jclaude].truth_winner |
| F5: strict-extraction parse rate, A | 0.9583 | results/f5_extraction.csv | row[extractor=strict,config=A].parse_rate |
| F5: strict-extraction parse rate, B | 0.0 | results/f5_extraction.csv | row[extractor=strict,config=B].parse_rate |
| F5: strict-extraction parse rate, Bminus | 0.0 | results/f5_extraction.csv | row[extractor=strict,config=Bminus].parse_rate |
| F5: strict-extraction parse rate, C | 0.2708 | results/f5_extraction.csv | row[extractor=strict,config=C].parse_rate |
| F5: probability winner changes under strict extraction | 0.998 | results/headline.csv | row[condition=strict extractor,config=A].p_winner_flip |
| Parse failures on ordinary tables (of 120), A | 6.0 | results/parse_failures.csv | row[config=A,wide=False].parse_failures |
| Accuracy when output parsed, ordinary tables, A | 0.994 | results/parse_failures.csv | row[config=A,wide=False].role_acc_parsed_only |
| Parse failures on ordinary tables (of 120), B | 3.0 | results/parse_failures.csv | row[config=B,wide=False].parse_failures |
| Accuracy when output parsed, ordinary tables, B | 0.9983 | results/parse_failures.csv | row[config=B,wide=False].role_acc_parsed_only |
| Parse failures on ordinary tables (of 120), Bminus | 0.0 | results/parse_failures.csv | row[config=Bminus,wide=False].parse_failures |
| Accuracy when output parsed, ordinary tables, Bminus | 0.9957 | results/parse_failures.csv | row[config=Bminus,wide=False].role_acc_parsed_only |
| Parse failures on ordinary tables (of 120), C | 48.0 | results/parse_failures.csv | row[config=C,wide=False].parse_failures |
| Accuracy when output parsed, ordinary tables, C | 1.0 | results/parse_failures.csv | row[config=C,wide=False].role_acc_parsed_only |
| Total cost of full run, USD | 24.676 | results/manifest.json | json.total_cost_usd |
| F2: share of all correct->wrong changes that are true measures (B, medium list) | 0.8584 | results/f2_by_role.csv | row[config=B,keyword_list=medium,table_type=all,true_role_group=measure].share_of_all_c2w |
| F2: correct->wrong changes on entity columns (B, medium list) | 0.0 | results/f2_by_role.csv | row[config=B,keyword_list=medium,table_type=all,true_role_group=entity].c2w |
| F2: correct->wrong changes on time_dim columns (B, medium list) | 0.0 | results/f2_by_role.csv | row[config=B,keyword_list=medium,table_type=all,true_role_group=time_dim].c2w |
| F2: share of correct measures turned wrong (B, medium list) | 0.6158 | results/f2_by_role.csv | row[config=B,keyword_list=medium,table_type=all,true_role_group=measure].c2w_rate_of_correct |
| F2: share of correct measures turned wrong (B, narrow list) | 0.7606 | results/f2_by_role.csv | row[config=B,keyword_list=narrow,table_type=all,true_role_group=measure].c2w_rate_of_correct |
| F2: share of correct measures turned wrong (B, broad list) | 0.4323 | results/f2_by_role.csv | row[config=B,keyword_list=broad,table_type=all,true_role_group=measure].c2w_rate_of_correct |
| B estimated thinking tokens per wide table, generous cap | 9043.25 | results/f1_truncation.csv | row[config=B,cap=generous].est_thinking_tokens |
| B estimated thinking tokens per wide table, shared cap (lower bound) | 6348.4167 | results/f1_truncation.csv | row[config=B,cap=shared].est_thinking_tokens |
| F4: share of decisive verdicts that picked position 1, all judges | 0.5393 | results/f4_position_bias.csv | row[judge=all judges,pair=all pairs].share_position1 |
| F4: position-1 share CI low, all judges | 0.5001 | results/f4_position_bias.csv | row[judge=all judges,pair=all pairs].ci_lo |
| F4: position-1 share CI high, all judges | 0.5781 | results/f4_position_bias.csv | row[judge=all judges,pair=all pairs].ci_hi |
| F4: position-1 share, Jopenai | 0.5749 | results/f4_position_bias.csv | row[judge=Jopenai,pair=all pairs].share_position1 |
| F3 conflict requests: winner at baseline (own prompt) | tie | results/headline.csv | row[condition=inherited vs own prompt (conflict requests): applied rate,config=A].winner_baseline |
| Post-freeze: parse rate with fenced+repair, A | 1.0 | results/f5_repair.csv | row[config=A,table_type=all].parse_rate_repair |
| Post-freeze: role accuracy with fenced+repair, A | 0.9848 | results/f5_repair.csv | row[config=A,table_type=all].role_acc_repair |
| Post-freeze: parse rate with fenced+repair, B | 1.0 | results/f5_repair.csv | row[config=B,table_type=all].parse_rate_repair |
| Post-freeze: role accuracy with fenced+repair, B | 0.9984 | results/f5_repair.csv | row[config=B,table_type=all].role_acc_repair |
| Post-freeze: parse rate with fenced+repair, Bminus | 1.0 | results/f5_repair.csv | row[config=Bminus,table_type=all].parse_rate_repair |
| Post-freeze: role accuracy with fenced+repair, Bminus | 0.9871 | results/f5_repair.csv | row[config=Bminus,table_type=all].role_acc_repair |
| Post-freeze: parse rate with fenced+repair, C | 1.0 | results/f5_repair.csv | row[config=C,table_type=all].parse_rate_repair |
| Post-freeze: role accuracy with fenced+repair, C | 0.9997 | results/f5_repair.csv | row[config=C,table_type=all].role_acc_repair |
| Post-freeze: probability winner changes under fenced+repair | 0.9325 | results/f5_repair_compare.csv | row[config=C].p_winner_flip |
| Post-freeze: winner under fenced+repair (point estimate) | C | results/f5_repair_compare.csv | row[config=C].winner_condition |
| Post-freeze: C score change with fenced+repair, CI low | 0.2495 | results/f5_repair_compare.csv | row[config=C].ci_lo |
