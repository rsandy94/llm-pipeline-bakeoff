"""Anthropic Messages API adapter (claude-haiku-5-5, claude-sonnet-5-5).

Verified 2026-12-19 (docs: thinking, effort, Haiku 5.5 migration guide):
  - Omitting `thinking` = adaptive thinking on; `thinking: {"type":"disabled"}` turns it off (Haiku 5.5: works at
    effort <= high; default effort is medium).
  - Thinking tokens count toward max_tokens and are billed as output tokens. usage has NO separate thinking-token
    field, so `reasoning_tokens` is None here; thinking is visible as `thinking_blocks` and in output_tokens.
  - Never send temperature/top_p/top_k to Claude 5.5 models (400).
  - Always stream (large max_tokens); the final message is the same object a non-streaming call returns.
"""
import os

from .base import Adapter, Parsed, require_env


class AnthropicAdapter(Adapter):
    vendor = "anthropic"

    def make_client(self):
        import anthropic
        return anthropic.Anthropic(api_key=require_env(self.vendor_cfg["env"]), max_retries=0, timeout=1800.0)

    def build_request(self, mcfg, prompt, max_tokens):
        req = {"model": mcfg["model"], "max_tokens": max_tokens,
               "messages": [{"role": "user", "content": prompt}]}
        if mcfg.get("thinking") == "disabled":
            req["thinking"] = {"type": "disabled"}
        return req

    def send(self, req):
        with self.client.messages.stream(**req) as stream:
            msg = stream.get_final_message()
        return msg.model_dump(mode="json")

    def request_params(self, req):
        return {k: v for k, v in req.items() if k != "messages"}

    def parse(self, raw):
        blocks = raw.get("content") or []
        text = "".join(b.get("text", "") for b in blocks if b.get("type") == "text")
        u = raw.get("usage") or {}
        return Parsed(
            text=text,
            usage=dict(input_tokens=u.get("input_tokens"), output_tokens=u.get("output_tokens"),
                       reasoning_tokens=None, cached_input_tokens=u.get("cache_read_input_tokens")),
            stop_reason_raw=raw.get("stop_reason") or "",
            model_returned=raw.get("model") or "",
            extra=dict(thinking_blocks=sum(1 for b in blocks if b.get("type") in ("thinking", "redacted_thinking")),
                       text_blocks=sum(1 for b in blocks if b.get("type") == "text")),
        )
