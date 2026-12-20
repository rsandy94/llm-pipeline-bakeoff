"""Normalisation of RAW vendor stop reasons into our own flags. Adapters log the raw string untouched;
this is the single, tested place where meaning is assigned.

Raw `stop_reason_raw` strings (set by adapters, never altered):
  anthropic : the API's stop_reason          ("end_turn", "max_tokens", "refusal", ...)
  openai    : "<status>" or "<status>:<incomplete_details.reason>"   ("completed", "incomplete:max_output_tokens")
  deepseek / qwen (chat completions): finish_reason ("stop", "length", "content_filter", ...)
"""
from dataclasses import dataclass

TRUNCATED = {
    "anthropic": {"max_tokens", "model_context_window_exceeded"},
    "openai": {"incomplete:max_output_tokens"},
    "deepseek": {"length"},
    "qwen": {"length"},
}
REFUSED = {
    "anthropic": {"refusal"},
    "openai": {"incomplete:content_filter", "failed"},
    "deepseek": {"content_filter"},
    "qwen": {"content_filter"},
}
# Documented non-error endings; anything else is flagged "unknown_stop" so it is visible, never silently ignored.
NORMAL_END = {
    "anthropic": {"end_turn", "stop_sequence"},
    "openai": {"completed"},
    "deepseek": {"stop"},
    "qwen": {"stop"},
}


@dataclass
class Normalized:
    truncated: bool
    refused: bool
    empty: bool
    unknown_stop: bool


def normalize(vendor: str, stop_reason_raw, text: str, refusal_text=None) -> Normalized:
    s = (stop_reason_raw or "")
    return Normalized(
        truncated=s in TRUNCATED[vendor],
        refused=s in REFUSED[vendor] or bool(refusal_text),
        empty=not (text or "").strip(),
        unknown_stop=s not in (TRUNCATED[vendor] | REFUSED[vendor] | NORMAL_END[vendor]),
    )
