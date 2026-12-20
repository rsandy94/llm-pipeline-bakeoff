"""Job planning for every stage. A Job is one API call; its `key` is the cache filename.

Stages (cache prefix): gen (generation), edit, jp (pairwise judge), jd (defect judge).
Plan sizes (full): gen 576+96+48, edit 480, jp 864, jd 300  (~2,364 calls); the pilot is a small subset.
"""
from dataclasses import dataclass, field

import extract as ex
from common import (fill, gold_yaml, load_config, load_schemas, prompt_template, safe, schema_text, sha256_text)
import edits as ed
import defects as df
import judge as jg
from score import iter_records

CAPS = ("shared", "generous")


@dataclass
class Job:
    stage: str
    case: str
    config: str
    cap: str
    repeat: int
    prompt: str
    max_tokens: int
    meta: dict = field(default_factory=dict)

    @property
    def key(self):
        return f"{self.stage}__{safe(self.case)}__{self.config}__{self.cap}__r{self.repeat}"


def est_tokens(cfg, config, in_chars, out_chars):
    m = cfg["models"][config]
    infl = cfg["est_haiku_token_inflation"] if m["vendor"] == "anthropic" else 1.0
    cpt = cfg["est_chars_per_token"]
    return in_chars / cpt * infl, out_chars / cpt * infl + m.get("est_extra_output_tokens", 0)


def mk(cfg, stage, case, config, cap, repeat, prompt, max_tokens, out_chars, meta=None):
    est_in, est_out = est_tokens(cfg, config, len(prompt), out_chars)
    meta = dict(meta or {}, prompt_sha=sha256_text(prompt), est_in=round(est_in), est_out=round(est_out))
    return Job(stage, case, config, cap, repeat, prompt, max_tokens, meta)


# ---------------------------------------------------------------- generation
def _tables(cfg, pilot):
    schemas = load_schemas()
    if pilot:
        p = cfg["pilot"]
        return schemas, list(p["normal_tables"]), list(p["wide_tables"]), p.get("repeats", 1)
    normal = sorted(t for t, s in schemas.items() if not s["wide"])
    wide = sorted(t for t, s in schemas.items() if s["wide"])
    return schemas, normal, wide, cfg["repeats"]


def gen_jobs(cfg, pilot=False):
    schemas, normal, wide, reps = _tables(cfg, pilot)
    tmpl = prompt_template("generate")
    jobs = []

    def add(table, config, cap):
        prompt = fill(tmpl, SCHEMA=schema_text(schemas[table]))
        for r in range(1, reps + 1):
            jobs.append(mk(cfg, "gen", table, config, cap, r, prompt, cfg["caps"][cap], len(gold_yaml(table)),
                           dict(wide=schemas[table]["wide"])))

    for config in cfg["gen_configs"]:
        for t in normal + wide:
            add(t, config, "generous")
        for t in wide:
            add(t, config, "shared")
    for cap in CAPS:                       # A+ only on wide tables, both caps (F1 replication)
        for t in wide:
            add(t, "Aplus", cap)
    return jobs


# ---------------------------------------------------------------- edits
def edit_jobs(cfg, pilot=False):
    cases = ed.load_cases()
    ids = cfg["pilot"]["edit_cases"] if pilot else sorted(cases)
    reps = cfg["pilot"].get("edit_repeats", 1) if pilot else cfg["edit_repeats"]
    jobs = []
    for cid in ids:
        c = cases[cid]
        for which in ("edit_own", "edit_inherited"):
            prompt = ed.edit_prompt(c, which)
            for config in cfg["gen_configs"]:
                for r in range(1, reps + 1):
                    jobs.append(mk(cfg, "edit", f"{cid}-{which}", config, "generous", r, prompt,
                                   cfg["caps"]["generous"], len(ed.build_base(c)[1]),
                                   dict(case_id=cid, kind=c["kind"], prompt=which, table=c["table"])))
    return jobs


# ---------------------------------------------------------------- judges
def cached_outputs(run_dirs):
    """{(table, config): raw text} for repeat 1, generous cap."""
    out = {}
    for rec in iter_records(run_dirs, "gen"):
        j = rec["job"]
        if j["cap"] == "generous" and j["repeat"] == 1:
            out[(j["case"], j["config"])] = rec["parsed"]["text"]
    return out


def gold_provider(table, config):
    return gold_yaml(table)


def pair_jobs(cfg, run_dirs, tables, provider=None):
    """provider(table, config)->raw text. Default: cache; tables with a missing output are skipped (listed)."""
    schemas = load_schemas()
    cache = cached_outputs(run_dirs) if provider is None else None
    jobs, skipped = [], []
    for t in tables:
        texts = {}
        for c in cfg["contestants"]:
            txt = provider(t, c) if provider else cache.get((t, c))
            if txt is None:
                skipped.append((t, c))
            texts[c] = txt
        if any(texts[c] is None for c in cfg["contestants"]):
            continue
        for pair, (x, y) in jg.PAIRS.items():
            for order, (f, s) in (("12", (x, y)), ("21", (y, x))):
                prompt = jg.pair_prompt(schemas[t], jg.output_text(texts[f]), jg.output_text(texts[s]))
                for judge in cfg["judges"]:
                    jobs.append(mk(cfg, "jp", f"{t}-{pair}-{order}", judge, "judge", 1, prompt,
                                   cfg["judge_max_tokens"], 200,
                                   dict(table=t, wide=schemas[t]["wide"], pair=pair, order=order, first=f, second=s)))
    return jobs, skipped


def defect_jobs(cfg, run_dir, run_dirs, n, tables=None, persist=True):
    schemas = load_schemas()
    items = df.load_or_plan(run_dir, run_dirs, cfg, n, tables) if persist \
        else df.plan_defects(run_dirs, cfg, n, tables)
    jobs = []
    for it in items:
        prompt = jg.defect_prompt(schemas[it["table"]], it["yaml_text"])
        for judge in cfg["judges"]:
            jobs.append(mk(cfg, "jd", it["id"], judge, "judge", 1, prompt, cfg["judge_max_tokens"], 200,
                           dict(item=it["id"], table=it["table"], generator=it["generator"],
                                generator_family=it["generator_family"], source=it["source"],
                                defect_type=it["defect_type"])))
    return jobs


def plan(stage, cfg, run_dir, run_dirs, pilot=False, dry=False):
    schemas, normal, wide, _ = _tables(cfg, pilot)
    if stage == "gen":
        return gen_jobs(cfg, pilot), []
    if stage == "edit":
        return edit_jobs(cfg, pilot), []
    if stage == "jp":
        tables = normal[:1] if pilot else normal + wide
        return pair_jobs(cfg, run_dirs, tables, provider=gold_provider if dry else None)
    if stage == "jd":
        n = cfg["pilot"]["n_defects"] if pilot else cfg["n_defects"]
        tabs = (normal + wide) if pilot else None
        return defect_jobs(cfg, run_dir, run_dirs, n, tabs, persist=not dry), []
    raise ValueError(stage)
