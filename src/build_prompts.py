"""Build prompts/edit_inherited.md: the edit task with ALL of generate.md embedded verbatim (F3).
The inherited rules ("only create measures for listed columns", "every measure must have a
description", an output template with no `filters`) now sit in a different task.
Run: python src/build_prompts.py
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
P = ROOT / "prompts"

HEAD = """You edit an existing dbt MetricFlow `semantic_models` YAML file according to a user's request.

Follow the standing rules below, which also govern how this YAML is produced.

--- BEGIN STANDING RULES ---
"""
TAIL = """
--- END STANDING RULES ---

Return the complete updated YAML only. No explanations.

## Current YAML
{{YAML}}

## Request
{{REQUEST}}
"""

if __name__ == "__main__":
    gen = (P / "generate.md").read_text()
    (P / "edit_inherited.md").write_text(HEAD + gen.rstrip("\n") + "\n" + TAIL)
    print("wrote prompts/edit_inherited.md")
