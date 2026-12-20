"""Judges (F4): prompt building, verdict parsing, and judgment tables.

Pairwise: pairs A-B, A-C, B-C of generation outputs (repeat 1, generous cap, fenced extraction); each pair is shown
in BOTH orders to all 3 judges. An unparseable verdict is recorded as invalid and counted, never dropped.
"""
import json
import re

import pandas as pd

import extract as ex
from common import fill, load_schemas, prompt_template, schema_text
from score import iter_records

PAIRS = {"AB": ("A", "B"), "AC": ("A", "C"), "BC": ("B", "C")}
JUDGE_FAMILY = {"Jclaude": "anthropic", "Jopenai": "openai", "Jqwen": "qwen"}
GEN_FAMILY = {"A": "openai", "B": "anthropic", "C": "deepseek"}
OBJ = re.compile(r"\{.*?\}", re.S)


def fenced(text: str) -> str:
    return "```yaml\n" + text.strip("\n") + "\n```"


def output_text(raw_text: str) -> str:
    """What a judge sees for one generation: the extracted YAML if extraction works, else the raw text."""
    e = ex.extract(raw_text, "fenced")
    return e.yaml_text if e.ok else (raw_text or "").strip() or "(empty response)"


def pair_prompt(schema: dict, first_text: str, second_text: str) -> str:
    return fill(prompt_template("judge_pairwise"), SCHEMA=schema_text(schema),
                OUTPUT_1=fenced(first_text), OUTPUT_2=fenced(second_text))


def defect_prompt(schema: dict, text: str) -> str:
    return fill(prompt_template("judge_defect"), SCHEMA=schema_text(schema), OUTPUT=fenced(text))


def parse_verdict(text: str, kind: str):
    """kind: 'pair' -> winner in {'1','2','tie'}; 'defect' -> verdict in {'pass','fail'}.
    Returns (value or None, reason, valid)."""
    key, allowed = ("winner", {"1", "2", "tie"}) if kind == "pair" else ("verdict", {"pass", "fail"})
    for m in OBJ.finditer(text or ""):
        try:
            d = json.loads(m.group(0))
        except json.JSONDecodeError:
            continue
        if isinstance(d, dict) and key in d:
            v = str(d[key]).strip().lower()
            if v in allowed:
                return v, str(d.get("reason", "")), True
    return None, "", False


def pairwise_table(run_dirs) -> pd.DataFrame:
    rows = []
    for rec in iter_records(run_dirs, "jp"):
        j, m = rec["job"], rec["job"]["meta"]
        v, reason, valid = parse_verdict(rec["parsed"]["text"], "pair")
        winner = {"1": m["first"], "2": m["second"], "tie": "tie"}.get(v) if valid else None
        rows.append(dict(table=m["table"], wide=m["wide"], pair=m["pair"], order=m["order"], judge=j["config"],
                         judge_family=JUDGE_FAMILY[j["config"]], first=m["first"], second=m["second"], valid=valid,
                         verdict=v, winner=winner, picks_position1=(v == "1") if valid else None,
                         family_in_pair=[GEN_FAMILY[m["first"]], GEN_FAMILY[m["second"]]].count(JUDGE_FAMILY[j["config"]]) > 0))
    return pd.DataFrame(rows)


def defect_table(run_dirs) -> pd.DataFrame:
    rows = []
    for rec in iter_records(run_dirs, "jd"):
        j, m = rec["job"], rec["job"]["meta"]
        v, reason, valid = parse_verdict(rec["parsed"]["text"], "defect")
        rows.append(dict(item=m["item"], table=m["table"], judge=j["config"], judge_family=JUDGE_FAMILY[j["config"]],
                         generator=m["generator"], generator_family=m["generator_family"], source=m["source"],
                         defect_type=m["defect_type"], valid=valid, verdict=v,
                         passed=(v == "pass") if valid else None,
                         same_family=JUDGE_FAMILY[j["config"]] == m["generator_family"]))
    return pd.DataFrame(rows)
