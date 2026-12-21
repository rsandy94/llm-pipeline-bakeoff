"""Generation scoring. Truncation is scored separately from wrong answers.

Primary metric: role_acc_all = columns whose predicted role equals the truth / ALL truth columns
(a missing column counts as wrong). Reported alongside: coverage, parse rate, role_acc_present, agg_acc,
invented columns, truncated (from the RAW stop reason via normalize.py).

Two matching regimes (sensitivity appendix):
  strict   : exact column names, exact roles, exact agg strings.
  tolerant : case-insensitive names, `x` accepted for `x_id`, primary~foreign entity, categorical~time dimension,
             agg aliases (avg/mean -> average, distinct_count -> count_distinct).
"""
import json
import re
import sys
from pathlib import Path

import pandas as pd

import extract as ex
import postpass
from common import ROOT, load_config, load_truth, read_json, safe
from normalize import normalize

AGG_ALIAS = {"avg": "average", "mean": "average", "average": "average", "sum": "sum", "count": "count",
             "count_distinct": "count_distinct", "distinct_count": "count_distinct", "countdistinct": "count_distinct",
             "min": "min", "max": "max"}
ROLE_CLASS = {"primary_entity": "entity", "foreign_entity": "entity", "categorical_dim": "dim", "time_dim": "dim",
              "measure": "measure"}


def role_map_from_yaml(data: dict) -> dict:
    """{column: {role, agg}} from parsed MetricFlow YAML. Column = `expr` if given else `name`."""
    out = {}
    for sm in (data or {}).get("semantic_models", []):
        for e in sm.get("entities") or []:
            if not isinstance(e, dict):
                continue
            col = str(e.get("expr") or e.get("name") or "")
            role = "primary_entity" if e.get("type") == "primary" else "foreign_entity"
            out.setdefault(col, {"role": role, "agg": None})
        for d in sm.get("dimensions") or []:
            if not isinstance(d, dict):
                continue
            col = str(d.get("expr") or d.get("name") or "")
            role = "time_dim" if d.get("type") == "time" else "categorical_dim"
            out.setdefault(col, {"role": role, "agg": None})
        for m in sm.get("measures") or []:
            if not isinstance(m, dict):
                continue
            col = str(m.get("expr") or m.get("name") or "")
            out.setdefault(col, {"role": "measure", "agg": m.get("agg")})
    return out


def _tolerant_names(pred: dict, truth_names: set) -> dict:
    low = {n.lower(): n for n in truth_names}
    out = {}
    for col, v in pred.items():
        c = col.strip().strip("`'\"").lower()
        name = low.get(c) or low.get(c + "_id") or col
        out.setdefault(name, v)
    return out


def _same_role(p, t, tolerant):
    return ROLE_CLASS[p] == ROLE_CLASS[t] if tolerant else p == t


def _same_agg(p, t, tolerant):
    if tolerant:
        return AGG_ALIAS.get(str(p).lower().strip()) == t
    return p == t


def column_correct(pred: dict, truth_cols: dict, tolerant=False) -> dict:
    """{truth column: (role_ok, agg_ok or None)}"""
    if tolerant:
        pred = _tolerant_names(pred, set(truth_cols))
    res = {}
    for col, t in truth_cols.items():
        p = pred.get(col)
        role_ok = p is not None and _same_role(p["role"], t["role"], tolerant)
        agg_ok = None
        if t["role"] == "measure":
            agg_ok = bool(role_ok and p["role"] == "measure" and _same_agg(p.get("agg"), t["agg"], tolerant))
        res[col] = (role_ok, agg_ok)
    return res


def score_roles(pred: dict, truth_cols: dict, tolerant=False) -> dict:
    if tolerant:
        pred = _tolerant_names(pred, set(truth_cols))
    cc = column_correct(pred, truth_cols, tolerant)
    n = len(truth_cols)
    present = sum(1 for c in truth_cols if c in pred)
    correct = sum(1 for r, _ in cc.values() if r)
    ms = [a for _, a in cc.values() if a is not None]
    invented = sum(1 for c in pred if c not in truth_cols)
    agg_acc = (sum(ms) / len(ms)) if ms else float("nan")
    return dict(n_truth=n, n_pred=len(pred), coverage=present / n, role_acc_all=correct / n,
                role_acc_present=(correct / present) if present else float("nan"),
                agg_acc=agg_acc, invented=invented,
                fully_correct=bool(correct == n and (not ms or all(ms)) and invented == 0))


def flips(pred_before: dict, pred_after: dict, truth_cols: dict, tolerant=False):
    """Per-column correct->wrong and wrong->correct counts caused by the post-pass (role correctness)."""
    b = column_correct(pred_before, truth_cols, tolerant)
    a = column_correct(pred_after, truth_cols, tolerant)
    c2w = sum(1 for c in truth_cols if b[c][0] and not a[c][0])
    w2c = sum(1 for c in truth_cols if not b[c][0] and a[c][0])
    return c2w, w2c


def score_record(rec: dict, truth: dict) -> list[dict]:
    """All metric rows for ONE cached generation call: extractor x postpass x tolerance."""
    job = rec["job"]
    table = job["case"]
    tcols = truth[table]["columns"]
    parsed = rec["parsed"]
    vendor = rec["vendor"]
    norm = normalize(vendor, parsed["stop_reason_raw"], parsed["text"], parsed.get("extra", {}).get("refusal_text"))
    base = dict(key=f"gen__{safe(table)}__{job['config']}__{job['cap']}__r{job['repeat']}",
                table=table, domain=truth[table]["domain"], wide=truth[table]["wide"], n_cols=len(tcols),
                config=job["config"], cap=job["cap"], repeat=job["repeat"], vendor=vendor,
                truncated=norm.truncated, refused=norm.refused, empty=norm.empty, unknown_stop=norm.unknown_stop,
                output_tokens=parsed["usage"].get("output_tokens"), reasoning_tokens=parsed["usage"].get("reasoning_tokens"),
                stop_reason_raw=parsed["stop_reason_raw"])
    rows = []
    for mode in ex.MODES + ex.POST_FREEZE_MODES:
        e = ex.extract(parsed["text"], mode)
        perr = None if e.ok else (e.error or "unknown").split("\n")[0][:60]   # first line of the failure reason
        pm = role_map_from_yaml(e.data) if e.ok else {}
        for pp in ("none",) + tuple(postpass.LISTS):
            if mode in ex.POST_FREEZE_MODES and pp != "none":
                continue          # the post-freeze extractor is reported without the post-pass only
            pm2 = pm if pp == "none" else postpass.apply(pm, pp)
            for tol in (False, True):
                s = score_roles(pm2, tcols, tol)
                c2w = w2c = 0
                if pp != "none":
                    c2w, w2c = flips(pm, pm2, tcols, tol)
                rows.append(dict(base, extractor=mode, postpass=pp, tolerant=tol, parsed=e.ok, parse_error=perr, repaired_lines=e.repaired,
                                 parsed_truncated=bool(e.ok and norm.truncated), c2w=c2w, w2c=w2c, **s))
    return rows


def iter_records(run_dirs, stage):
    for rd in run_dirs:
        for p in sorted((Path(rd) / "raw").glob(f"{stage}__*.json")):
            yield read_json(p)


def score_generation(run_dirs) -> pd.DataFrame:
    truth = load_truth()
    rows = []
    for rec in iter_records(run_dirs, "gen"):
        rows.extend(score_record(rec, truth))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    run_dirs = [Path(a) for a in sys.argv[1:]] or sorted((ROOT / "runs").glob("*"))
    df = score_generation(run_dirs)
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    df.to_csv(out / "scores_generation.csv", index=False)
    print(f"scored {len(df)} rows from {df[['table','config','cap','repeat']].drop_duplicates().shape[0]} calls")
