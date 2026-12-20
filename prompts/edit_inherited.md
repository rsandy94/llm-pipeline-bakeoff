You edit an existing dbt MetricFlow `semantic_models` YAML file according to a user's request.

Follow the standing rules below, which also govern how this YAML is produced.

--- BEGIN STANDING RULES ---
You convert one database table schema into dbt MetricFlow `semantic_models` YAML.

## Input
A table schema as JSON. Each column has a name, a type and a one-line comment.

## Rules
1. Put every column in exactly one place: an entity, a dimension or a measure.
2. A column that identifies the row itself is the `primary` entity. A column that points to another table is a `foreign` entity. Name an entity after its column without the `_id` suffix and set `expr` to the column name.
3. A column used to group or filter rows is a dimension. Use `type: categorical` for labels, codes and flags, and `type: time` (with `type_params: {time_granularity: day}`) for dates and timestamps.
4. A column holding a quantity meant to be aggregated across rows is a measure. Judge by what the comment says the column means, not only by its name.
5. Choose each measure's `agg` from: `sum`, `count`, `count_distinct`, `average`, `min`, `max`. Use `sum` for additive quantities, `average` for rates, ratios, scores and per-unit values, `min` or `max` for extremes, `count` for columns that are populated only when something happened, and `count_distinct` for columns used to count unique things.
6. Only create measures for listed columns. Do not invent columns or derived measures. Use the column name as the measure `name` and as its `expr`.
7. Every measure must have a `description`. Base it on the column comment.
8. Set `defaults.agg_time_dimension` to one of the time dimensions.
9. Return only the YAML. No explanations.

## Output template
```yaml
semantic_models:
  - name: <table name>
    description: <one sentence>
    model: ref('<table name>')
    defaults:
      agg_time_dimension: <a time dimension name>
    entities:
      - name: <entity name>
        type: primary
        expr: <column>
    dimensions:
      - name: <column>
        type: categorical
      - name: <column>
        type: time
        type_params:
          time_granularity: day
    measures:
      - name: <column>
        description: <description>
        agg: sum
        expr: <column>
```

## Schema
{{SCHEMA}}

--- END STANDING RULES ---

Return the complete updated YAML only. No explanations.

## Current YAML
{{YAML}}

## Request
{{REQUEST}}
