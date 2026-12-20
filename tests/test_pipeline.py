import copy
import json
from pathlib import Path

import pandas as pd
import pytest
import yaml

import analyze as an
import batch as B
import figures
import jobs as J
import run as R
from adapters import get_adapter
from adapters.base import MissingKey
from common import gold_yaml, load_config, read_json
from fakes import FakeAdapter, ScriptedClient, anthropic_raw, openai_raw, table_in_prompt
from ledger import BudgetExceeded

CFG = load_config()


# ---------------------------------------------------------------- plan sizes
def test_full_plan_sizes_match_the_documented_call_counts(tmp_path):
    sizes = {s: len(J.plan(s, CFG, tmp_path, [tmp_path], dry=True)[0]) for s in ("gen", "edit", "jp", "jd")}
    assert sizes == {"gen": 720, "edit": 480, "jp": 864, "jd": 300}      # 576+96+48 | 30x2x4x2 | 3x48x2x3 | 100x3
    assert sum(sizes.values()) == 2364


def test_keys_unique_and_prompts_hashed_and_filled(tmp_path):
    for s in ("gen", "edit", "jp", "jd"):
        jobs, _ = J.plan(s, CFG, tmp_path, [tmp_path], dry=True)
        assert len({j.key for j in jobs}) == len(jobs)
        assert all("{{" not in j.prompt and len(j.meta["prompt_sha"]) == 64 for j in jobs)


def test_gen_plan_structure(tmp_path):
    jobs, _ = J.plan("gen", CFG, tmp_path, [tmp_path])
    by = lambda **kw: [j for j in jobs if all(getattr(j, k) == v for k, v in kw.items())]  # noqa: E731
    assert len(by(cap="shared")) == 4 * 8 * 3 + 2 * 0 + 8 * 3 * 1          # 4 configs + A+ on wide
    assert {j.config for j in by(cap="shared")} == {"A", "B", "Bminus", "C", "Aplus"}
    assert all(j.meta["wide"] for j in by(cap="shared"))
    assert {j.config for j in by(cap="generous", repeat=3) if not j.meta["wide"]} == {"A", "B", "Bminus", "C"}
    assert all(j.max_tokens == CFG["caps"][j.cap] for j in jobs)


def test_pilot_plan_sizes(tmp_path):
    assert len(J.plan("gen", CFG, tmp_path, [tmp_path], pilot=True)[0]) == 18
    assert len(J.plan("edit", CFG, tmp_path, [tmp_path], pilot=True)[0]) == 4 * 2 * 4
    assert len(J.plan("jp", CFG, tmp_path, [tmp_path], pilot=True, dry=True)[0]) == 18
    assert len(J.plan("jd", CFG, tmp_path, [tmp_path], pilot=True, dry=True)[0]) == 6 * 3


# ---------------------------------------------------------------- runner
def gold_responder(mcfg, prompt, max_tokens):
    t = table_in_prompt(prompt)
    return gold_yaml(t) if t else "{}"


def fakes(responder=gold_responder):
    return {v: FakeAdapter(v, responder) for v in ("openai", "anthropic", "deepseek", "qwen")}


def test_cache_resumability_second_run_makes_zero_calls(tmp_path):
    jobs = J.plan("gen", CFG, tmp_path, [tmp_path], pilot=True)[0]
    ad = fakes()
    R.execute(jobs, CFG, tmp_path, adapters=ad, log=lambda *a: None)
    n1 = sum(a.n for a in ad.values())
    assert n1 == len(jobs) == len(list((tmp_path / "raw").glob("gen__*.json")))
    R.execute(jobs, CFG, tmp_path, adapters=ad, log=lambda *a: None)
    assert sum(a.n for a in ad.values()) == n1
    rec = read_json(next((tmp_path / "raw").glob("gen__*.json")))
    assert {"job", "vendor", "request_params", "raw", "parsed", "timestamp"} <= set(rec)
    assert rec["parsed"]["usage"]["input_tokens"] and "api_key" not in json.dumps(rec).lower()


def test_cached_answers_are_never_overwritten(tmp_path):
    jobs = J.plan("gen", CFG, tmp_path, [tmp_path], pilot=True)[0][:2]
    R.execute(jobs, CFG, tmp_path, adapters=fakes(), log=lambda *a: None)
    before = {p.name: p.read_bytes() for p in (tmp_path / "raw").glob("*.json")}
    R.execute(jobs, CFG, tmp_path, adapters=fakes(lambda m, p, k: "DIFFERENT"), log=lambda *a: None)
    assert before == {p.name: p.read_bytes() for p in (tmp_path / "raw").glob("*.json")}


def test_budget_stops_new_calls(tmp_path):
    cfg = copy.deepcopy(CFG)
    cfg["budget_usd"] = 1e-6
    cfg["concurrency_per_vendor"] = 1
    jobs = [j for j in J.plan("gen", cfg, tmp_path, [tmp_path])[0] if j.config == "A"]
    ad = fakes()
    with pytest.raises(BudgetExceeded):
        R.execute(jobs, cfg, tmp_path, adapters=ad, log=lambda *a: None)
    assert ad["openai"].n == 1 and len(list((tmp_path / "raw").glob("*.json"))) == 1


def test_missing_key_aborts_with_clear_error_and_caches_nothing(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    jobs = [j for j in J.plan("gen", CFG, tmp_path, [tmp_path], pilot=True)[0] if j.config == "A"][:3]
    with pytest.raises(MissingKey):
        R.execute(jobs, CFG, tmp_path, log=lambda *a: None)       # real adapters, no key
    assert not list((tmp_path / "raw").glob("*.json")) if (tmp_path / "raw").exists() else True


def test_failed_calls_are_logged_and_do_not_stop_the_run(tmp_path):
    from adapters.base import CallFailed

    def boom(m, p, k):
        raise CallFailed("400 bad request")

    class Bad(FakeAdapter):
        def call(self, *a):
            raise CallFailed("400 bad request")

    jobs = J.plan("gen", CFG, tmp_path, [tmp_path], pilot=True)[0][:3]
    ad = fakes()
    ad["openai"], ad["anthropic"], ad["deepseek"] = Bad("openai", None), Bad("anthropic", None), Bad("deepseek", None)
    out = R.execute(jobs, CFG, tmp_path, adapters=ad, log=lambda *a: None)
    assert out["failed"] == 3 and len((tmp_path / "errors.jsonl").read_text().splitlines()) == 3


def test_dry_run_estimate_is_positive_and_batch_is_cheaper(tmp_path):
    jobs = J.plan("gen", CFG, tmp_path, [tmp_path], pilot=True)[0]
    live, batch = R.estimate(jobs, CFG)["usd"].sum(), R.estimate(jobs, CFG, batch=True)["usd"].sum()
    assert 0 < batch < live


def test_calibration_scales_estimates_from_a_finished_run(tmp_path):
    jobs = J.plan("gen", CFG, tmp_path, [tmp_path], pilot=True)[0]
    R.execute(jobs, CFG, tmp_path, adapters=fakes(), log=lambda *a: None)
    cal = R.calibration(tmp_path)
    assert ("gen", "A") in cal and all(x > 0 for x in cal[("gen", "A")])
    assert R.estimate(jobs, CFG, calib=cal)["usd"].sum() != R.estimate(jobs, CFG)["usd"].sum()


# ---------------------------------------------------------------- batch
def test_batch_builds_requests_and_collect_maps_by_custom_id_not_position(tmp_path):
    cfg = CFG
    jobs = [j for j in J.plan("gen", cfg, tmp_path, [tmp_path], pilot=True)[0] if j.config in ("B", "A", "C")][:6]
    built = B.build_batches(jobs, cfg, tmp_path)
    assert set(built) == {"gen-A", "gen-B"} or set(built) <= {"gen-A", "gen-B"}          # C (deepseek) is never batched
    assert all(b["vendor"] in ("openai", "anthropic") for b in built.values())

    class Batches:
        def __init__(self, store):
            self.store = store

        def create(self, requests=None, **kw):
            self.store["req"] = requests
            return type("R", (), {"id": "batch_1"})()

        def retrieve(self, bid):
            return type("R", (), {"processing_status": "ended"})()

        def results(self, bid):
            items = []
            for r in self.store["req"]:
                gold = gold_yaml(table_in_prompt(r["params"]["messages"][0]["content"]))
                msg = type("M", (), {"model_dump": lambda s, mode=None, g=gold: anthropic_raw(g, inp=10, out=5)})()
                items.append(type("I", (), {"custom_id": r["custom_id"], "result": type("X", (), {"type": "succeeded", "message": msg})()})())
            return list(reversed(items))                       # delivered in a different order

    store = {}
    client = type("C", (), {"messages": type("Ms", (), {"batches": Batches(store)})()})()
    ajobs = [j for j in jobs if j.config == "B"]
    B.submit(ajobs, cfg, tmp_path, clients={"anthropic": client}, log=lambda *a: None)
    assert (tmp_path / "batches" / "gen-B.json").exists() and len(store["req"]) == len(ajobs)
    B.collect(tmp_path, cfg, clients={"anthropic": client}, log=lambda *a: None)
    for j in ajobs:
        rec = read_json(tmp_path / "raw" / f"{j.key}.json")
        assert rec["job"]["case"] == j.case and rec["batch"] is True
        assert rec["parsed"]["text"] == gold_yaml(j.case)                      # right answer to the right job
    rows = (tmp_path / "costs.jsonl").read_text().splitlines()
    assert len(rows) == len(ajobs) and json.loads(rows[0])["batch"] is True


# ---------------------------------------------------------------- end to end on fakes (pilot plan, 3 repeats)
def e2e_responder(mcfg, prompt, max_tokens):
    label = mcfg["label"].split(":")[0]
    if "## Output 1" in prompt:
        return '{"winner": "1", "reason": "x"}'
    if "## Output\n" in prompt and "Check the output against the schema" in prompt:
        return '{"verdict": "fail", "reason": "x"}'
    if "## Current YAML" in prompt:
        return prompt.split("## Current YAML\n", 1)[1].split("\n\n## Request", 1)[0]
    t = table_in_prompt(prompt)
    g = gold_yaml(t)
    if label == "A":
        return g
    if label == "A+":
        return g
    if label == "B":                                           # drops a measure, wraps in prose + fence
        d = yaml.safe_load(g)
        d["semantic_models"][0]["measures"] = d["semantic_models"][0]["measures"][:-1]
        return "Here is the YAML:\n```yaml\n" + yaml.safe_dump(d, sort_keys=False) + "```"
    if label == "B-":
        return "```yaml\n" + g + "```"
    if label == "C":                                           # truncated whenever the wide table meets the shared cap
        if max_tokens < 20000 and len(g) > 20000:
            return g[: len(g) // 2], "length"
        return g
    raise AssertionError(label)


@pytest.fixture(scope="module")
def e2e(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("e2e")
    cfg = copy.deepcopy(CFG)
    cfg["pilot"].update(repeats=3, edit_repeats=2, n_defects=8)
    cfg["bootstrap_iters"] = 200
    ad = {v: FakeAdapter(v, e2e_responder) for v in ("openai", "anthropic", "deepseek", "qwen")}
    for stage in R.STAGES:
        jobs, skipped = J.plan(stage, cfg, tmp / "run", [tmp / "run"], pilot=True)
        assert not skipped
        R.execute(jobs, cfg, tmp / "run", adapters=ad, log=lambda *a: None)
    res = tmp / "results"
    tabs = an.build_tables([tmp / "run"], out=res)
    H, nz, nmeta = an.analyze(*tabs, cfg, out=res)
    an.render_summary(H, nz, nmeta, res, cfg)
    return dict(tmp=tmp, cfg=cfg, res=res, tabs=tabs, H=H, nz=nz, nmeta=nmeta, run=tmp / "run")


def test_e2e_baseline_scores_reflect_the_planted_behaviours(e2e):
    G = e2e["tabs"][0]
    base = G[(G.extractor == "fenced") & (G.postpass == "none") & (~G.tolerant) & (G.cap == "generous")]
    m = base.groupby("config").role_acc_all.mean()
    assert m["A"] == 1.0 and m["Bminus"] == 1.0 and m["B"] < 1.0 and m["C"] == 1.0


def test_e2e_f1_shared_cap_truncates_only_C_on_wide_and_still_parses(e2e):
    t = pd.read_csv(e2e["res"] / "f1_truncation.csv").set_index(["config", "cap"])
    assert t.loc[("C", "shared"), "truncated"] == 1.0 and t.loc[("A", "shared"), "truncated"] == 0.0
    assert t.loc[("C", "generous"), "truncated"] == 0.0
    assert t.loc[("C", "shared"), "coverage"] < 1.0 and t.loc[("C", "shared"), "parse_rate"] in (0.0, 1.0)


def test_e2e_f2_postpass_hurts_everyone_and_lists_are_graded(e2e):
    f3 = pd.read_csv(e2e["res"] / "fig3.csv")
    a = f3[f3.config == "A"].set_index("postpass").role_acc_all
    assert a["none"] == 1.0 and a["narrow"] < a["medium"] < a["broad"] < 1.0


def test_e2e_f5_extractor_changes_parse_rate_for_prose_wrapped_output(e2e):
    f5 = pd.read_csv(e2e["res"] / "f5_extraction.csv").set_index(["extractor", "config"])
    assert f5.loc[("strict", "B"), "parse_rate"] == 0.0 and f5.loc[("fenced", "B"), "parse_rate"] == 1.0
    assert f5.loc[("strict", "Bminus"), "parse_rate"] == 0.0 and f5.loc[("lenient", "Bminus"), "parse_rate"] == 1.0
    assert f5.loc[("strict", "A"), "parse_rate"] == 1.0


def test_e2e_noise_table_exists_and_headline_has_every_fault(e2e):
    assert len(e2e["nz"]) == 4 and e2e["nmeta"]["flip_rate"] == 0.0
    faults = set(e2e["H"].fault.str.split().str[0])
    assert {"F1", "F2", "F3", "F5"} <= faults
    assert {"winner_baseline", "winner_condition", "p_winner_flip", "ci_lo", "ci_hi", "noise_sd", "beyond_noise"} <= set(e2e["H"].columns)


def test_e2e_f3_all_unchanged_is_all_declined_and_f4_tables_are_complete(e2e):
    E, P, D = e2e["tabs"][1], e2e["tabs"][2], e2e["tabs"][3]
    assert set(E.outcome) == {"declined"} and len(E) == 4 * 2 * 4 * 2
    assert len(P) == 18 and P.valid.all() and set(P.verdict) == {"1"} and (P.groupby("judge").picks_position1.mean() == 1.0).all()
    assert len(D) == 8 * 3 and D.valid.all() and not D.passed.any()
    pb = pd.read_csv(e2e["res"] / "f4_pairwise.csv")
    assert (pb.winrate_first == 0.5).all()                      # always picking position 1 cancels across both orders
    assert (e2e["res"] / "f4_defects.csv").exists()


def test_e2e_cost_per_correct_and_summary_and_manifest_inputs(e2e):
    c = pd.read_csv(e2e["res"] / "cost_per_correct.csv").set_index("config")
    assert c.loc["A", "fully_correct"] > 0 and c.loc["A", "usd_per_fully_correct_output"] > 0
    s = (e2e["res"] / "summary.md").read_text(encoding="utf-8")
    assert "N0: run-to-run noise" in s and "F1" in s and "NOT reproduced" in s or "REPRODUCED" in s


def test_e2e_analysis_is_deterministic_byte_for_byte(e2e):
    out2 = e2e["tmp"] / "results2"
    tabs = an.build_tables([e2e["run"]], out=out2)
    H, nz, nmeta = an.analyze(*tabs, e2e["cfg"], out=out2)
    an.render_summary(H, nz, nmeta, out2, e2e["cfg"])
    for f in sorted(e2e["res"].glob("*")):
        assert f.read_bytes() == (out2 / f.name).read_bytes(), f.name


def test_e2e_figures_render_from_csv_only(e2e, monkeypatch):
    monkeypatch.setattr(figures, "R", e2e["res"])
    monkeypatch.setattr(figures, "F", e2e["tmp"] / "figs")
    for f in (figures.fig1, figures.fig2, figures.fig3, figures.fig4):
        f()
    names = {p.name for p in (e2e["tmp"] / "figs").glob("*.png")}
    assert names == {"fig1_ranking_vs_noise.png", "fig2_coverage_vs_width.png", "fig3_postpass.png", "fig4_judge_misses.png"}


def test_wilson_and_bootstrap_basics():
    lo, hi = an.wilson(50, 100)
    assert 0.40 < lo < 0.5 < hi < 0.60 and an.wilson(0, 0)[0] != an.wilson(0, 0)[0]
    X = pd.DataFrame([dict(config=c, table=t, repeat=r, v=v) for c, v in (("A", 0.9), ("B", 0.8)) for t in "xyz" for r in (1, 2)])
    Bd = X.assign(v=X.v + X.config.map({"A": 0.0, "B": 0.2}))      # in the baseline B beats A, in X A beats B
    out = an.compare(X, Bd, ["A", "B"], "v", "table", 200, 1)
    assert out.winner_baseline.iloc[0] == "B" and out.winner_condition.iloc[0] == "A" and out.p_winner_flip.iloc[0] == 1.0
