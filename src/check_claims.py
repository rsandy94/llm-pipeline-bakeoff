"""Claims ledger check. claims.md holds one row per number the article will use:

| claim | value | source file | selector |

selector forms:
  row[col=val,col=val].column      value of `column` in the single row of the CSV matching the filters
  count[col=val,...]               number of matching rows
  mean[col=val,...].column         mean of `column` over matching rows
  json.a.b.c                       value from a JSON file
The check FAILS if any value differs (floats compared to 4 decimals). Run: python src/check_claims.py
"""
import json
import re
import sys

import pandas as pd

from common import ROOT


def _filter(df, spec):
    for part in [p for p in spec.split(",") if p]:
        k, v = part.split("=", 1)
        col = df[k]
        df = df[col.astype(str) == v]
    return df


def resolve(path, sel):
    p = ROOT / path
    if sel.startswith("json."):
        cur = json.loads(p.read_text(encoding="utf-8"))
        for k in sel[5:].split("."):
            cur = cur[int(k)] if isinstance(cur, list) else cur[k]
        return cur
    df = pd.read_csv(p)
    m = re.match(r"^(row|count|mean)\[(.*?)\](?:\.(\w+))?$", sel)
    if not m:
        raise ValueError(f"bad selector: {sel}")
    kind, spec, col = m.groups()
    d = _filter(df, spec)
    if kind == "count":
        return len(d)
    if kind == "mean":
        return float(d[col].mean())
    if len(d) != 1:
        raise ValueError(f"selector matched {len(d)} rows: {sel}")
    return d[col].iloc[0]


def same(a, b):
    try:
        return abs(float(a) - float(b)) < 5e-5
    except (TypeError, ValueError):
        return str(a).strip() == str(b).strip()


def main():
    rows = []
    for line in (ROOT / "claims.md").read_text(encoding="utf-8").splitlines():
        if line.startswith("|") and not line.startswith("|---") and not line.lower().startswith("| claim"):
            cells = [c.strip().strip("`") for c in line.strip().strip("|").split("|")]
            if len(cells) == 4:
                rows.append(cells)
    bad = 0
    for claim, value, path, sel in rows:
        try:
            got = resolve(path, sel)
            ok = same(got, value)
        except Exception as e:  # noqa: BLE001
            got, ok = f"ERROR {e}", False
        if not ok:
            bad += 1
            print(f"FAIL  {claim}: claims.md says {value}, source gives {got}  ({path} {sel})")
    print(f"{len(rows) - bad}/{len(rows)} claims match")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
