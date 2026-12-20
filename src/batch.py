"""Batch mode for OpenAI (/v1/responses) and Anthropic (Message Batches). 50% off list price.
DeepSeek has no documented batch API and Qwen is only the judge, so those vendors run synchronously.

submit(jobs, cfg, run_dir): groups uncached jobs by config (one model per OpenAI batch file), submits, and writes
    runs/<run>/batches/<name>.json holding batch_id and {custom_id -> job record skeleton}.
collect(run_dir, cfg): for every submitted batch that has ended, writes cache records and ledger rows.
Results are keyed by custom_id, never by position.
"""
import hashlib
import io
import json
from collections import defaultdict
from dataclasses import asdict
from pathlib import Path

from adapters import get_adapter
from adapters.base import Parsed
from common import read_json, write_json
from ledger import Ledger

BATCH_VENDORS = {"openai", "anthropic"}


def custom_id(key: str) -> str:
    return "j" + hashlib.sha1(key.encode()).hexdigest()[:30]


def build_batches(jobs, cfg, run_dir):
    """Pure: returns {name: dict(vendor, config, requests=[(custom_id, req)], jobs={custom_id: jobinfo})}."""
    out = {}
    adapters = {}
    for j in jobs:
        m = cfg["models"][j.config]
        if m["vendor"] not in BATCH_VENDORS:
            continue
        if (Path(run_dir) / "raw" / f"{j.key}.json").exists():
            continue
        ad = adapters.setdefault(m["vendor"], get_adapter(m["vendor"], cfg, client=object()))
        req = ad.build_request(m, j.prompt, j.max_tokens)
        name = f"{j.stage}-{j.config}"
        b = out.setdefault(name, dict(vendor=m["vendor"], config=j.config, requests=[], jobs={}))
        cid = custom_id(j.key)
        b["requests"].append((cid, req))
        b["jobs"][cid] = dict(key=j.key, stage=j.stage, case=j.case, config=j.config, cap=j.cap, repeat=j.repeat,
                              max_tokens=j.max_tokens, meta=j.meta, request_params=ad.request_params(req))
    return out


def submit(jobs, cfg, run_dir, clients=None, log=print):
    from run import execute
    run_dir = Path(run_dir)
    clients = clients or {}
    batches = build_batches(jobs, cfg, run_dir)
    for name, b in batches.items():
        mf = run_dir / "batches" / f"{name}.json"
        if mf.exists():
            log(f"  batch {name}: already submitted"); continue
        ad = get_adapter(b["vendor"], cfg, client=clients.get(b["vendor"]))
        if b["vendor"] == "anthropic":
            r = ad.client.messages.batches.create(
                requests=[{"custom_id": cid, "params": req} for cid, req in b["requests"]])
            bid = r.id
        else:
            lines = "\n".join(json.dumps({"custom_id": cid, "method": "POST", "url": "/v1/responses", "body": req})
                              for cid, req in b["requests"])
            f = ad.client.files.create(file=("batch.jsonl", io.BytesIO(lines.encode())), purpose="batch")
            bid = ad.client.batches.create(input_file_id=f.id, endpoint="/v1/responses", completion_window="24h").id
        write_json(mf, dict(vendor=b["vendor"], config=b["config"], batch_id=bid, jobs=b["jobs"], collected=False))
        log(f"  batch {name}: submitted {len(b['requests'])} requests, id {bid}")
    sync = [j for j in jobs if cfg["models"][j.config]["vendor"] not in BATCH_VENDORS]
    if sync:
        execute(sync, cfg, run_dir)


def _results(vendor, ad, batch_id):
    """Yield (custom_id, raw_dict or None, error_text or None) for a finished batch; None if not finished."""
    c = ad.client
    if vendor == "anthropic":
        if c.messages.batches.retrieve(batch_id).processing_status != "ended":
            return None
        res = []
        for item in c.messages.batches.results(batch_id):
            if item.result.type == "succeeded":
                res.append((item.custom_id, item.result.message.model_dump(mode="json"), None))
            else:
                res.append((item.custom_id, None, item.result.type))
        return res
    b = c.batches.retrieve(batch_id)
    if b.status not in ("completed", "failed", "expired", "cancelled"):
        return None
    res = []
    for fid in (b.output_file_id, getattr(b, "error_file_id", None)):
        if not fid:
            continue
        for line in c.files.content(fid).text.splitlines():
            d = json.loads(line)
            r = d.get("response") or {}
            if d.get("error") or r.get("status_code") != 200:
                res.append((d["custom_id"], None, json.dumps(d.get("error") or r.get("body"))[:300]))
            else:
                res.append((d["custom_id"], r["body"], None))
    return res


def collect(run_dir, cfg, clients=None, log=print):
    run_dir = Path(run_dir)
    clients = clients or {}
    ledger = Ledger(run_dir / "costs.jsonl", cfg["budget_usd"])
    for mf in sorted((run_dir / "batches").glob("*.json")):
        info = read_json(mf)
        if info["collected"]:
            continue
        ad = get_adapter(info["vendor"], cfg, client=clients.get(info["vendor"]))
        res = _results(info["vendor"], ad, info["batch_id"])
        if res is None:
            log(f"  {mf.stem}: not finished"); continue
        mcfg = cfg["models"][info["config"]]
        ok = bad = 0
        for cid, raw, err in res:
            j = info["jobs"].get(cid)
            if j is None:
                continue
            if raw is None:
                with (run_dir / "errors.jsonl").open("a", encoding="utf-8") as f:
                    f.write(json.dumps(dict(key=j["key"], error=f"batch: {err}")) + "\n")
                bad += 1
                continue
            parsed = ad.parse(raw)
            rec = dict(job={k: j[k] for k in ("stage", "case", "config", "cap", "repeat", "max_tokens", "meta")},
                       vendor=info["vendor"], request_params=j["request_params"], raw=raw, parsed=asdict(parsed),
                       latency_s=None, timestamp=None, attempts=1, batch=True)
            write_json(run_dir / "raw" / f"{j['key']}.json", rec)
            ledger.record(key=j["key"], stage=j["stage"], config=j["config"], vendor=info["vendor"], mcfg=mcfg,
                          usage=parsed.usage, batch=True)
            ok += 1
        info["collected"] = True
        write_json(mf, info)
        log(f"  {mf.stem}: collected {ok} ok, {bad} failed (rerun the stage to retry failures)")
