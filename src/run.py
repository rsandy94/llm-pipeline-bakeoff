"""Runner. Resumable (skips cached calls), concurrency per vendor, hard budget stop, raw logging.

  python src/run.py --run-id pilot --pilot                    # live, all stages in order
  python src/run.py --run-id full --stages gen,edit           # live, selected stages
  python src/run.py --run-id full --dry-run [--calibrate runs/pilot]   # call counts and $ estimates, no API
  python src/run.py --run-id full --batch --stages gen        # submit OpenAI/Anthropic batches (+ sync others)
  python src/run.py --run-id full --collect                   # fetch finished batches into the cache

Cache: runs/<run_id>/raw/<stage>__<case>__<config>__<cap>__r<n>.json   (gitignored; never overwritten)
Ledger: runs/<run_id>/costs.jsonl   Errors: runs/<run_id>/errors.jsonl
"""
import argparse
import json
import sys
import threading
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict
from pathlib import Path

import pandas as pd

import jobs as J
from adapters import get_adapter
from adapters.base import CallFailed, MissingKey
from common import ROOT, load_config, load_env, read_json, write_json
from ledger import BudgetExceeded, Ledger, price_usage

STAGES = ["gen", "edit", "jp", "jd"]


def cache_path(run_dir, job):
    return Path(run_dir) / "raw" / f"{job.key}.json"


def record_for(job, result, batch=False):
    return dict(job=dict(stage=job.stage, case=job.case, config=job.config, cap=job.cap, repeat=job.repeat,
                         max_tokens=job.max_tokens, meta=job.meta),
                vendor=result.vendor, request_params=result.request_params, raw=result.raw,
                parsed=asdict(result.parsed), latency_s=result.latency_s, timestamp=result.timestamp,
                attempts=result.attempts, batch=batch)


def execute(jobs, cfg, run_dir, adapters=None, ledger=None, log=print):
    """Run all uncached jobs. Returns Counter of outcomes. Raises MissingKey (fix env and rerun: cache resumes)."""
    run_dir = Path(run_dir)
    ledger = ledger or Ledger(run_dir / "costs.jsonl", cfg["budget_usd"])
    todo = [j for j in jobs if not cache_path(run_dir, j).exists()]
    log(f"  {len(jobs)} planned, {len(jobs) - len(todo)} cached, {len(todo)} to run")
    adapters = adapters or {}
    stop = threading.Event()
    fatal = []
    out = Counter()
    lock = threading.Lock()

    def adapter(vendor):
        if vendor not in adapters:
            adapters[vendor] = get_adapter(vendor, cfg)
        return adapters[vendor]

    def run_one(job):
        if stop.is_set():
            return "skipped"
        mcfg = cfg["models"][job.config]
        try:
            ledger.check()
            res = adapter(mcfg["vendor"]).call(mcfg, job.prompt, job.max_tokens)
        except BudgetExceeded as e:
            stop.set()
            with lock:
                fatal.append(e)
            return "budget"
        except MissingKey as e:
            stop.set()
            with lock:
                fatal.append(e)
            return "nokey"
        except CallFailed as e:
            with lock:
                with (run_dir / "errors.jsonl").open("a", encoding="utf-8") as f:
                    f.write(json.dumps(dict(key=job.key, error=str(e))) + "\n")
            return "failed"
        write_json(cache_path(run_dir, job), record_for(job, res))
        ledger.record(key=job.key, stage=job.stage, config=job.config, vendor=mcfg["vendor"], mcfg=mcfg,
                      usage=res.parsed.usage)
        return "done"

    run_dir.mkdir(parents=True, exist_ok=True)
    by_vendor = defaultdict(list)
    for j in todo:
        by_vendor[cfg["models"][j.config]["vendor"]].append(j)

    def run_vendor(vendor, vjobs):
        c = Counter()
        with ThreadPoolExecutor(cfg["concurrency_per_vendor"]) as pool:
            for f in as_completed([pool.submit(run_one, j) for j in vjobs]):
                c[f.result()] += 1
        return c

    if by_vendor:
        with ThreadPoolExecutor(len(by_vendor)) as outer:
            for fut in [outer.submit(run_vendor, v, js) for v, js in by_vendor.items()]:
                out.update(fut.result())
    log(f"  results: {dict(out)}  total spent ${ledger.total:.4f}")
    if fatal:
        raise fatal[0]
    return out


# ---------------------------------------------------------------- estimation
def calibration(run_dir):
    """Per (stage, config) ratios actual/estimated tokens from a finished run (usually the pilot)."""
    if not run_dir or not Path(run_dir, "raw").exists():
        return {}
    acc = defaultdict(lambda: [0, 0, 0, 0])
    for p in Path(run_dir, "raw").glob("*.json"):
        r = read_json(p)
        j, u = r["job"], r["parsed"]["usage"]
        if u.get("input_tokens") is None:
            continue
        a = acc[(j["stage"], j["config"])]
        a[0] += u["input_tokens"]; a[1] += j["meta"]["est_in"]
        a[2] += u["output_tokens"] or 0; a[3] += j["meta"]["est_out"]
    return {k: (v[0] / v[1] if v[1] else 1.0, v[2] / v[3] if v[3] else 1.0) for k, v in acc.items()}


def estimate(jobs, cfg, batch=False, calib=None):
    calib = calib or {}
    rows = []
    for j in jobs:
        m = cfg["models"][j.config]
        ri, ro = calib.get((j.stage, j.config), (1.0, 1.0))
        ti, to = j.meta["est_in"] * ri, j.meta["est_out"] * ro
        use_batch = batch and m.get("batch_discount")
        rows.append(dict(stage=j.stage, vendor=m["vendor"], config=j.config, calls=1, est_in=ti, est_out=to,
                         usd=price_usage(m, ti, to, batch=bool(use_batch))))
    return pd.DataFrame(rows)


def print_estimate(df, cfg, title):
    if df.empty:
        print(f"{title}: no jobs")
        return 0.0
    g = df.groupby(["stage", "vendor"]).agg(calls=("calls", "sum"), in_M=("est_in", lambda s: s.sum() / 1e6),
                                            out_M=("est_out", lambda s: s.sum() / 1e6), usd=("usd", "sum")).round(3)
    print(f"\n{title}\n{g.to_string()}")
    print("by vendor:", df.groupby("vendor")["usd"].sum().round(2).to_dict())
    print("by config:", df.groupby("config")["usd"].sum().round(2).to_dict())
    tot = df["usd"].sum()
    print(f"TOTAL calls={int(df['calls'].sum())}  est ${tot:.2f}  (budget ${cfg['budget_usd']})")
    return tot


# ---------------------------------------------------------------- CLI
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--stages", default=",".join(STAGES))
    ap.add_argument("--pilot", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--batch", action="store_true")
    ap.add_argument("--collect", action="store_true")
    ap.add_argument("--calibrate", default=None, help="run dir (e.g. runs/pilot) to calibrate token estimates")
    a = ap.parse_args()
    names = load_env()
    if names:
        print("loaded from .env (names only):", ", ".join(names))
    cfg = load_config()
    run_dir = ROOT / "runs" / a.run_id
    run_dirs = [run_dir]
    if a.collect:
        import batch as B
        B.collect(run_dir, cfg)
        return
    all_jobs = []
    for stage in [s for s in a.stages.split(",") if s]:
        jobs, skipped = J.plan(stage, cfg, run_dir, run_dirs, pilot=a.pilot, dry=a.dry_run)
        if skipped:
            print(f"[{stage}] skipped {len(skipped)} (table, config) pairs with missing generations, e.g. {skipped[:3]}")
        print(f"[{stage}] {len(jobs)} jobs")
        if a.dry_run:
            all_jobs += jobs
            continue
        if a.batch:
            import batch as B
            B.submit(jobs, cfg, run_dir)
        else:
            execute(jobs, cfg, run_dir)
    if a.dry_run:
        calib = calibration(a.calibrate) if a.calibrate else {}
        title = f"DRY RUN {'(pilot)' if a.pilot else '(full)'}{' calibrated on ' + a.calibrate if calib else ' (heuristic token estimates)'}"
        tot = print_estimate(estimate(all_jobs, cfg, calib=calib), cfg, title)
        tb = estimate(all_jobs, cfg, batch=True, calib=calib)["usd"].sum()
        print(f"with --batch where available: est ${tb:.2f}")
        if tot > cfg["budget_usd"]:
            print("OVER BUDGET: propose cuts before running.")


if __name__ == "__main__":
    main()
