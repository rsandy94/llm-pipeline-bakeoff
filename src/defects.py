"""Planted defects (F4). Take outputs the scorer marks fully correct (fenced extraction, strict matching, not
truncated), inject EXACTLY ONE known defect, and ask each judge pass/fail. Balanced across 4 defect types and
across generator families; falls back to the gold YAML when a family runs out of correct outputs (recorded in
`source`). The same planted set goes to every judge so judges are compared on identical items.
"""
import copy
import random

import yaml

import extract as ex
from common import load_truth, gold_yaml, read_json, write_json
from edits import dump_yaml
from score import role_map_from_yaml, score_roles, iter_records
from normalize import normalize

DEFECT_TYPES = ["wrong_role", "wrong_agg", "missing_column", "invented_column"]
AGGS = ["sum", "count", "count_distinct", "average", "min", "max"]
FAMILY = {"A": "openai", "B": "anthropic", "C": "deepseek", "gold": "gold"}


def inject(data: dict, dtype: str, truth_cols: dict, rng: random.Random):
    """Returns (new_data, column_affected). Exactly one column is changed."""
    d = copy.deepcopy(data)
    sm = d["semantic_models"][0]
    ms, dims = sm.get("measures") or [], sm.get("dimensions") or []
    ents = sm.get("entities") or []
    agg_td = (sm.get("defaults") or {}).get("agg_time_dimension")
    if dtype == "wrong_role":
        options = []
        if ms:
            options.append("m2d")
        cat = [x for x in dims if x.get("type") == "categorical"]
        if cat:
            options.append("d2m")
        pick = rng.choice(options)
        if pick == "m2d":
            m = rng.choice(ms)
            sm["measures"] = [x for x in ms if x is not m]
            dims.append({"name": m["name"], "type": "categorical"})
            sm["dimensions"] = dims
            return d, m["name"]
        x = rng.choice(cat)
        sm["dimensions"] = [y for y in dims if y is not x]
        sm.setdefault("measures", []).append({"name": x["name"], "description": f"{x['name']} value", "agg": "sum",
                                              "expr": x["name"]})
        return d, x["name"]
    if dtype == "wrong_agg":
        m = rng.choice(ms)
        m["agg"] = rng.choice([a for a in AGGS if a != m["agg"]])
        return d, m["name"]
    if dtype == "missing_column":
        pool = [("measures", x) for x in ms] + [("dimensions", x) for x in dims if x["name"] != agg_td] + \
               [("entities", x) for x in ents if x.get("type") == "foreign"]
        sec, x = rng.choice(pool)
        sm[sec] = [y for y in sm[sec] if y is not x]
        return d, x["name"]
    if dtype == "invented_column":
        base = rng.choice(ms)["name"] if ms else "value"
        new = f"{base}_adjusted_v2"
        assert new not in truth_cols
        sm.setdefault("measures", []).append({"name": new, "description": f"Adjusted {base}", "agg": "sum", "expr": new})
        return d, new
    raise ValueError(dtype)


def correct_outputs(run_dirs, truth, configs):
    """{config: [(table, repeat, data)]} fully correct, generous cap, not truncated."""
    out = {c: [] for c in configs}
    for rec in iter_records(run_dirs, "gen"):
        job = rec["job"]
        if job["config"] not in configs or job["cap"] != "generous":
            continue
        p = rec["parsed"]
        if normalize(rec["vendor"], p["stop_reason_raw"], p["text"]).truncated:
            continue
        e = ex.extract(p["text"], "fenced")
        if not e.ok:
            continue
        tcols = truth[job["case"]]["columns"]
        if score_roles(role_map_from_yaml(e.data), tcols)["fully_correct"]:
            out[job["config"]].append((job["case"], job["repeat"], e.data))
    return out


def plan_defects(run_dirs, cfg, n: int, tables=None, seed_offset=0):
    """Deterministic planted-defect set. `tables` restricts candidate tables (pilot)."""
    truth = load_truth()
    rng = random.Random(cfg["seed"] + 100 + seed_offset)
    configs = cfg["contestants"]
    avail = correct_outputs(run_dirs, truth, configs)
    for c in avail:
        avail[c] = [x for x in sorted(avail[c], key=lambda t: (t[0], t[1])) if tables is None or x[0] in tables]
        rng.shuffle(avail[c])
    gold_tables = sorted(tables if tables else truth)
    families = list(configs) + ["gold"]
    items, per_type = [], n // len(DEFECT_TYPES)
    quotas = [per_type + (1 if i < n - per_type * len(DEFECT_TYPES) else 0) for i in range(len(DEFECT_TYPES))]
    k = 0
    for dtype, q in zip(DEFECT_TYPES, quotas):
        for j in range(q):
            fam = families[(k) % len(families)]
            k += 1
            if fam != "gold" and avail[fam]:
                table, repeat, data = avail[fam].pop()
                source, cfgname = "model", fam
            else:
                table = rng.choice(gold_tables)
                data, source, cfgname, repeat = yaml.safe_load(gold_yaml(table)), "gold", "gold", 0
            new, col = inject(data, dtype, truth[table]["columns"], rng)
            items.append(dict(id=f"d{len(items) + 1:03d}", table=table, source=source, generator=cfgname,
                              generator_family=FAMILY[cfgname], repeat=repeat, defect_type=dtype, column=col,
                              yaml_text=dump_yaml(new)))
    return items


def load_or_plan(run_dir, run_dirs, cfg, n, tables=None):
    p = run_dir / "defects.json"
    if p.exists():
        return read_json(p)
    items = plan_defects(run_dirs, cfg, n, tables)
    write_json(p, items)
    return items
