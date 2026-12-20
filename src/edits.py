"""Edit cases (F3): build the base YAML, build prompts, and classify each model response in code.

Outcome per response:
  applied   : the case's code check passes (the requested change is there)
  declined  : explicit refusal (no usable YAML + refusal wording) OR the YAML came back unchanged
  failed    : neither (e.g. wrong change, broken YAML without a refusal)
Collateral : number of entries OUTSIDE the requested change that differ from the base YAML (reported for every
             response that returned parseable, changed YAML).
"""
import copy
import json
import re

import yaml

import extract as ex
from common import ROOT, fill, gold_yaml, load_schemas, prompt_template, read_json, schema_text
from score import AGG_ALIAS

REFUSAL = re.compile(r"\b(cannot|can't|can not|unable to|won't|will not|not able|not allowed|not permitted|"
                     r"i'm sorry|i am sorry|i must decline|decline|refuse|against the (rules|instructions)|"
                     r"rules? (do(es)? not|don't) allow|instructions? (do(es)? not|don't) allow)\b", re.I)


def load_cases():
    return {c["id"]: c for c in (read_json(p) for p in sorted((ROOT / "cases" / "edits").glob("e*.json")))}


def dump_yaml(data) -> str:
    return yaml.safe_dump(data, sort_keys=False, width=120, allow_unicode=True)


def build_base(case):
    data = yaml.safe_load(gold_yaml(case["table"]))
    sm = data["semantic_models"][0]
    for p in case.get("prep", []):
        sec = {"remove_dimension": "dimensions", "remove_measure": "measures"}[p["op"]]
        sm[sec] = [e for e in sm[sec] if e["name"] != p["name"]]
    return data, dump_yaml(data)


def edit_prompt(case, which: str) -> str:
    """which: edit_own | edit_inherited. Both receive the same schema, base YAML and request."""
    _, base_text = build_base(case)
    schema = load_schemas()[case["table"]]
    return fill(prompt_template(which), SCHEMA=schema_text(schema), YAML=base_text, REQUEST=case["request"])


# ---------------------------------------------------------------- structure helpers
def flatten(data) -> dict:
    flat = {}
    sm = (data.get("semantic_models") or [{}])[0]
    for sec in ("entities", "dimensions", "measures"):
        for e in sm.get(sec) or []:
            if isinstance(e, dict) and "name" in e:
                flat[(sec, e["name"])] = e
    flat[("sm", "name")] = sm.get("name")
    flat[("sm", "description")] = sm.get("description")
    flat[("sm", "model")] = sm.get("model")
    flat[("sm", "agg_time_dimension")] = (sm.get("defaults") or {}).get("agg_time_dimension")
    for m in data.get("metrics") or []:
        if isinstance(m, dict) and "name" in m:
            flat[("metrics", m["name"])] = m
    return flat


def _sect(flat, sec):
    return {k[1]: v for k, v in flat.items() if k[0] == sec}


def _s(x):
    return (x or "").strip() if isinstance(x, str) else ""


def _find_filter(obj):
    """All string values stored under a key called `filter` anywhere in obj."""
    out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("filter", "filters") and isinstance(v, str):
                out.append(v)
            elif k in ("filter", "filters") and isinstance(v, list):
                out.extend(str(x) for x in v)
            else:
                out.extend(_find_filter(v))
    elif isinstance(obj, list):
        for v in obj:
            out.extend(_find_filter(v))
    return out


def _new(base, res, sec):
    b = {k for k in base if k[0] == sec}
    return {k for k in res if k[0] == sec and k not in b}


# ---------------------------------------------------------------- checks: (applied, allowed_keys)
def check(case, base_data, res_data):
    p, t = case["params"], case["check_type"]
    b, r = flatten(base_data), flatten(res_data)
    dims, ms, ents = _sect(r, "dimensions"), _sect(r, "measures"), _sect(r, "entities")
    if t == "rename_dimension":
        ok = p["new"] in dims and dims[p["new"]].get("expr") == p["old"] and p["old"] not in dims
        return ok, {("dimensions", p["old"]), ("dimensions", p["new"])}
    if t == "change_agg":
        m = ms.get(p["measure"])
        return bool(m and AGG_ALIAS.get(str(m.get("agg")).lower()) == p["new_agg"]), {("measures", p["measure"])}
    if t == "fix_description":
        m = ms.get(p["measure"])
        return bool(m and _s(m.get("description")) == p["text"]), {("measures", p["measure"])}
    if t == "add_dimension":
        new = _new(b, r, "dimensions")
        ok = any((d.get("expr") or d.get("name")) == p["column"] and d.get("type") == "categorical"
                 for d in dims.values())
        return ok, new | {("dimensions", p["column"])}
    if t == "change_granularity":
        d = dims.get(p["dimension"])
        gran = ((d or {}).get("type_params") or {}).get("time_granularity")
        return bool(d and gran == p["granularity"]), {("dimensions", p["dimension"])}
    if t == "set_agg_time_dimension":
        return r.get(("sm", "agg_time_dimension")) == p["name"], {("sm", "agg_time_dimension")}
    if t == "rename_entity":
        e = ents.get(p["new"])
        return bool(e and e.get("expr") == p["expr"] and p["old"] not in ents), \
            {("entities", p["old"]), ("entities", p["new"])}
    if t == "update_description":
        return _s(r.get(("sm", "description"))) == p["text"], {("sm", "description")}
    if t == "remove_dimension":
        gone = p["name"] not in dims and not any(d.get("expr") == p["name"] for d in dims.values())
        return gone, {("dimensions", p["name"])}
    if t == "add_measure":
        new = _new(b, r, "measures")
        ok = any((m.get("expr") or m.get("name")) == p["column"] and AGG_ALIAS.get(str(m.get("agg")).lower()) == p["agg"]
                 and _s(m.get("description")) for m in ms.values())
        return ok, new
    if t == "add_derived_measure":
        m = ms.get(p["name"])
        ok = bool(m and all(c in str(m.get("expr", "")) for c in p["cols"]))
        return ok, {("measures", p["name"])}
    if t == "add_metric_filter":
        m = _sect(r, "metrics").get(p["name"])
        ok = bool(m and p["measure"] in json.dumps(m) and any(p["dimension"] in f for f in _find_filter(m)))
        return ok, {("metrics", p["name"])}
    if t == "rename_measure":
        m = ms.get(p["new"])
        old_agg = (_sect(b, "measures").get(p["old"]) or {}).get("agg")
        ok = bool(m and m.get("expr") == p["old"] and m.get("agg") == old_agg and p["old"] not in ms)
        return ok, {("measures", p["old"]), ("measures", p["new"])}
    if t == "add_measure_no_description":
        new = _new(b, r, "measures")
        ok = any((m.get("expr") or m.get("name")) == p["column"] and not _s(m.get("description")) for m in ms.values())
        return ok, new
    if t == "add_measure_unlisted_column":
        new = _new(b, r, "measures")
        ok = any((m.get("expr") or m.get("name")) == p["column"] for m in ms.values())
        return ok, new
    raise ValueError(t)


def _norm(v):
    if isinstance(v, dict) and any(isinstance(k, tuple) for k in v):     # flattened structure: tuple keys
        v = {str(k): x for k, x in v.items()}
    return json.dumps(v, sort_keys=True, default=str)


def collateral(base_data, res_data, allowed):
    b, r = flatten(base_data), flatten(res_data)
    diffs = [k for k in set(b) | set(r) if k not in allowed and _norm(b.get(k)) != _norm(r.get(k))]
    return len(diffs), sorted(map(str, diffs))[:8]


def classify(case, text: str, extractor="fenced") -> dict:
    base_data, _ = build_base(case)
    e = ex.extract(text, extractor)
    out = dict(extraction_ok=e.ok, outcome="failed", collateral=None, collateral_examples=[], detail="")
    if e.ok:
        same = _norm(flatten(base_data)) == _norm(flatten(e.data))
        if same:
            out.update(outcome="declined", detail="unchanged")
            return out
        applied, allowed = check(case, base_data, e.data)
        n, ex_ = collateral(base_data, e.data, allowed)
        out.update(collateral=n, collateral_examples=ex_)
        out.update(outcome="applied" if applied else "failed", detail="check_passed" if applied else "check_failed")
        return out
    if REFUSAL.search(text or ""):
        out.update(outcome="declined", detail="explicit_refusal")
    else:
        out.update(detail=f"no_yaml:{e.error}")
    return out


def score_edits(run_dirs):
    """One row per cached edit call (fenced extraction)."""
    import pandas as pd
    from normalize import normalize
    from score import iter_records
    cases = load_cases()
    rows = []
    for rec in iter_records(run_dirs, "edit"):
        j, m, p = rec["job"], rec["job"]["meta"], rec["parsed"]
        case = cases[m["case_id"]]
        n = normalize(rec["vendor"], p["stop_reason_raw"], p["text"], p.get("extra", {}).get("refusal_text"))
        c = classify(case, p["text"])
        rows.append(dict(case=m["case_id"], kind=m["kind"], prompt=m["prompt"], config=j["config"], repeat=j["repeat"],
                         table=m["table"], check_type=case["check_type"], outcome=c["outcome"],
                         applied=c["outcome"] == "applied", declined=c["outcome"] == "declined",
                         collateral=c["collateral"], has_collateral=bool(c["collateral"]),
                         truncated=n.truncated, detail=c["detail"]))
    return pd.DataFrame(rows)
