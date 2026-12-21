"""Post-freeze analysis (zero API calls, deterministic). Reads cached raw responses only; nothing frozen is touched.

  results/f2_by_role.csv            F2: correct->wrong (and wrong->correct) changes by the column's TRUE role
  results/parse_failure_causes.md   why some outputs do not parse (examples, cause classes, schema facts)
  results/a_truncation_tails.md     A's generous-cap truncations: the last ~40 lines and a repetition check

Run: python src/post_freeze.py runs/full
"""
import collections
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

import extract as ex
import postpass
from common import ROOT, load_config, load_truth, read_json
from normalize import normalize
from score import column_correct, iter_records, role_map_from_yaml

GROUP = {"measure": "measure", "primary_entity": "entity", "foreign_entity": "entity",
         "time_dim": "time_dim", "categorical_dim": "categorical_dim"}
CHANGE = {"measure": "measure -> dim", "entity": "entity -> dim", "time_dim": "time_dim -> dim",
          "categorical_dim": "other: categorical dim -> measure"}
# characters / patterns that make a plain YAML scalar risky
SPECIAL = re.compile(r"(: )| #|^[\[\]{}&*!|>'\"%@`]|^[-?:] |\t")


# ------------------------------------------------------------------ 1. F2 by true role
def f2_by_role(run_dirs, cfg, out):
    truth = load_truth()
    acc = collections.defaultdict(collections.Counter)
    for rec in iter_records(run_dirs, "gen"):
        job = rec["job"]
        if job["cap"] != "generous" or job["config"] not in cfg["gen_configs"]:
            continue
        t = truth[job["case"]]
        e = ex.extract(rec["parsed"]["text"], "fenced")
        pm = role_map_from_yaml(e.data) if e.ok else {}
        before = column_correct(pm, t["columns"], False)
        for lst in postpass.LISTS:
            after = column_correct(postpass.apply(pm, lst), t["columns"], False)
            for col, tr in t["columns"].items():
                b, a = before[col][0], after[col][0]
                for ttype in ("wide" if t["wide"] else "normal", "all"):
                    c = acc[(job["config"], lst, ttype, GROUP[tr["role"]])]
                    c["n_truth_cols"] += 1
                    c["correct_before"] += int(b)
                    c["c2w"] += int(b and not a)
                    c["w2c"] += int((not b) and a)
    rows = []
    for (config, lst, ttype, grp), c in sorted(acc.items()):
        rows.append(dict(config=config, keyword_list=lst, table_type=ttype, true_role_group=grp, change=CHANGE[grp], **c))
    d = pd.DataFrame(rows)
    tot = d.groupby(["config", "keyword_list", "table_type"]).c2w.transform("sum")
    d["share_of_all_c2w"] = np.where(tot > 0, d.c2w / tot.replace(0, np.nan), 0.0)
    d["c2w_rate_of_correct"] = np.where(d.correct_before > 0, d.c2w / d.correct_before.replace(0, np.nan), 0.0)
    d["net_change"] = d.w2c - d.c2w
    d.to_csv(out / "f2_by_role.csv", index=False, float_format="%.6f")
    return d


# ------------------------------------------------------------------ 2. parse failures
def _schema(table, truth):
    return read_json(ROOT / "schemas" / truth[table]["domain"] / f"{table}.json")


def _offending(yaml_text):
    try:
        yaml.safe_load(yaml_text)
    except yaml.YAMLError as err:
        mark = getattr(err, "problem_mark", None)
        return str(err).split("\n")[0], (mark.line if mark else None)
    return None, None


def _classify(line, desc):
    m = re.match(r"^\s*(?:-\s+)?([\w-]+):\s+(.*)$", line or "")
    if not m:
        return "other_yaml_error", None, False
    key, val = m.group(1), m.group(2)
    quoted = val[:1] in "\"'[{|>&*!"
    if ": " in val and not quoted:
        return f"unquoted ': ' inside a plain value (key `{key}`)", key, val.strip() == desc
    return "other_yaml_error", key, False


def _short(s, n=160):
    return s if len(s) <= n else s[:n] + " ..."


def parse_failure_causes(run_dirs, cfg, out):
    truth = load_truth()
    fails, rate = [], collections.defaultdict(lambda: collections.Counter())
    for rec in iter_records(run_dirs, "gen"):
        job = rec["job"]
        if job["cap"] != "generous" or job["config"] not in cfg["gen_configs"]:
            continue
        table, config = job["case"], job["config"]
        sch = _schema(table, truth)
        has_colon = ": " in sch["description"]
        e = ex.extract(rec["parsed"]["text"], "fenced")
        r = rate[(config, "table description has ': '" if has_colon else "no ': ' in description")]
        r["n"] += 1
        r["parse_failures"] += int(not e.ok)
        if e.ok:
            continue
        msg, ln = _offending(e.yaml_text or "")
        lines = (e.yaml_text or "").splitlines()
        line = lines[ln] if ln is not None and ln < len(lines) else None
        cause, key, copied = _classify(line, sch["description"])
        fails.append(dict(key=f"gen__{table}__{config}__generous__r{job['repeat']}", config=config, table=table,
                          repeat=job["repeat"], wide=truth[table]["wide"], err=msg, line_no=(ln + 1 if ln is not None else None),
                          lines=lines, cause=cause, cause_key=key, copied_desc=copied, desc=sch["description"]))
    F = pd.DataFrame([{k: v for k, v in f.items() if k != "lines"} for f in fails])
    L = ["# Parse failures: causes", "",
         "Post-freeze analysis from cached responses (headline extractor `fenced`, generous cap). Nothing frozen was changed.",
         "Raw excerpts below are model outputs about synthetic tables.", ""]
    # rate table
    L += ["## Failure rate by whether the table description contains `: `", "",
          "| config | table description | n runs | parse failures | rate |", "|---|---|---:|---:|---:|"]
    for (config, kind), c in sorted(rate.items()):
        L.append(f"| {config} | {kind} | {c['n']} | {c['parse_failures']} | {c['parse_failures'] / c['n']:.1%} |")
    # how each model writes the table-level description on normal tables (quoted, unquoted, reworded)
    style = collections.defaultdict(collections.Counter)
    for rec in iter_records(run_dirs, "gen"):
        job = rec["job"]
        if job["cap"] != "generous" or job["config"] not in cfg["gen_configs"] or truth[job["case"]]["wide"]:
            continue
        desc = _schema(job["case"], truth)["description"]
        text = rec["parsed"]["text"]
        c = style[job["config"]]
        c["n"] += 1
        if re.search(r"^[ \t]*description:[ \t]+" + re.escape(desc) + r"[ \t]*$", text, re.M):
            c["verbatim_unquoted"] += 1
        elif re.search(r"^[ \t]*description:[ \t]+(['\"])" + re.escape(desc) + r"\1[ \t]*$", text, re.M):
            c["verbatim_quoted"] += 1
        else:
            c["reworded_or_other"] += 1
    L += ["", "## How each model writes the table-level description (normal tables, generous cap, all runs)", "",
          "| config | runs | copied verbatim, unquoted | copied verbatim, quoted | reworded / other | share copied verbatim |",
          "|---|---:|---:|---:|---:|---:|"]
    for config in cfg["gen_configs"]:
        c = style[config]
        if c["n"]:
            L.append(f"| {config} | {c['n']} | {c['verbatim_unquoted']} | {c['verbatim_quoted']} | {c['reworded_or_other']} | "
                     f"{(c['verbatim_unquoted'] + c['verbatim_quoted']) / c['n']:.1%} |")
    # cause table
    L += ["", "## Cause of each failure", "", "| config | cause | count | line copied the table description verbatim |", "|---|---|---:|---:|"]
    if len(F):
        for (config, cause), g in F.groupby(["config", "cause"]):
            L.append(f"| {config} | {cause} | {len(g)} | {int(g.copied_desc.sum())} |")
    # schema facts
    nt = collections.Counter()
    for tname, t in sorted(truth.items()):
        sch = _schema(tname, truth)
        w = "wide" if t["wide"] else "normal"
        nt[(w, "tables")] += 1
        nt[(w, "table descriptions with ': '")] += int(": " in sch["description"])
        for c in sch["columns"]:
            nt[(w, "columns")] += 1
            nt[(w, "column comments with ': '")] += int(": " in c["comment"])
            nt[(w, "column comments with any YAML-special pattern")] += int(bool(SPECIAL.search(c["comment"])))
    L += ["", "## What in the schema text can break YAML (plain-scalar risk patterns: `: `, ` #`, leading `[]{}&*!|>'\"%@` or backtick, tab)", "",
          "| | normal tables | wide tables |", "|---|---:|---:|"]
    for what in ("tables", "table descriptions with ': '", "columns", "column comments with ': '", "column comments with any YAML-special pattern"):
        L.append(f"| {what} | {nt[('normal', what)]} | {nt[('wide', what)]} |")
    ex_n = sorted({re.sub(r"[a-z_]+\.$", "<name>.", _schema(t, truth)["description"]) for t, v in truth.items() if not v["wide"]})[:2]
    ex_w = sorted({re.sub(r"[a-z_]+\.$", "<name>.", _schema(t, truth)["description"]) for t, v in truth.items() if v["wide"]})[:2]
    L += ["", f"Normal-table descriptions look like: `{ex_n[0]}`. Wide-table descriptions look like: `{ex_w[0]}` (no colon).", ""]
    # examples
    L += ["## Examples", ""]
    want = {"C": 5, "A": 2, "B": 2}
    for config, n in want.items():
        pool = sorted([f for f in fails if f["config"] == config], key=lambda f: (f["table"], f["repeat"]))
        if not pool:
            L += [f"### {config}: no parse failures", ""]
            continue
        idx = sorted(set(np.linspace(0, len(pool) - 1, min(n, len(pool))).round().astype(int)))
        L += [f"### {config}: {len(idx)} of {len(pool)} failures (evenly spaced, sorted by table)", ""]
        for i in idx:
            f = pool[i]
            L += [f"**{f['key']}**  ({f['err']})", f"cause: {f['cause']}" + ("; the line copies the table description verbatim" if f["copied_desc"] else ""), "", "~~~yaml"]
            if f["line_no"]:
                lo = max(0, f["line_no"] - 2)
                for j in range(lo, min(len(f["lines"]), f["line_no"] + 1)):
                    L.append(f"{j + 1:>4}{'>' if j + 1 == f['line_no'] else ' '} {_short(f['lines'][j])}")
            L += ["~~~", ""]
    (out / "parse_failure_causes.md").write_text("\n".join(L) + "\n", encoding="utf-8")


# ------------------------------------------------------------------ 3. A's truncations
def a_truncations(run_dirs, out):
    truth = load_truth()
    L = ["# A (gpt-5.6-luna) generous-cap truncations: tails and repetition check", "",
         "Post-freeze analysis from cached responses. Excerpts are model output about synthetic tables.", ""]
    found = 0
    for rec in iter_records(run_dirs, "gen"):
        job = rec["job"]
        if job["config"] != "A" or job["cap"] != "generous":
            continue
        p = rec["parsed"]
        if not normalize(rec["vendor"], p["stop_reason_raw"], p["text"], p.get("extra", {}).get("refusal_text")).truncated:
            continue
        found += 1
        table, text = job["case"], p["text"]
        lines = text.splitlines()
        names = re.findall(r"^\s*-\s+name:\s*(\S+)", text, re.M)
        cnt = collections.Counter(names)
        n_truth = len(truth[table]["columns"])
        # smallest period p such that the last block of p lines repeats immediately before it
        period, reps = None, 0
        tail = lines[-400:]
        for per in range(1, 120):
            if len(tail) >= 2 * per and tail[-per:] == tail[-2 * per:-per]:
                period = per
                k = 1
                while len(tail) >= (k + 1) * per and tail[-(k + 1) * per:len(tail) - k * per] == tail[-per:]:
                    k += 1
                reps = k
                break
        L += [f"## {job['case']} (repeat {job['repeat']}): {n_truth} columns in the table", "",
              f"- stop reason (raw): `{p['stop_reason_raw']}`; output tokens: {p['usage'].get('output_tokens')}; output lines: {len(lines)}",
              f"- `- name:` entries emitted: {len(names)} for {n_truth} truth columns; distinct names: {len(cnt)}; "
              f"names emitted more than once: {sum(1 for v in cnt.values() if v > 1)}"
              + (f" (most repeated: {', '.join(f'{k} x{v}' for k, v in cnt.most_common(3) if v > 1)})" if any(v > 1 for v in cnt.values()) else ""),
              ("- repetition loop at the end: **yes**, a block of " f"{period} line(s) repeats {reps} times in a row" if period and reps >= 3
               else "- repetition loop at the end: **no exact block repeats at the tail**"), "",
              "Last 40 lines:", "", "~~~yaml"]
        L += [f"{len(lines) - min(40, len(lines)) + i + 1:>5}  {_short(s)}" for i, s in enumerate(lines[-40:])]
        L += ["~~~", ""]
    if not found:
        L.append("No generous-cap truncations for A.")
    (out / "a_truncation_tails.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def main():
    run_dirs = [Path(a) for a in sys.argv[1:]] or [ROOT / "runs" / "full"]
    cfg, out = load_config(), ROOT / "results"
    out.mkdir(exist_ok=True)
    f2_by_role(run_dirs, cfg, out)
    parse_failure_causes(run_dirs, cfg, out)
    a_truncations(run_dirs, out)
    print("post-freeze analysis written: f2_by_role.csv, parse_failure_causes.md, a_truncation_tails.md")


if __name__ == "__main__":
    main()
