"""Post-pass keyword lists (F2). Committed before the freeze; do not tune after the pilot.

Matching rule (shared by gen_schemas stats and postpass.py): a column name matches a list
when ANY of its underscore-separated tokens, lowercased, equals a keyword.
So `price_tier` matches medium/broad (token `price`), `discount_factor` matches nothing
(token `discount` is not `count`), `ltv` matches nothing.
"""

NARROW = ("amount", "total", "count", "sum")
MEDIUM = NARROW + ("qty", "price", "cost")
BROAD = MEDIUM + ("revenue", "value", "num", "avg")

LISTS = {"narrow": NARROW, "medium": MEDIUM, "broad": BROAD}


def matches(name: str, keywords) -> bool:
    return any(tok in keywords for tok in name.lower().split("_"))
