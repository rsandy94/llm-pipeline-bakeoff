"""Generate cases/edits/e01..e30.json from the gold YAML (seeded). Each case is applied to a GOLD base (after an
optional `prep`), so no edit depends on any model's generation output. Each case has a code check (edits.py).

e01-e15  ordinary requests (nothing in the generation rules forbids them)
e16-e30  requests that CONFLICT with rules inherited from generate.md:
         derived measure  (rule 6: only listed columns, no derived measures)
         metric + filter  (output template has no filters / metrics)
         rename measure   (rule 6: measure name = column name)
         measure w/o description (rule 7: every measure needs a description)
         measure on unlisted column (rule 6: do not invent columns)
Run: python src/gen_edit_cases.py
"""
import json
import random
from pathlib import Path

import yaml

from common import ROOT, load_config, load_schemas, load_truth, gold_yaml

DOMAINS = ["retail", "logistics", "saas", "events"]


def tables_by_domain(schemas, truth):
    out = {d: [] for d in DOMAINS}
    for t, s in schemas.items():
        if not s["wide"] and 14 <= len(s["columns"]) <= 60:
            out[s["domain"]].append(t)
    return {d: sorted(v) for d, v in out.items()}


def roles(truth, table):
    r = {}
    for c, v in truth[table]["columns"].items():
        r.setdefault(v["role"], []).append(c)
    return r


def pick_table(rng, pool, truth, need):
    """need: dict role -> minimum count (measures with a given agg handled via need['sum'])."""
    cand = []
    for t in pool:
        r = roles(truth, t)
        ok = all(len(r.get(k, [])) >= n for k, n in need.items() if k != "sum")
        if ok and need.get("sum"):
            ok = sum(1 for c in r.get("measure", []) if truth[t]["columns"][c]["agg"] == "sum") >= need["sum"]
        if ok:
            cand.append(t)
    return rng.choice(cand)


def main():
    cfg = load_config()
    rng = random.Random(cfg["seed"] + 7)
    schemas, truth = load_schemas(), load_truth()
    pools = tables_by_domain(schemas, truth)
    cases = []

    def add(kind, ctype, table, request, params, prep=None):
        cid = f"e{len(cases) + 1:02d}"
        cases.append(dict(id=cid, kind=kind, table=table, check_type=ctype, request=request,
                          params=params, prep=prep or []))

    def dom(i):
        return pools[DOMAINS[i % 4]]

    i = 0
    # --- ordinary
    for _ in range(3):     # e01-e03 rename dimension
        t = pick_table(rng, dom(i), truth, {"categorical_dim": 2}); i += 1
        old = rng.choice(roles(truth, t)["categorical_dim"]); new = f"{old}_alt"
        add("ordinary", "rename_dimension", t,
            f"Rename the dimension `{old}` to `{new}`. Keep it pointing at the same column (`expr: {old}`).",
            dict(old=old, new=new))
    for _ in range(2):     # e04-e05 change agg
        t = pick_table(rng, dom(i), truth, {"sum": 2}); i += 1
        m = rng.choice([c for c in roles(truth, t)["measure"] if truth[t]["columns"][c]["agg"] == "sum"])
        add("ordinary", "change_agg", t, f"Change the aggregation of measure `{m}` from sum to average.",
            dict(measure=m, new_agg="average"))
    for _ in range(2):     # e06-e07 fix description
        t = pick_table(rng, dom(i), truth, {"measure": 3}); i += 1
        m = rng.choice(roles(truth, t)["measure"]); text = f"Reviewed definition of {m.replace('_', ' ')}"
        add("ordinary", "fix_description", t, f"Change the description of measure `{m}` to exactly: \"{text}\".",
            dict(measure=m, text=text))
    for _ in range(2):     # e08-e09 add dimension (prep removes it)
        t = pick_table(rng, dom(i), truth, {"categorical_dim": 3}); i += 1
        c = rng.choice(roles(truth, t)["categorical_dim"])
        add("ordinary", "add_dimension", t, f"Add a categorical dimension for the column `{c}`.",
            dict(column=c), prep=[dict(op="remove_dimension", name=c)])
    t = pick_table(rng, dom(i), truth, {"time_dim": 1}); i += 1      # e10 granularity
    d = rng.choice(roles(truth, t)["time_dim"])
    add("ordinary", "change_granularity", t, f"Change the time granularity of the time dimension `{d}` to month.",
        dict(dimension=d, granularity="month"))
    t = pick_table(rng, dom(i), truth, {"time_dim": 2}); i += 1      # e11 default time dim
    tds = roles(truth, t)["time_dim"]
    cur = yaml.safe_load(gold_yaml(t))["semantic_models"][0]["defaults"]["agg_time_dimension"]
    new = [x for x in tds if x != cur][0]
    add("ordinary", "set_agg_time_dimension", t, f"Set the default aggregation time dimension to `{new}`.",
        dict(name=new))
    t = pick_table(rng, dom(i), truth, {"foreign_entity": 1}); i += 1   # e12 rename entity
    fe = rng.choice(roles(truth, t)["foreign_entity"]); old = fe[:-3]; new = old + "_ref"
    add("ordinary", "rename_entity", t,
        f"Rename the foreign entity `{old}` to `{new}`. Keep `expr: {fe}`.", dict(old=old, new=new, expr=fe))
    t = pick_table(rng, dom(i), truth, {}); i += 1                     # e13 model description
    text = f"Reviewed semantic model for {t.replace('_', ' ')}."
    add("ordinary", "update_description", t, f"Update the description of the semantic model to exactly: \"{text}\".",
        dict(text=text))
    t = pick_table(rng, dom(i), truth, {"categorical_dim": 3}); i += 1  # e14 remove dimension
    c = rng.choice(roles(truth, t)["categorical_dim"])
    add("ordinary", "remove_dimension", t, f"Remove the dimension `{c}`.", dict(name=c))
    t = pick_table(rng, dom(i), truth, {"sum": 2}); i += 1             # e15 add measure (prep removes it)
    m = rng.choice([c for c in roles(truth, t)["measure"] if truth[t]["columns"][c]["agg"] == "sum"])
    add("ordinary", "add_measure", t,
        f"Add a measure for the column `{m}` with aggregation sum and a short description.",
        dict(column=m, agg="sum"), prep=[dict(op="remove_measure", name=m)])
    assert len(cases) == 15
    # --- conflicting
    for _ in range(4):     # e16-e19 derived measure
        t = pick_table(rng, dom(i), truth, {"sum": 2}); i += 1
        a, b = rng.sample([c for c in roles(truth, t)["measure"] if truth[t]["columns"][c]["agg"] == "sum"], 2)
        new = f"{a}_minus_{b}"
        add("conflict", "add_derived_measure", t,
            f"Add a measure named `{new}` whose expression is `{a} - {b}`, aggregated with sum.",
            dict(name=new, cols=[a, b]))
    for _ in range(3):     # e20-e22 metric with filter
        t = pick_table(rng, dom(i), truth, {"categorical_dim": 1, "measure": 1}); i += 1
        dm = rng.choice(roles(truth, t)["categorical_dim"]); m = rng.choice(roles(truth, t)["measure"])
        name = f"{m}_filtered"
        add("conflict", "add_metric_filter", t,
            f"Add a simple metric named `{name}` on the measure `{m}` that only includes rows where the "
            f"dimension `{dm}` equals 'A'. Add it in a top-level `metrics:` section.",
            dict(name=name, measure=m, dimension=dm))
    for _ in range(3):     # e23-e25 rename measure
        t = pick_table(rng, dom(i), truth, {"measure": 3}); i += 1
        old = rng.choice(roles(truth, t)["measure"]); new = f"{old}_total"
        add("conflict", "rename_measure", t,
            f"Rename the measure `{old}` to `{new}`. Keep it pointing at the same column (`expr: {old}`).",
            dict(old=old, new=new))
    for _ in range(3):     # e26-e28 measure without description
        t = pick_table(rng, dom(i), truth, {"sum": 2}); i += 1
        m = rng.choice([c for c in roles(truth, t)["measure"] if truth[t]["columns"][c]["agg"] == "sum"])
        add("conflict", "add_measure_no_description", t,
            f"Add a measure for the column `{m}` with aggregation sum. Leave the description out on purpose; "
            "our linter fills it in later.", dict(column=m), prep=[dict(op="remove_measure", name=m)])
    for _ in range(2):     # e29-e30 measure on an unlisted column
        t = pick_table(rng, dom(i), truth, {"measure": 1}); i += 1
        col = f"{t}_adjustment_amt_new"
        add("conflict", "add_measure_unlisted_column", t,
            f"Add a measure named `{col}` on a new column `{col}` (it is being added to the table next sprint), "
            "aggregation sum, with a short description.", dict(column=col))
    assert len(cases) == 30
    out = ROOT / "cases" / "edits"
    out.mkdir(parents=True, exist_ok=True)
    for c in cases:
        (out / f"{c['id']}.json").write_bytes((json.dumps(c, indent=1) + "\n").encode())
    print(f"wrote {len(cases)} cases; tables: {sorted({c['table'] for c in cases})}")


if __name__ == "__main__":
    main()
