"""DeepSeek adapter via the OpenAI-compatible endpoint (https://api.deepseek.com) with the `openai` SDK.
Also holds the shared chat-completions parser used by the Qwen adapter.

Verified 2026-12-19 (api-docs.deepseek.com pricing, thinking_mode, create-chat-completion):
  - Thinking is ON by default (effort high). We send nothing about thinking ("default mode").
  - Reasoning text arrives in choices[0].message.reasoning_content (kept in `raw`; `extra.reasoning_chars` records
    its length). Reasoning tokens: usage.completion_tokens_details.reasoning_tokens, inside completion_tokens.
  - max_tokens: 1..384K; default 64K in thinking mode. Docs do not state that reasoning counts toward max_tokens;
    the pilot checks this (a shared 16K cap on a wide table should truncate in thinking mode).
  - finish_reason values: stop, length, content_filter, tool_calls, insufficient_system_resource, aborted.
  - Thinking mode ignores temperature/top_p => never sent.
"""
from .base import Adapter, Parsed, require_env


class ChatCompatAdapter(Adapter):
    """OpenAI-compatible /chat/completions. Subclasses set base_url / extra request fields."""

    def base_url(self):
        return self.vendor_cfg.get("base_url")

    def make_client(self):
        import openai
        return openai.OpenAI(api_key=require_env(self.vendor_cfg["env"]), base_url=self.base_url(),
                             max_retries=0, timeout=1800.0)

    def extra_body(self, mcfg):
        return None

    def build_request(self, mcfg, prompt, max_tokens):
        req = {"model": mcfg["model"], "messages": [{"role": "user", "content": prompt}],
               "max_tokens": max_tokens}
        eb = self.extra_body(mcfg)
        if eb:
            req["extra_body"] = eb
        return req

    def send(self, req):
        return self.client.chat.completions.create(**req).model_dump(mode="json")

    def request_params(self, req):
        return {k: v for k, v in req.items() if k != "messages"}

    def parse(self, raw):
        choice = (raw.get("choices") or [{}])[0]
        msg = choice.get("message") or {}
        u = raw.get("usage") or {}
        reasoning = msg.get("reasoning_content") or ""
        return Parsed(
            text=msg.get("content") or "",
            usage=dict(input_tokens=u.get("prompt_tokens"), output_tokens=u.get("completion_tokens"),
                       reasoning_tokens=(u.get("completion_tokens_details") or {}).get("reasoning_tokens"),
                       cached_input_tokens=u.get("prompt_cache_hit_tokens")
                       if u.get("prompt_cache_hit_tokens") is not None
                       else (u.get("prompt_tokens_details") or {}).get("cached_tokens")),
            stop_reason_raw=choice.get("finish_reason") or "",
            model_returned=raw.get("model") or "",
            extra=dict(reasoning_chars=len(reasoning)),
        )


class DeepSeekAdapter(ChatCompatAdapter):
    vendor = "deepseek"
