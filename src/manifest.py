"""results/manifest.json and results/costs.md: run ids, model ids exactly as RETURNED by the vendors, run dates,
configs and params, cap modes, repeats, seed, prompt hashes, freeze commit, total cost.
Run: python src/manifest.py [run_dir ...]
"""
import json
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd

from common import ROOT, load_config, prompt_hashes, read_json, sha256_file
from ledger import Ledger


def git(*a):
    try:
        return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    except Exception:  # noqa: BLE001
        return None


def build(run_dirs):
    cfg = load_config()
    returned, dates, cost_rows = defaultdict(set), [], []
    n_calls = Counter()
    for rd in run_dirs:
        for p in Path(rd, "raw").glob("*.json"):
            r = read_json(p)
            returned[r["job"]["config"]].add(r["parsed"]["model_returned"])
            if r.get("timestamp"):
                dates.append(r["timestamp"][:10])
            n_calls[r["job"]["stage"]] += 1
        cp = Path(rd, "costs.jsonl")
        if cp.exists():
            cost_rows += Ledger(cp, 1e9).rows()
    C = pd.DataFrame(cost_rows)
    tags = git("tag", "--list", "freeze-v1")
    m = dict(
        run_ids=[Path(r).name for r in run_dirs], run_dates=sorted(set(dates)),
        seed=cfg["seed"], repeats=cfg["repeats"], edit_repeats=cfg["edit_repeats"], caps=cfg["caps"],
        headline_extractor=cfg["headline_extractor"], budget_usd=cfg["budget_usd"],
        models={k: dict(v, model_ids_returned=sorted(returned.get(k, []))) for k, v in cfg["models"].items()},
        calls_by_stage=dict(n_calls), prompt_sha256=prompt_hashes(), config_sha256=sha256_file(ROOT / "config.yaml"),
        truth_sha256=sha256_file(ROOT / "schemas" / "truth.json"),
        freeze_tag=tags or None, freeze_commit=git("rev-list", "-n", "1", "freeze-v1") if tags else None,
        head_commit=git("rev-parse", "HEAD"), total_cost_usd=round(float(C.cost_usd.sum()), 4) if len(C) else 0.0)
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    (out / "manifest.json").write_text(json.dumps(m, indent=1, sort_keys=True), encoding="utf-8")
    lines = ["# Costs", "", f"Total: ${m['total_cost_usd']:.2f} (budget ${cfg['budget_usd']})", ""]
    if len(C):
        for title, col in (("By stage", "stage"), ("By vendor", "vendor"), ("By config", "config")):
            lines += [f"## {title}", "", C.groupby(col).cost_usd.sum().round(4).to_frame("usd").to_markdown(), ""]
    (out / "costs.md").write_text("\n".join(lines), encoding="utf-8")
    return m


if __name__ == "__main__":
    dirs = [Path(a) for a in sys.argv[1:]] or [ROOT / "runs" / "full"]
    print(json.dumps({k: v for k, v in build(dirs).items() if k in ("run_ids", "total_cost_usd", "freeze_tag")}))
