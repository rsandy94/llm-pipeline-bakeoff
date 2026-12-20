"""Fake vendor responses and clients (no network). Raw dicts mirror each vendor's documented response shape."""
import re
from contextlib import contextmanager
from datetime import datetime, timezone

from adapters.base import Adapter, Parsed, RawResult


# ------------------------------------------------------------ raw response builders
def anthropic_raw(text="semantic_models: []", stop="end_turn", thinking_blocks=0, inp=100, out=50, model="claude-haiku-5-5"):
    content = [{"type": "thinking", "thinking": "", "signature": "sig"} for _ in range(thinking_blocks)]
    if text is not None:
        content.append({"type": "text", "text": text})
    return {"id": "msg_1", "type": "message", "role": "assistant", "model": model, "content": content,
            "stop_reason": stop, "usage": {"input_tokens": inp, "output_tokens": out, "cache_read_input_tokens": 0}}


def openai_raw(text="x", status="completed", reason=None, reasoning=0, inp=100, out=50, refusal=None, model="gpt-5.6-luna"):
    parts = []
    if text is not None:
        parts.append({"type": "output_text", "text": text})
    if refusal:
        parts.append({"type": "refusal", "refusal": refusal})
    return {"id": "resp_1", "model": model, "status": status,
            "incomplete_details": {"reason": reason} if reason else None,
            "output": [{"type": "reasoning", "summary": []}, {"type": "message", "content": parts}],
            "usage": {"input_tokens": inp, "output_tokens": out, "output_tokens_details": {"reasoning_tokens": reasoning},
                      "input_tokens_details": {"cached_tokens": 0}}}


def chat_raw(text="x", finish="stop", reasoning_content=None, reasoning=0, inp=100, out=50, model="deepseek-v4-pro"):
    msg = {"role": "assistant", "content": text}
    if reasoning_content is not None:
        msg["reasoning_content"] = reasoning_content
    return {"id": "c1", "model": model, "choices": [{"index": 0, "message": msg, "finish_reason": finish}],
            "usage": {"prompt_tokens": inp, "completion_tokens": out, "total_tokens": inp + out,
                      "completion_tokens_details": {"reasoning_tokens": reasoning}, "prompt_cache_hit_tokens": 0}}


# ------------------------------------------------------------ fake SDK clients
class Dumpable:
    def __init__(self, d):
        self._d = d

    def model_dump(self, mode=None):
        return self._d


class HTTPError(Exception):
    def __init__(self, code):
        super().__init__(f"HTTP {code}")
        self.status_code = code


class ScriptedClient:
    """Plays a list of outcomes (dict = success raw, int = HTTP error code) for every create/stream call."""

    def __init__(self, outcomes):
        self.outcomes = list(outcomes)
        self.calls = 0
        self.last_kwargs = None
        self.messages = self
        self.responses = self
        self.chat = self
        self.completions = self

    def _next(self, kwargs):
        self.calls += 1
        self.last_kwargs = kwargs
        o = self.outcomes.pop(0)
        if isinstance(o, int):
            raise HTTPError(o)
        return Dumpable(o)

    def create(self, **kw):          # openai responses / chat completions
        return self._next(kw)

    @contextmanager
    def stream(self, **kw):          # anthropic
        msg = self._next(kw)

        class S:
            def get_final_message(self_inner):
                return msg
        yield S()


# ------------------------------------------------------------ fake adapter for runner / pipeline tests
class FakeAdapter(Adapter):
    """Calls respond(mcfg, prompt, max_tokens) -> text (or (text, stop_reason_raw)); no SDK involved."""
    vendor = "fake"

    def __init__(self, vendor, respond):
        super().__init__({})
        self.vendor = vendor
        self.respond = respond
        self.n = 0

    def call(self, mcfg, prompt, max_tokens):
        self.n += 1
        r = self.respond(mcfg, prompt, max_tokens)
        text, stop = (r if isinstance(r, tuple) else (r, {"anthropic": "end_turn", "openai": "completed"}.get(self.vendor, "stop")))
        usage = dict(input_tokens=len(prompt) // 4, output_tokens=max(1, len(text) // 4), reasoning_tokens=None,
                     cached_input_tokens=None)
        return RawResult(vendor=self.vendor, request_params={"model": mcfg["model"], "max_tokens": max_tokens},
                         raw={"fake": True}, parsed=Parsed(text=text, usage=usage, stop_reason_raw=stop,
                                                            model_returned=mcfg["model"]),
                         latency_s=0.0, timestamp=datetime.now(timezone.utc).isoformat())


def table_in_prompt(prompt):
    m = re.search(r'"table":"([a-z_]+)"', prompt)
    return m.group(1) if m else None
