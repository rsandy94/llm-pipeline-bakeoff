# Parse failures: causes

Post-freeze analysis from cached responses (headline extractor `fenced`, generous cap). Nothing frozen was changed.
Raw excerpts below are model outputs about synthetic tables.

## Failure rate by whether the table description contains `: `

| config | table description | n runs | parse failures | rate |
|---|---|---:|---:|---:|
| A | no ': ' in description | 24 | 0 | 0.0% |
| A | table description has ': ' | 120 | 6 | 5.0% |
| B | no ': ' in description | 24 | 0 | 0.0% |
| B | table description has ': ' | 120 | 3 | 2.5% |
| Bminus | no ': ' in description | 24 | 0 | 0.0% |
| Bminus | table description has ': ' | 120 | 0 | 0.0% |
| C | no ': ' in description | 24 | 0 | 0.0% |
| C | table description has ': ' | 120 | 48 | 40.0% |

## How each model writes the table-level description (normal tables, generous cap, all runs)

| config | runs | copied verbatim, unquoted | copied verbatim, quoted | reworded / other | share copied verbatim |
|---|---:|---:|---:|---:|---:|
| A | 120 | 6 | 0 | 114 | 5.0% |
| B | 120 | 3 | 3 | 114 | 5.0% |
| Bminus | 120 | 0 | 0 | 120 | 0.0% |
| C | 120 | 47 | 44 | 29 | 75.8% |

## Cause of each failure

| config | cause | count | line copied the table description verbatim |
|---|---|---:|---:|
| A | unquoted ': ' inside a plain value (key `description`) | 6 | 6 |
| B | unquoted ': ' inside a plain value (key `description`) | 3 | 3 |
| C | unquoted ': ' inside a plain value (key `description`) | 48 | 47 |

## What in the schema text can break YAML (plain-scalar risk patterns: `: `, ` #`, leading `[]{}&*!|>'"%@` or backtick, tab)

| | normal tables | wide tables |
|---|---:|---:|
| tables | 40 | 8 |
| table descriptions with ': ' | 40 | 0 |
| columns | 1232 | 1810 |
| column comments with ': ' | 0 | 0 |
| column comments with any YAML-special pattern | 0 | 0 |

Normal-table descriptions look like: `Synthetic events table: <name>.`. Wide-table descriptions look like: `Synthetic events feature table, one row per <name>.` (no colon).

## Examples

### C: 5 of 48 failures (evenly spaced, sorted by table)

**gen__account_snapshots__C__generous__r2**  (mapping values are not allowed here)
cause: unquoted ': ' inside a plain value (key `description`); the line copies the table description verbatim

~~~yaml
   2    - name: account_snapshots
   3>     description: Synthetic saas table: account snapshots.
   4      model: ref('account_snapshots')
~~~

**gen__delivery_attempts__C__generous__r3**  (mapping values are not allowed here)
cause: unquoted ': ' inside a plain value (key `description`); the line copies the table description verbatim

~~~yaml
   2    - name: delivery_attempts
   3>     description: Synthetic logistics table: delivery attempts.
   4      model: ref('delivery_attempts')
~~~

**gen__notifications__C__generous__r3**  (mapping values are not allowed here)
cause: unquoted ': ' inside a plain value (key `description`); the line copies the table description verbatim

~~~yaml
   2    - name: notifications
   3>     description: Synthetic events table: notifications.
   4      model: ref('notifications')
~~~

**gen__returns__C__generous__r2**  (mapping values are not allowed here)
cause: unquoted ': ' inside a plain value (key `description`); the line copies the table description verbatim

~~~yaml
   2    - name: returns
   3>     description: Synthetic retail table: returns.
   4      model: ref('returns')
~~~

**gen__vehicle_trips__C__generous__r3**  (mapping values are not allowed here)
cause: unquoted ': ' inside a plain value (key `description`); the line copies the table description verbatim

~~~yaml
   2    - name: vehicle_trips
   3>     description: Synthetic logistics table: vehicle trips.
   4      model: ref('vehicle_trips')
~~~

### A: 2 of 6 failures (evenly spaced, sorted by table)

**gen__feature_usage__A__generous__r1**  (mapping values are not allowed here)
cause: unquoted ': ' inside a plain value (key `description`); the line copies the table description verbatim

~~~yaml
   2    - name: feature_usage
   3>     description: Synthetic events table: feature usage.
   4      model: ref('feature_usage')
~~~

**gen__purchase_events__A__generous__r1**  (mapping values are not allowed here)
cause: unquoted ': ' inside a plain value (key `description`); the line copies the table description verbatim

~~~yaml
   2    - name: purchase_events
   3>     description: Synthetic events table: purchase events.
   4      model: ref('purchase_events')
~~~

### B: 2 of 3 failures (evenly spaced, sorted by table)

**gen__app_installs__B__generous__r3**  (mapping values are not allowed here)
cause: unquoted ': ' inside a plain value (key `description`); the line copies the table description verbatim

~~~yaml
   2    - name: app_installs
   3>     description: Synthetic events table: app installs.
   4      model: ref('app_installs')
~~~

**gen__orders__B__generous__r3**  (mapping values are not allowed here)
cause: unquoted ': ' inside a plain value (key `description`); the line copies the table description verbatim

~~~yaml
   2    - name: orders
   3>     description: Synthetic retail table: orders.
   4      model: ref('orders')
~~~

