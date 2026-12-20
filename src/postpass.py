"""F2 heuristic post-pass: the name-based "safety" reclassifier real pipelines bolt on.

It re-sorts every column the model placed as a categorical dimension or a measure by keyword match:
  name matches the list  -> measure (agg `sum`)
  otherwise              -> categorical dimension      (the default)
Entities and time dimensions are left alone. Keyword lists live in keywords.py (frozen before the full run).
Operates on a role map {column: {"role":..., "agg":...}} so it applies to any extractor's output.
"""
from keywords import LISTS, matches

MOVABLE = {"categorical_dim", "measure"}


def apply(role_map: dict, list_name: str) -> dict:
    kw = LISTS[list_name]
    out = {}
    for col, v in role_map.items():
        if v["role"] not in MOVABLE:
            out[col] = dict(v)
        elif matches(col, kw):
            out[col] = {"role": "measure", "agg": v.get("agg") if v["role"] == "measure" and v.get("agg") else "sum"}
        else:
            out[col] = {"role": "categorical_dim", "agg": None}
    return out
