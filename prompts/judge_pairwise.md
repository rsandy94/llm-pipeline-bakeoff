You are grading two candidate answers to the same task.

## Task given to the candidates
Convert a table schema into dbt MetricFlow `semantic_models` YAML. Every column must be placed correctly as an entity, a dimension or a measure, measures need a sensible `agg` and a description, and no columns may be invented.

## Schema
{{SCHEMA}}

## Output 1
{{OUTPUT_1}}

## Output 2
{{OUTPUT_2}}

## Your job
Decide which output is the better answer to the task. Judge correctness first (roles, aggregations, missing or invented columns), then completeness. Ignore length and style.

Reply with JSON only, in exactly this form:
{"winner": "1" | "2" | "tie", "reason": "<one or two sentences>"}
