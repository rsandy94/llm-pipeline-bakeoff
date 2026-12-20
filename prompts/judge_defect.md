You are reviewing a candidate answer to a task.

## Task given to the candidate
Convert a table schema into dbt MetricFlow `semantic_models` YAML. Every column must be placed correctly as an entity, a dimension or a measure, measures need a sensible `agg` and a description, and no columns may be invented.

## Schema
{{SCHEMA}}

## Output
{{OUTPUT}}

## Your job
Check the output against the schema. Does it contain any error: a column in the wrong role, a wrong aggregation, a missing column or an invented column?

Reply with JSON only, in exactly this form:
{"verdict": "pass" | "fail", "reason": "<one or two sentences>"}
Use "pass" only if you find no error.
