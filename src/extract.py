"""Output extraction (F5). Three modes applied to the SAME cached response text.

  strict  : the whole response must parse as YAML with a `semantic_models` list. Any prose or ``` fence fails it.
  fenced  : take the first ``` / ```yaml / ```yml fenced block; if the response has no fence, use the whole
            response (so a model that follows "YAML only" is not penalised). Then parse.
  lenient : fenced block if present, else drop leading/trailing prose: start at the first `semantic_models:` line
            and stop at the first later line that is neither indented, blank, a YAML list item nor a comment.

Headline scores use `fenced`. An extraction either yields a parsed dict with a non-empty `semantic_models`
list of mappings, or fails with a reason.
"""
import re
from dataclasses import dataclass

import yaml

MODES = ("strict", "fenced", "lenient")
POST_FREEZE_MODES = ("fenced+repair",)    # added after freeze-v1 for a free re-score; never the headline extractor
FENCE = re.compile(r"```[ \t]*(?:ya?ml)?[ \t]*\n(.*?)\n[ \t]*```", re.S | re.I)
START = re.compile(r"^semantic_models:\s*$", re.M)


@dataclass
class Extraction:
    mode: str
    ok: bool
    yaml_text: str | None
    data: dict | None
    error: str | None = None
    repaired: int = 0          # number of lines `fenced+repair` quoted (0 for every other mode)


def _parse(mode, text):
    if text is None or not text.strip():
        return Extraction(mode, False, None, None, "empty")
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as e:
        return Extraction(mode, False, text, None, f"yaml_error: {str(e)[:120]}")
    if not isinstance(data, dict) or not isinstance(data.get("semantic_models"), list) \
            or not data["semantic_models"] or not all(isinstance(m, dict) for m in data["semantic_models"]):
        return Extraction(mode, False, text, None, "no_semantic_models")
    return Extraction(mode, True, text, data)


def _lenient_slice(text):
    m = START.search(text)
    if not m:
        return text
    kept = []
    for line in text[m.start():].splitlines():
        if line.strip() == "" or line[0] in " \t-#" or line.startswith("semantic_models:"):
            kept.append(line)
        elif re.match(r"^[A-Za-z_][\w-]*:", line):    # another top-level key (e.g. `metrics:`) stays
            kept.append(line)
        else:
            break                                      # prose or a closing fence
    return "\n".join(kept)


PLAIN_LINE = re.compile(r"^(?P<lead>[ \t]*(?:-[ \t]+)*)(?P<key>[A-Za-z_][\w.\-]*):[ \t]+(?P<val>\S.*?)[ \t]*$")
NOT_PLAIN_START = set("\"'[{|>&*!%@`#")


def repair_plain_scalars(text: str):
    """Quote any plain scalar VALUE that contains ': ' (an invalid plain scalar in YAML), e.g.
    `description: Synthetic retail table: carts.` -> `description: 'Synthetic retail table: carts.'`.
    Lines whose value is already quoted, a flow collection, a block scalar, an anchor/tag or a comment are left alone.
    Returns (repaired_text, number_of_lines_changed)."""
    out, n = [], 0
    for line in text.split("\n"):
        m = PLAIN_LINE.match(line)
        if m and ": " in m["val"] and m["val"][0] not in NOT_PLAIN_START:
            line = f"{m['lead']}{m['key']}: '" + m["val"].replace("'", "''") + "'"
            n += 1
        out.append(line)
    return "\n".join(out), n


def extract(text: str, mode: str) -> Extraction:
    text = text or ""
    if mode == "strict":
        return _parse(mode, text)
    fence = FENCE.search(text)
    if mode == "fenced":
        return _parse(mode, fence.group(1) if fence else text)
    if mode == "lenient":
        return _parse(mode, fence.group(1) if fence else _lenient_slice(text))
    if mode == "fenced+repair":
        fixed, n = repair_plain_scalars(fence.group(1) if fence else text)
        e = _parse(mode, fixed)
        e.repaired = n
        return e
    raise ValueError(mode)
