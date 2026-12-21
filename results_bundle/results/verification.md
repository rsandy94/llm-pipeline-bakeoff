# Verification of model ids, parameters, endpoints and prices (2026-12-19)

Checked against each vendor's current documentation (sources at the bottom). "Plan" is `implementation_plan.md` v2.
Items marked **OPEN** could not be confirmed from docs and are tested in the pilot (STOP 3).

| Id | Item | Plan said | Docs say now | Status |
|---|---|---|---|---|
| A, A+ | model id | `gpt-5.6-luna` | `gpt-5.6-luna` (single default snapshot, no dated id) | same |
| A, A+ | price / 1M | 0.20 in / 1.20 out | 0.20 / 1.20 (cached 0.02); >272K input: 2x in, 1.5x out | same |
| A | `reasoning.effort: none` | supported | "none, low, medium (default), high, xhigh, max" | same |
| A, A+ | API / limit param | not specified | Responses API; `max_output_tokens` (min 16), counts visible + reasoning tokens; truncation = `status: incomplete`, `incomplete_details.reason: max_output_tokens`; reasoning tokens in `usage.output_tokens_details.reasoning_tokens` | **new detail, implemented** |
| A, A+ | temperature / top_p | n/a | not documented for gpt-5.6 | never sent |
| A, A+ | max output | n/a | 128,000 | 64,000 generous cap is within it |
| B, B- | model id | `claude-haiku-5-5` | `claude-haiku-5-5` (no date suffix, no alias) | same |
| B, B- | price / 1M | 0.10 in / 0.50 out under 100K | 0.10 / 0.50 up to 100K prompt tokens; 0.50 / 2.50 above; batch 50% off | same |
| B | default thinking | adaptive | no `thinking` field = adaptive; default effort `medium` | same |
| B- | thinking off | "verify mechanism" | `thinking: {"type":"disabled"}` accepted by Haiku 5.5 at effort high or below (default medium is fine); `between_tools` is rejected (400) on Haiku | **resolved: `disabled`** |
| B, B- | thinking vs `max_tokens` | counts toward it | "Current-turn thinking always counts toward `max_tokens`" | same |
| B, B- | thinking token count | "record thinking tokens" | the usage block has **no separate thinking-token field**; thinking is inside `output_tokens`; thinking text is empty by default | **changed**: we log `thinking_blocks` and compare `output_tokens` B vs B- |
| B, B- | sampling params | do not send | omit `temperature`, `top_p`, `top_k` | same |
| B, B- | max output | n/a | 128K synchronous | 64,000 cap is within it |
| B, B- | tokenizer | n/a | ~30% more tokens than Haiku 4.5 for the same text | affects estimates only |
| B, B- | refusals | n/a | Haiku 5.5 safeguards can return `stop_reason: "refusal"` | handled (`refused` flag) |
| C | model id | `deepseek-v4-pro` | `deepseek-v4-pro` (version label `DeepSeek-V4-Pro-0813`) | same |
| C | price / 1M | sources conflict (0.435/0.87 vs 1.32/3.96) | the official page lists 1.32 in / 3.96 out at peak and half that off-peak (details in the next row); the 0.435/0.87 figures from third-party write-ups do not appear on it | **resolved**: re-read on the live page 2026-12-19; v4-pro is 1.32 in / 3.96 out at peak (0.66 / 1.98 off-peak) |
| C | price detail | n/a | peak: 1.32 in (cache miss) / 3.96 out; off-peak (half): 0.66 / 1.98. Peak = 01:00-04:00 and 06:00-10:00 UTC Mon-Fri (excl. Chinese public holidays). Our fetch tool returned the table without headers, so the column assignment was by order, then confirmed on a second read (2x peak/off-peak relation holds) | **new: time-of-day pricing**; config uses peak (conservative) |
| C | thinking | default mode | on by default, effort `high`; toggle `{"thinking":{"type":"enabled/disabled"}}` via `extra_body`; we send nothing | same |
| C | reasoning text / tokens | "confirm" | `message.reasoning_content`; tokens in `usage.completion_tokens_details.reasoning_tokens` (inside `completion_tokens`) | resolved |
| C | finish_reason values | "confirm" | stop, length, content_filter, tool_calls, insufficient_system_resource, aborted | resolved; the last two are flagged `unknown_stop`, never silently mapped |
| C | `max_tokens` | n/a | 1..384K; default 64K in thinking mode; **docs do not say whether reasoning counts toward it** | **RESOLVED in pilot (2026-12-19)**: yes. At a 16K cap C's wide-table run stopped with `length`, all 16,384 tokens being reasoning |
| C | temperature / top_p | n/a | ignored in thinking mode | never sent |
| C | batch API | n/a | none documented | runs synchronously |
| J-Claude | `claude-sonnet-5-5`, price | 2 / 10 | `claude-sonnet-5-5`, $2 / $10, adaptive thinking, default effort `high` | same |
| J-OpenAI | `gpt-5.6-terra`, price | 2 / 12 | `gpt-5.6-terra`, $2 / $12; effort list includes `low` | same |
| J-Qwen | model | "a qwen-plus snapshot" | `qwen3.7-plus-2026-05-26` (pinned snapshot; alias `qwen3.7-plus` is equivalent). User chose 3.7-plus on 2026-12-19. $0.40 in / $1.60 out up to 256K input; $1.20 / $4.80 above; one output price, no thinking surcharge stated. Snapshot rate limit 60 RPM (alias 15000). Doc page states neither the thinking default nor an off switch | **chosen by user**; thinking: **RESOLVED in pilot**, no reasoning content returned with `enable_thinking:false` (12 of 12 calls) |
| J-Qwen | endpoint | "confirm" | Singapore OpenAI-compatible: `https://ap-southeast-1.maas.qwencloudapi.com/compatible-mode/v1` (supplied by user; `/apps/anthropic` is the Anthropic-style one, not used). Keys are region-bound | env `DASHSCOPE_BASE_URL` |
| J-Qwen | non-thinking switch | n/a | Python SDK: `extra_body={"enable_thinking": ...}`; the `false` form is inferred from the documented `true` example | **RESOLVED in pilot**: 12 of 12 calls returned no reasoning content; replies averaged 72-87 output tokens |
| Batch | discounts | ~50% | Anthropic 50% (verified); OpenAI 50% documented for the Batch API generally, **not shown on the gpt-5.6 pages**; Qwen 50%; DeepSeek none | OpenAI figure **OPEN**, not exercised (full run is synchronous at list price; batch not used) |

## Sources
- Claude Haiku 5.5 overview, migration guide, Thinking docs (platform.claude.com/docs/en/models/haiku-5-5/..., /build-with-claude/thinking)
- OpenAI: developers.openai.com/api/docs/models/gpt-5.6-luna and gpt-5.6-terra; guides/reasoning; api-reference/responses/create; guides/batch
- DeepSeek: api-docs.deepseek.com quick_start/pricing, guides/thinking_mode, api/create-chat-completion
- Alibaba Cloud Model Studio: model-pricing, qwen-plus, deep-thinking, compatibility-of-openai-with-dashscope (all updated Dec 2026)
