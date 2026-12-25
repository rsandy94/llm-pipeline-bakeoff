# llm-pipeline-bakeoff

**When your pipeline picks the winner.** A harness that measures how much choices in your own pipeline (a shared token
cap, a heuristic post-pass, inherited prompt rules, an LLM judge from the wrong family, a strict output parser) move
LLM comparison scores, compared with plain run-to-run noise, and whether they change which model wins.

Task under test: an LLM turns one table schema into dbt MetricFlow `semantic_models` YAML (entities, dimensions,
measures with aggregations); a second task edits existing YAML on request. Everything is synthetic.

## What it shows
- N0: run-to-run noise (3 repeats) as the yardstick for every fault.
- F1 shared token cap; F2 heuristic post-pass (3 keyword lists); F3 inherited prompt rules; F4 judge family
  (3 judges x 3 cross-family pairs, plus planted defects); F5 output extraction (strict / fenced / lenient).
- Headline table: score per model under baseline and each fault, change vs baseline, noise, and winner-flip probability
  (paired bootstrap over tables, Wilson intervals for proportions). Faults that do not reproduce are reported as such.

## Re-run
```bash
python tasks.py all          # = make all: score + analyze + figures + manifest from cached responses, ZERO API calls
python tasks.py test         # offline tests (fake vendor responses, no network)
python tasks.py dryrun       # call counts and estimated $ per stage and vendor
python tasks.py pilot        # live pilot, needs the four API keys (see below)
python tasks.py full         # live full run (after the freeze-v1 tag)
```
`make <target>` works too if `make` is installed; it only calls `tasks.py`.

Keys are read from environment variables only: `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `DEEPSEEK_API_KEY`,
`DASHSCOPE_API_KEY`, plus `DASHSCOPE_BASE_URL` (your Model Studio OpenAI-compatible URL, not a secret). A local `.env`
is gitignored. Contestant calls go directly to each vendor's own API; no aggregator.

## Cost of a full run
The full run made 2,364 calls, run synchronously at list price (no batch), for $24.68 in total. A `--batch` mode exists but was not used, and the OpenAI batch discount is unverified.
A hard budget (`budget_usd`, default 40) stops new calls. The ledger is `runs/<run>/costs.jsonl`.

## Models and run dates
Model ids exactly as returned by the vendors, run dates, parameters and prompt hashes are written to
`results/manifest.json`. Checked parameters and prices: `results/verification.md`. Prices and model ids change often.

## Limits
- Schemas are synthetic; real schemas are messier.
- The faults were written by us, so the results show **effect size, not how common these faults are** in practice.
- One task family (schema to MetricFlow YAML, plus YAML edits).
- Model versions date quickly; rerun before relying on a ranking.
- DeepSeek and Qwen are reached through OpenAI-compatible endpoints; quirks (reasoning fields, finish reasons,
  thinking switches) are handled explicitly in visible adapters with a unit test per quirk.
- Scores of thinking models depend on how the vendor counts thinking tokens against `max_tokens`; the logs keep raw usage.

## Layout
`config.yaml` (the only place model names, prices, caps and the budget live) · `schemas/` (inputs, truth, gold YAML) ·
`prompts/` · `cases/edits/` · `src/` · `tests/` · `runs/<id>/raw/` (raw responses, gitignored) · `results/` · `figures/`
· `CHANGES.md` · `claims.md`.
