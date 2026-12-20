"""Render the correct MetricFlow semantic_models YAML for every table from schemas/truth.json.
Output: schemas/gold/<table>.yaml. These are the reference answers and the base files for edit cases.
Run: python src/gold.py
"""
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def entity_name(col: str) -> str:
    return col[:-3] if col.endswith("_id") else col


def render(schema: dict, truth_cols: dict) -> str:
    table = schema["table"]
    cols = schema["columns"]
    by_role = {}
    for c in cols:
        by_role.setdefault(truth_cols[c["name"]]["role"], []).append(c)

    time_dims = by_role.get("time_dim", [])
    assert time_dims, f"{table}: needs at least one time dimension"
    entities = []
    for c in by_role["primary_entity"]:
        entities.append(dict(name=entity_name(c["name"]), type="primary", expr=c["name"]))
    for c in by_role.get("foreign_entity", []):
        entities.append(dict(name=entity_name(c["name"]), type="foreign", expr=c["name"]))
    dims = []
    for c in by_role.get("categorical_dim", []):
        dims.append(dict(name=c["name"], type="categorical"))
    for c in time_dims:
        dims.append(dict(name=c["name"], type="time", type_params=dict(time_granularity="day")))
    measures = []
    for c in by_role.get("measure", []):
        measures.append(dict(name=c["name"], description=c["comment"],
                             agg=truth_cols[c["name"]]["agg"], expr=c["name"]))
    sm = dict(name=table, description=schema["description"], model=f"ref('{table}')",
              defaults=dict(agg_time_dimension=time_dims[0]["name"]),
              entities=entities, dimensions=dims, measures=measures)
    return yaml.safe_dump(dict(semantic_models=[sm]), sort_keys=False, width=120, allow_unicode=True)


def main():
    truth = json.loads((ROOT / "schemas" / "truth.json").read_text())
    out = ROOT / "schemas" / "gold"
    out.mkdir(exist_ok=True)
    n = 0
    for p in sorted((ROOT / "schemas").glob("*/*.json")):
        if p.parent.name == "gold":
            continue
        schema = json.loads(p.read_text())
        (out / f"{schema['table']}.yaml").write_text(render(schema, truth[schema["table"]]["columns"]))
        n += 1
    print(f"wrote {n} gold files")


if __name__ == "__main__":
    main()
