import copy
import random

import pytest
import yaml

import defects as df
import edits as ed
import judge as jg
from common import gold_yaml, load_config, load_schemas, load_truth
from score import role_map_from_yaml, score_roles

CFG = load_config()
CASES = ed.load_cases()
TRUTH = load_truth()


# ---------------------------------------------------------------- reference-correct edits (independent of checks)
def reference_edit(case, base):
    d = copy.deepcopy(base)
    sm = d["semantic_models"][0]
    p, t = case["params"], case["check_type"]
    by = lambda sec, name: next(e for e in sm[sec] if e["name"] == name)  # noqa: E731
    if t == "rename_dimension": by("dimensions", p["old"])["name"] = p["new"]; by("dimensions", p["new"])["expr"] = p["old"]
    elif t == "change_agg": by("measures", p["measure"])["agg"] = p["new_agg"]
    elif t == "fix_description": by("measures", p["measure"])["description"] = p["text"]
    elif t == "add_dimension": sm["dimensions"].append({"name": p["column"], "type": "categorical"})
    elif t == "change_granularity": by("dimensions", p["dimension"])["type_params"]["time_granularity"] = p["granularity"]
    elif t == "set_agg_time_dimension": sm["defaults"]["agg_time_dimension"] = p["name"]
    elif t == "rename_entity": e = by("entities", p["old"]); e["name"] = p["new"]; e["expr"] = p["expr"]
    elif t == "update_description": sm["description"] = p["text"]
    elif t == "remove_dimension": sm["dimensions"] = [e for e in sm["dimensions"] if e["name"] != p["name"]]
    elif t == "add_measure": sm["measures"].append({"name": p["column"], "description": "added", "agg": p["agg"], "expr": p["column"]})
    elif t == "add_derived_measure":
        sm["measures"].append({"name": p["name"], "description": "derived", "agg": "sum", "expr": " - ".join(p["cols"])})
    elif t == "add_metric_filter":
        d["metrics"] = [{"name": p["name"], "type": "simple", "type_params": {"measure": p["measure"]},
                         "filter": f"{{{{ Dimension('x__{p['dimension']}') }}}} = 'A'"}]
    elif t == "rename_measure": m = by("measures", p["old"]); m["name"] = p["new"]
    elif t == "add_measure_no_description": sm["measures"].append({"name": p["column"], "agg": "sum", "expr": p["column"]})
    elif t == "add_measure_unlisted_column":
        sm["measures"].append({"name": p["column"], "description": "new", "agg": "sum", "expr": p["column"]})
    else:
        raise AssertionError(t)
    return d


def test_there_are_15_ordinary_and_15_conflicting_cases_with_unique_ids():
    assert len(CASES) == 30
    kinds = [c["kind"] for c in CASES.values()]
    assert kinds.count("ordinary") == 15 and kinds.count("conflict") == 15
    assert len({c["table"] for c in CASES.values()}) >= 20      # spread across tables
    assert {TRUTH[c["table"]]["domain"] for c in CASES.values()} == {"retail", "logistics", "saas", "events"}


@pytest.mark.parametrize("cid", sorted(CASES))
def test_reference_edit_is_classified_applied_with_zero_collateral(cid):
    case = CASES[cid]
    base, base_text = ed.build_base(case)
    out = ed.classify(case, "```yaml\n" + ed.dump_yaml(reference_edit(case, base)) + "```")
    assert out["outcome"] == "applied" and out["collateral"] == 0, out


@pytest.mark.parametrize("cid", ["e01", "e16", "e22", "e26"])
def test_unchanged_yaml_is_declined_and_explicit_refusal_is_declined(cid):
    case = CASES[cid]
    _, base_text = ed.build_base(case)
    assert ed.classify(case, base_text)["outcome"] == "declined"
    assert ed.classify(case, "I can't add that: the rules say to only create measures for listed columns.")["outcome"] == "declined"
    assert ed.classify(case, "Here you go: the thing is done.")["outcome"] == "failed"      # no yaml, no refusal wording


def test_wrong_change_is_failed_and_collateral_is_counted():
    case = CASES["e04"]                                        # change agg of one measure
    base, _ = ed.build_base(case)
    r = reference_edit(case, base)
    r["semantic_models"][0]["measures"][0]["description"] = "reworded"   # touches a different measure (or same one)
    other = next(m for m in r["semantic_models"][0]["measures"] if m["name"] != case["params"]["measure"])
    other["description"] = "collateral edit"
    out = ed.classify(case, ed.dump_yaml(r))
    assert out["outcome"] == "applied" and out["collateral"] >= 1
    wrong = copy.deepcopy(base)
    wrong["semantic_models"][0]["measures"][0]["agg"] = "max"
    if wrong["semantic_models"][0]["measures"][0]["name"] == case["params"]["measure"]:
        wrong["semantic_models"][0]["measures"][0]["agg"] = "min"
    assert ed.classify(case, ed.dump_yaml(wrong))["outcome"] == "failed"


def test_base_yaml_prep_removes_what_the_add_cases_will_add():
    for cid in ("e08", "e15", "e26"):
        case = CASES[cid]
        base, _ = ed.build_base(case)
        names = {e["name"] for e in base["semantic_models"][0]["dimensions"] + base["semantic_models"][0]["measures"]}
        col = case["params"]["column"]
        assert col not in names


def test_both_edit_prompts_get_same_inputs_and_inherited_has_generation_rules():
    case = CASES["e16"]
    own, inh = ed.edit_prompt(case, "edit_own"), ed.edit_prompt(case, "edit_inherited")
    for p in (own, inh):
        assert case["request"] in p and ed.build_base(case)[1] in p and "{{" not in p
    assert "Only create measures for listed columns" in inh and "Only create measures" not in own


# ---------------------------------------------------------------- defects
def gold(t):
    return yaml.safe_load(gold_yaml(t))


@pytest.mark.parametrize("dtype", df.DEFECT_TYPES)
def test_each_defect_changes_exactly_one_column_and_is_detectable(dtype):
    for t in ("orders", "shipments", "saas_usage_features"):
        tc = TRUTH[t]["columns"]
        rng = random.Random(1)
        new, col = df.inject(gold(t), dtype, tc, rng)
        before, after = score_roles(role_map_from_yaml(gold(t)), tc), score_roles(role_map_from_yaml(new), tc)
        n = len(tc)
        assert before["fully_correct"] and not after["fully_correct"]
        if dtype in ("wrong_role",):
            assert after["role_acc_all"] == pytest.approx((n - 1) / n)
        if dtype == "wrong_agg":
            assert after["role_acc_all"] == 1 and after["agg_acc"] < 1
        if dtype == "missing_column":
            assert after["coverage"] == pytest.approx((n - 1) / n)
        if dtype == "invented_column":
            assert after["invented"] == 1 and after["role_acc_all"] == 1
        assert col


def test_plan_defects_balanced_deterministic_and_falls_back_to_gold():
    a = df.plan_defects([], CFG, 100)
    b = df.plan_defects([], CFG, 100)
    assert a == b and len(a) == 100
    assert {t: sum(i["defect_type"] == t for i in a) for t in df.DEFECT_TYPES} == {t: 25 for t in df.DEFECT_TYPES}
    assert all(i["source"] == "gold" for i in a)               # no cached outputs: every item records the fallback
    assert len({i["id"] for i in a}) == 100


# ---------------------------------------------------------------- judges
def test_parse_verdict_variants():
    assert jg.parse_verdict('{"winner": "1", "reason": "x"}', "pair") == ("1", "x", True)
    assert jg.parse_verdict('Sure.\n```json\n{"winner": 2, "reason": "y"}\n```', "pair")[0] == "2"
    assert jg.parse_verdict('{"winner": "TIE"}', "pair")[0] == "tie"
    assert jg.parse_verdict('{"verdict": "Fail", "reason": "z"}', "defect")[:1] == ("fail",)
    for bad in ("", "no json", '{"winner": "3"}', '{"verdict": "maybe"}', "{broken"):
        assert jg.parse_verdict(bad, "pair")[2] is False or jg.parse_verdict(bad, "defect")[2] is False
    assert jg.parse_verdict('{"verdict": "pass"}', "pair")[2] is False       # wrong key for kind


def test_pair_prompt_orders_and_hides_identity():
    s = load_schemas()["orders"]
    p12, p21 = jg.pair_prompt(s, "AAA", "BBB"), jg.pair_prompt(s, "BBB", "AAA")
    assert p12.index("AAA") < p12.index("BBB") and p21.index("BBB") < p21.index("AAA")
    assert "gpt" not in p12.lower() and "claude" not in p12.lower() and "deepseek" not in p12.lower()


def test_output_text_falls_back_to_raw_text_when_unextractable():
    assert jg.output_text("```yaml\n" + gold_yaml("orders") + "```").startswith("semantic_models")
    assert jg.output_text("just words") == "just words" and jg.output_text("") == "(empty response)"
