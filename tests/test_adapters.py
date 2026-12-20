import pytest

from adapters import get_adapter
from adapters.base import CallFailed, MissingKey, is_retryable
from common import load_config
from fakes import ScriptedClient, anthropic_raw, chat_raw, openai_raw
from normalize import normalize

CFG = load_config()
M = CFG["models"]


def ad(vendor, client=None):
    return get_adapter(vendor, CFG, client=client, sleep=lambda s: None)


# ---------------------------------------------------------------- request shape
def test_anthropic_request_default_has_no_thinking_field_and_no_sampling_params():
    r = ad("anthropic").build_request(M["B"], "p", 16384)
    assert "thinking" not in r and r["max_tokens"] == 16384 and r["model"] == "claude-haiku-5-5"
    assert not {"temperature", "top_p", "top_k"} & set(r)


def test_anthropic_request_thinking_disabled():
    assert ad("anthropic").build_request(M["Bminus"], "p", 100)["thinking"] == {"type": "disabled"}


def test_openai_request_uses_responses_api_params():
    r = ad("openai").build_request(M["A"], "p", 16384)
    assert r["max_output_tokens"] == 16384 and r["reasoning"] == {"effort": "none"} and r["store"] is False
    assert ad("openai").build_request(M["Aplus"], "p", 10)["reasoning"] == {"effort": "medium"}
    assert not {"temperature", "top_p"} & set(r)


def test_deepseek_request_sends_nothing_about_thinking():
    r = ad("deepseek").build_request(M["C"], "p", 64000)
    assert r == {"model": "deepseek-v4-pro", "messages": [{"role": "user", "content": "p"}], "max_tokens": 64000}


def test_qwen_request_disables_thinking_via_extra_body(monkeypatch):
    r = ad("qwen").build_request(M["Jqwen"], "p", 8192)
    assert r["extra_body"] == {"enable_thinking": False} and r["model"] == "qwen3.7-plus-2026-05-26"


def test_qwen_needs_base_url_env(monkeypatch):
    monkeypatch.delenv("DASHSCOPE_BASE_URL", raising=False)
    with pytest.raises(MissingKey):
        ad("qwen").base_url()
    monkeypatch.setenv("DASHSCOPE_BASE_URL", "https://example.test/compatible-mode/v1")
    assert ad("qwen").base_url().endswith("/compatible-mode/v1")


def test_missing_key_raises_without_leaking(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(MissingKey) as e:
        ad("openai").make_client()
    assert "OPENAI_API_KEY" in str(e.value) and "sk-" not in str(e.value)


# ---------------------------------------------------------------- parsing quirks (one test per quirk)
def test_anthropic_normal():
    p = ad("anthropic").parse(anthropic_raw("hello", inp=7, out=9))
    assert (p.text, p.stop_reason_raw, p.usage["input_tokens"], p.usage["output_tokens"]) == ("hello", "end_turn", 7, 9)
    assert p.model_returned == "claude-haiku-5-5" and p.usage["reasoning_tokens"] is None


def test_anthropic_thinking_exhausts_max_tokens_gives_empty_text_and_truncated():
    p = ad("anthropic").parse(anthropic_raw(None, stop="max_tokens", thinking_blocks=2, out=16384))
    n = normalize("anthropic", p.stop_reason_raw, p.text)
    assert p.text == "" and p.extra["thinking_blocks"] == 2 and n.truncated and n.empty


def test_anthropic_refusal():
    p = ad("anthropic").parse(anthropic_raw("", stop="refusal"))
    assert normalize("anthropic", p.stop_reason_raw, p.text).refused


def test_openai_incomplete_max_output_tokens_is_truncation_and_reasoning_tokens_reported():
    p = ad("openai").parse(openai_raw("partial", status="incomplete", reason="max_output_tokens", reasoning=16000, out=16384))
    assert p.stop_reason_raw == "incomplete:max_output_tokens" and p.usage["reasoning_tokens"] == 16000
    assert normalize("openai", p.stop_reason_raw, p.text).truncated


def test_openai_completed_and_refusal_part():
    p = ad("openai").parse(openai_raw(None, refusal="I can't help"))
    assert p.text == "" and p.extra["refusal_text"] == "I can't help"
    assert normalize("openai", p.stop_reason_raw, p.text, p.extra.get("refusal_text")).refused
    q = ad("openai").parse(openai_raw("ok"))
    assert q.stop_reason_raw == "completed" and not normalize("openai", "completed", "ok").truncated


def test_deepseek_reasoning_content_and_reasoning_tokens_and_length():
    p = ad("deepseek").parse(chat_raw(None, finish="length", reasoning_content="thinking " * 50, reasoning=16000, out=16384))
    assert p.text == "" and p.extra["reasoning_chars"] == 450 and p.usage["reasoning_tokens"] == 16000
    n = normalize("deepseek", p.stop_reason_raw, p.text)
    assert n.truncated and n.empty


def test_deepseek_other_finish_reasons_are_flagged_not_hidden():
    for fr in ("insufficient_system_resource", "aborted"):
        n = normalize("deepseek", fr, "x")
        assert n.unknown_stop and not n.truncated
    assert normalize("deepseek", "content_filter", "x").refused


def test_qwen_parses_like_chat_compat():
    p = ad("qwen").parse(chat_raw("y", model="qwen3.7-plus-2026-05-26"))
    assert p.text == "y" and p.model_returned == "qwen3.7-plus-2026-05-26" and p.extra["reasoning_chars"] == 0


def test_malformed_raw_does_not_crash_parsers():
    for v in ("anthropic", "openai", "deepseek", "qwen"):
        p = ad(v).parse({})
        assert p.text == "" and p.stop_reason_raw == ""


# ---------------------------------------------------------------- send + retry behaviour
def test_call_roundtrip_anthropic_stream():
    c = ScriptedClient([anthropic_raw("hi")])
    r = ad("anthropic", c).call(M["B"], "prompt", 100)
    assert r.parsed.text == "hi" and c.calls == 1 and "messages" not in r.request_params
    assert c.last_kwargs["messages"][0]["content"] == "prompt"


def test_retries_429_and_5xx_then_succeeds_and_counts_attempts():
    c = ScriptedClient([429, 503, openai_raw("ok")])
    r = ad("openai", c).call(M["A"], "p", 100)
    assert r.parsed.text == "ok" and c.calls == 3 and r.attempts == 3


def test_does_not_retry_client_errors():
    c = ScriptedClient([400, openai_raw("ok")])
    with pytest.raises(CallFailed):
        ad("openai", c).call(M["A"], "p", 100)
    assert c.calls == 1


def test_retries_are_bounded():
    c = ScriptedClient([500] * 10)
    with pytest.raises(CallFailed):
        ad("deepseek", c).call(M["C"], "p", 100)
    assert c.calls == 5


def test_completed_answer_is_never_retried_even_if_truncated():
    c = ScriptedClient([chat_raw("cut", finish="length"), chat_raw("second")])
    r = ad("deepseek", c).call(M["C"], "p", 100)
    assert r.parsed.stop_reason_raw == "length" and c.calls == 1


def test_is_retryable():
    class E(Exception):
        status_code = 502
    assert is_retryable(E()) and not is_retryable(ValueError())
