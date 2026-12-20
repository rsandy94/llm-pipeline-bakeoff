"""OpenAI Responses API adapter (gpt-5.6-luna, gpt-5.6-terra).

Verified 2026-12-19 (reasoning guide + Responses reference):
  - Output limit param: `max_output_tokens` (min 16); counts visible AND reasoning tokens.
  - Truncation: response.status == "incomplete" and incomplete_details.reason == "max_output_tokens".
  - Reasoning tokens: usage.output_tokens_details.reasoning_tokens (already included in output_tokens).
  - Effort: "reasoning": {"effort": "none"|"low"|"medium"|...}; model pages list none..max, default medium.
  - temperature/top_p for gpt-5.6 NOT confirmed in docs => never sent.
"""
from .base import Adapter, Parsed, require_env


class OpenAIAdapter(Adapter):
    vendor = "openai"

    def make_client(self):
        import openai
        return openai.OpenAI(api_key=require_env(self.vendor_cfg["env"]), max_retries=0, timeout=1800.0)

    def build_request(self, mcfg, prompt, max_tokens):
        return {"model": mcfg["model"], "input": [{"role": "user", "content": prompt}],
                "max_output_tokens": max_tokens, "reasoning": {"effort": mcfg["reasoning_effort"]},
                "store": False}

    def send(self, req):
        return self.client.responses.create(**req).model_dump(mode="json")

    def request_params(self, req):
        return {k: v for k, v in req.items() if k != "input"}

    def parse(self, raw):
        text, refusal = [], []
        for item in raw.get("output") or []:
            if item.get("type") != "message":
                continue
            for part in item.get("content") or []:
                if part.get("type") == "output_text":
                    text.append(part.get("text", ""))
                elif part.get("type") == "refusal":
                    refusal.append(part.get("refusal", ""))
        status = raw.get("status") or ""
        reason = (raw.get("incomplete_details") or {}).get("reason")
        stop = f"{status}:{reason}" if reason else status
        u = raw.get("usage") or {}
        return Parsed(
            text="".join(text),
            usage=dict(input_tokens=u.get("input_tokens"), output_tokens=u.get("output_tokens"),
                       reasoning_tokens=(u.get("output_tokens_details") or {}).get("reasoning_tokens"),
                       cached_input_tokens=(u.get("input_tokens_details") or {}).get("cached_tokens")),
            stop_reason_raw=stop, model_returned=raw.get("model") or "",
            extra=dict(refusal_text="".join(refusal)) if refusal else {},
        )
