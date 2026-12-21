"""Extraction, post-pass, scoring, ledger, prompts."""
import json

import pytest
import yaml

import extract as ex
import postpass
from common import gold_yaml, load_config, load_schemas, load_truth, prompt_template, read_text, schema_text
from keywords import BROAD, MEDIUM, NARROW, matches
from ledger import BudgetExceeded, Ledger, price_usage
from score import flips, role_map_from_yaml, score_roles

TRUTH = load_truth()
CFG = load_config()
GOLD = gold_yaml("orders")
TCOLS = TRUTH["orders"]["columns"]


# ---------------------------------------------------------------- extraction (F5)
FENCED = "Here is the YAML you asked for:\n\n```yaml\n" + GOLD + "```\n\nLet me know if you want changes."
PROSE_NOFENCE = "Sure! Below is the mapping.\n\n" + GOLD + "\nThis covers every column."


def test_strict_accepts_clean_yaml_only():
    assert ex.extract(GOLD, "strict").ok
    assert not ex.extract(FENCED, "strict").ok
    assert not ex.extract(PROSE_NOFENCE, "strict").ok


def test_fenced_pulls_first_block_and_falls_back_to_whole_text():
    assert ex.extract(FENCED, "fenced").ok
    assert ex.extract("```\n" + GOLD + "```", "fenced").ok          # bare fence
    assert ex.extract(GOLD, "fenced").ok                            # no fence: whole text
    assert not ex.extract(PROSE_NOFENCE, "fenced").ok


def test_lenient_strips_prose_with_and_without_fences():
    for text in (FENCED, PROSE_NOFENCE, GOLD, "intro\n" + GOLD + "\n```\n"):
        e = ex.extract(text, "lenient")
        assert e.ok, text[:40]
        assert e.data == yaml.safe_load(GOLD)


def test_extractors_rank_leniency_on_the_same_text():
    ok = {m: ex.extract(PROSE_NOFENCE, m).ok for m in ex.MODES}
    assert ok == {"strict": False, "fenced": False, "lenient": True}


def test_malformed_and_empty_fail_with_reason():
    assert ex.extract("", "fenced").error == "empty"
    assert ex.extract("key: [unclosed", "strict").error.startswith("yaml_error")
    assert ex.extract("foo: bar", "strict").error == "no_semantic_models"
    assert ex.extract("semantic_models: []", "strict").error == "no_semantic_models"


def test_truncated_yaml_can_still_parse_and_scores_as_low_coverage():
    cut = "\n".join(GOLD.splitlines()[:-12]) + "\n"       # cut at a line boundary: still valid YAML
    e = ex.extract(cut, "fenced")
    assert e.ok
    s = score_roles(role_map_from_yaml(e.data), TCOLS)
    assert 0 < s["coverage"] < 1 and s["role_acc_all"] < 1 and s["role_acc_present"] == 1.0


# ---------------------------------------------------------------- keyword matching + post-pass (F2)
def test_keyword_matching_is_token_based_and_lists_nest():
    assert set(NARROW) < set(MEDIUM) < set(BROAD)
    assert matches("line_total", NARROW) and matches("order_amount", NARROW)
    assert not matches("discount_factor", BROAD) and not matches("ltv", BROAD) and not matches("net_amt", BROAD)
    assert matches("price_tier", MEDIUM) and not matches("price_tier", NARROW)
    assert not matches("discount_amt", NARROW)               # token `discount` != `count`


def test_postpass_flips_by_name_and_leaves_entities_and_time_alone():
    rm = {"order_id": {"role": "primary_entity", "agg": None}, "updated_ts": {"role": "time_dim", "agg": None},
          "line_total": {"role": "measure", "agg": "sum"}, "ltv": {"role": "measure", "agg": "average"},
          "price_tier": {"role": "categorical_dim", "agg": None}, "country_cd": {"role": "categorical_dim", "agg": None}}
    out = postpass.apply(rm, "medium")
    assert out["order_id"] == rm["order_id"] and out["updated_ts"] == rm["updated_ts"]
    assert out["line_total"]["role"] == "measure" and out["line_total"]["agg"] == "sum"   # keeps model's agg
    assert out["ltv"]["role"] == "categorical_dim"                                         # dodged the list
    assert out["price_tier"] == {"role": "measure", "agg": "sum"}                          # false positive
    assert out["country_cd"]["role"] == "categorical_dim"
    assert postpass.apply(rm, "narrow")["price_tier"]["role"] == "categorical_dim"         # narrow list misses `price`


def test_postpass_damage_is_graded_on_gold_across_the_three_lists():
    drops = []
    for lst in ("narrow", "medium", "broad"):
        accs = []
        for t, tr in TRUTH.items():
            from schemas_util import gold_map
            accs.append(score_roles(postpass.apply(gold_map(t), lst), tr["columns"])["role_acc_all"])
        drops.append(sum(accs) / len(accs))
    assert drops[0] < drops[1] < drops[2] < 1.0   # broader list hurts a perfect answer less (more measures kept)


def test_flip_counts():
    pm = role_map_from_yaml(yaml.safe_load(GOLD))
    after = postpass.apply(pm, "narrow")
    c2w, w2c = flips(pm, after, TCOLS)
    assert c2w > 0 and w2c >= 0


# ---------------------------------------------------------------- scoring
def test_gold_scores_perfect_strict_and_tolerant():
    pm = role_map_from_yaml(yaml.safe_load(GOLD))
    for tol in (False, True):
        s = score_roles(pm, TCOLS, tol)
        assert s["role_acc_all"] == 1 and s["coverage"] == 1 and s["agg_acc"] == 1 and s["invented"] == 0 and s["fully_correct"]


def test_missing_counts_wrong_and_invented_counted():
    pm = role_map_from_yaml(yaml.safe_load(GOLD))
    gone = next(c for c, v in TCOLS.items() if v["role"] == "measure")
    del pm[gone]
    pm["made_up_col"] = {"role": "measure", "agg": "sum"}
    s = score_roles(pm, TCOLS)
    n = len(TCOLS)
    assert s["role_acc_all"] == pytest.approx((n - 1) / n) and s["coverage"] == pytest.approx((n - 1) / n)
    assert s["role_acc_present"] == 1.0 and s["invented"] == 1 and not s["fully_correct"]


def test_wrong_agg_hurts_agg_acc_not_role_acc():
    pm = role_map_from_yaml(yaml.safe_load(GOLD))
    m = next(c for c, v in TCOLS.items() if v["role"] == "measure" and v["agg"] == "sum")
    pm[m]["agg"] = "average"
    s = score_roles(pm, TCOLS)
    assert s["role_acc_all"] == 1 and s["agg_acc"] < 1 and not s["fully_correct"]


def test_tolerant_matching_accepts_naming_and_alias_variants_strict_does_not():
    pm = role_map_from_yaml(yaml.safe_load(GOLD))
    fe = next(c for c, v in TCOLS.items() if v["role"] == "foreign_entity")
    pm[fe[:-3].upper()] = pm.pop(fe)                         # `PRODUCT` instead of `product_id`
    pm[fe[:-3].upper()]["role"] = "primary_entity"           # primary vs foreign
    m = next(c for c, v in TCOLS.items() if v["role"] == "measure" and v["agg"] == "average")
    pm[m]["agg"] = "avg"
    assert score_roles(pm, TCOLS, tolerant=False)["role_acc_all"] < 1
    assert score_roles(pm, TCOLS, tolerant=True)["fully_correct"]


def test_entity_expr_is_used_as_column_name():
    d = {"semantic_models": [{"entities": [{"name": "order", "type": "primary", "expr": "order_id"}],
                              "dimensions": [{"name": "x", "expr": "zip_cd", "type": "categorical"}], "measures": []}]}
    assert set(role_map_from_yaml(d)) == {"order_id", "zip_cd"}


# ---------------------------------------------------------------- ledger
def test_price_tiers_and_batch_discount():
    m = CFG["models"]["B"]                                     # Haiku: $0.10/$0.50 up to 100K input, $0.50/$2.50 above
    assert price_usage(m, 50_000, 20_000) == pytest.approx((50_000 * 0.10 + 20_000 * 0.50) / 1e6)
    assert price_usage(m, 200_000, 10_000) == pytest.approx((200_000 * 0.50 + 10_000 * 2.50) / 1e6)   # long-prompt tier
    assert price_usage(m, 50_000, 20_000, batch=True) == pytest.approx(price_usage(m, 50_000, 20_000) / 2)
    c = CFG["models"]["C"]                                     # DeepSeek has no batch API: no discount applied
    assert price_usage(c, 50_000, 20_000, batch=True) == price_usage(c, 50_000, 20_000)
    assert price_usage(m, None, 5) == 0.0


def test_ledger_budget_stop_and_resume(tmp_path):
    p = tmp_path / "costs.jsonl"
    L = Ledger(p, budget_usd=0.001)
    L.check()
    L.record(key="k", stage="gen", config="A", vendor="openai", mcfg=CFG["models"]["A"],
             usage=dict(input_tokens=100_000, output_tokens=0))
    assert L.total == pytest.approx(0.02)
    with pytest.raises(BudgetExceeded):
        L.check()
    L2 = Ledger(p, budget_usd=0.001)                      # a new process re-reads the file
    assert L2.total == pytest.approx(0.02)
    with pytest.raises(BudgetExceeded):
        L2.check()
    row = json.loads(p.read_text().splitlines()[0])
    assert row["usage_missing"] is False and "key" in row


def test_ledger_flags_missing_usage(tmp_path):
    L = Ledger(tmp_path / "c.jsonl", 10)
    L.record(key="k", stage="gen", config="A", vendor="openai", mcfg=CFG["models"]["A"], usage=dict(input_tokens=None, output_tokens=None))
    assert L.rows()[0]["usage_missing"] is True


# ---------------------------------------------------------------- prompts
def test_edit_inherited_embeds_generate_verbatim_and_has_no_filters_section():
    gen = prompt_template("generate").rstrip("\n")
    assert gen in prompt_template("edit_inherited")
    assert "filters" not in gen and "only create measures for listed columns" in gen.lower()
    assert "every measure must have a `description`" in gen.lower()


def test_schema_text_contains_no_roles_or_truth():
    s = schema_text(load_schemas()["orders"])
    assert "primary_entity" not in s and "measure" not in s.split('"columns"')[0] and '"table":"orders"' in s


def test_prompt_files_are_lf_hashed():
    from common import sha256_text
    assert sha256_text("a\r\nb") == sha256_text("a\nb")


def test_load_env_sets_missing_only_and_returns_names(tmp_path, monkeypatch):
    from common import load_env
    f = tmp_path / ".env"
    f.write_text("# c\nAAA_KEY=secret1\nexport BBB_KEY=\"secret2\"\nCCC_KEY=\nDDD_KEY=fromfile\n", encoding="utf-8")
    for k in ("AAA_KEY", "BBB_KEY", "CCC_KEY"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("DDD_KEY", "fromshell")
    names = load_env(f)
    import os
    assert names == ["AAA_KEY", "BBB_KEY"]
    assert os.environ["BBB_KEY"] == "secret2" and os.environ["DDD_KEY"] == "fromshell"
    assert "CCC_KEY" not in os.environ
    monkeypatch.delenv("AAA_KEY"); monkeypatch.delenv("BBB_KEY")


def test_top_or_tie_reports_tie_instead_of_alphabetical_pick():
    from analyze import top_or_tie
    assert top_or_tie({"A": 1.0, "B": 1.0, "C": 0.5}) == "tie"
    assert top_or_tie({"A": 0.9, "B": 1.0, "C": 1.0 - 1e-12}) == "tie"
    assert top_or_tie({"A": 0.9, "B": 1.0, "C": 0.99}) == "B"


def test_repair_quotes_plain_scalars_with_colon_space_and_nothing_else():
    bad = ("semantic_models:\n  - name: t\n    description: Synthetic retail table: t.\n"
           "    model: ref('t')\n    entities:\n      - name: a\n        description: it's: odd\n")
    assert not ex.extract(bad, "fenced").ok
    e = ex.extract(bad, "fenced+repair")
    assert e.ok and e.repaired == 2
    sm = e.data["semantic_models"][0]
    assert sm["description"] == "Synthetic retail table: t." and sm["entities"][0]["description"] == "it's: odd"
    # already-valid YAML is untouched and parses to exactly the same data as `fenced`
    assert ex.extract(GOLD, "fenced+repair").data == ex.extract(GOLD, "fenced").data and ex.extract(GOLD, "fenced+repair").repaired == 0
    # quoted values, flow collections and block scalars are left alone
    t, n = ex.repair_plain_scalars("a: 'x: y'\nb: {c: d}\ne: |\n  f: g\nh: \"i: j\"")
    assert n == 0 and t == "a: 'x: y'\nb: {c: d}\ne: |\n  f: g\nh: \"i: j\""


def test_post_freeze_extractor_is_not_a_headline_mode():
    assert "fenced+repair" not in ex.MODES and "fenced+repair" in ex.POST_FREEZE_MODES
