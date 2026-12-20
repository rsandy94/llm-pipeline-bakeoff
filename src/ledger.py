"""Cost ledger. Every call is priced from usage x config prices and appended to runs/<run>/costs.jsonl.
Reasoning/thinking tokens are already inside each vendor's reported output tokens and are billed as output.
Cache discounts are ignored (we never rely on them), so cost is a slight overestimate, never an underestimate.
Once the running total reaches budget_usd, check() refuses new calls.
"""
import json
import threading
from pathlib import Path


class BudgetExceeded(Exception):
    pass


def price_usage(mcfg: dict, input_tokens, output_tokens, batch: bool = False) -> float:
    if input_tokens is None or output_tokens is None:
        return 0.0
    tier = None
    for t in mcfg["price"]["tiers"]:
        if t["max_input"] is None or input_tokens <= t["max_input"]:
            tier = t
            break
    cost = (input_tokens * tier["in"] + output_tokens * tier["out"]) / 1_000_000
    if batch:
        d = mcfg.get("batch_discount")
        if d:
            cost *= (1 - d)
    return cost


class Ledger:
    def __init__(self, path, budget_usd: float):
        self.path = Path(path)
        self.budget = float(budget_usd)
        self._lock = threading.Lock()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._total = 0.0
        if self.path.exists():
            for line in self.path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    self._total += json.loads(line)["cost_usd"]

    @property
    def total(self) -> float:
        return self._total

    def check(self):
        with self._lock:
            if self._total >= self.budget:
                raise BudgetExceeded(f"budget ${self.budget:.2f} reached (spent ${self._total:.4f}); "
                                     "ask the owner before raising budget_usd")

    def record(self, *, key: str, stage: str, config: str, vendor: str, mcfg: dict, usage: dict, batch=False):
        cost = price_usage(mcfg, usage.get("input_tokens"), usage.get("output_tokens"), batch)
        row = dict(key=key, stage=stage, config=config, vendor=vendor, model=mcfg["model"],
                   input_tokens=usage.get("input_tokens"), output_tokens=usage.get("output_tokens"),
                   reasoning_tokens=usage.get("reasoning_tokens"), batch=batch, cost_usd=cost,
                   usage_missing=usage.get("input_tokens") is None or usage.get("output_tokens") is None)
        with self._lock:
            with self.path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(row) + "\n")
            self._total += cost
        return cost

    def rows(self):
        return [json.loads(l) for l in self.path.read_text(encoding="utf-8").splitlines() if l.strip()] \
            if self.path.exists() else []
