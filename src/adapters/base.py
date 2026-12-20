"""Adapter interface. One adapter per vendor, using that vendor's own SDK / documented endpoint.

Contract
  build_request(mcfg, prompt, max_tokens) -> dict   pure; the exact request the SDK will send
  send(req) -> dict                                 SDK call, returns the FULL raw response as a JSON-able dict
  parse(raw) -> Parsed                              pure; pulls text/usage/raw stop reason out of the raw dict
  call(...) -> RawResult                            build + send (with retries) + parse + timing

Rules: log raw, never normalise here (see normalize.py). Retry ONLY transport errors and 429/5xx, with
backoff. A completed model answer is never retried. Keys come from the environment only.
"""
import os
import time
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone


class CallFailed(Exception):
    """A call failed permanently (4xx other than 429, or retries exhausted). Carries the last error text."""


class MissingKey(Exception):
    pass


@dataclass
class Parsed:
    text: str
    usage: dict            # input_tokens, output_tokens, reasoning_tokens (None if not reported), cached_input_tokens
    stop_reason_raw: str
    model_returned: str
    extra: dict = field(default_factory=dict)   # vendor quirks visible in the log (e.g. reasoning_chars, refusal_text)


@dataclass
class RawResult:
    vendor: str
    request_params: dict    # everything sent except the prompt text (prompt is identified by hash in the job)
    raw: dict
    parsed: Parsed
    latency_s: float
    timestamp: str
    attempts: int = 1

    def to_json(self):
        d = asdict(self)
        return d


def is_retryable(exc) -> bool:
    code = getattr(exc, "status_code", None)
    if code is not None:
        return code == 429 or 500 <= code <= 599
    return type(exc).__name__ in {"APIConnectionError", "APITimeoutError", "ConnectionError", "Timeout",
                                  "ReadTimeout", "ConnectTimeout", "RemoteProtocolError", "ReadError"}


def require_env(var: str) -> str:
    v = os.environ.get(var)
    if not v:
        raise MissingKey(f"environment variable {var} is not set")
    return v


class Adapter:
    vendor = ""
    max_attempts = 5
    base_delay = 2.0

    def __init__(self, vendor_cfg: dict, client=None, sleep=time.sleep):
        self.vendor_cfg = vendor_cfg
        self._client = client
        self._sleep = sleep

    # ---- to implement
    def make_client(self):
        raise NotImplementedError

    def build_request(self, mcfg: dict, prompt: str, max_tokens: int) -> dict:
        raise NotImplementedError

    def send(self, req: dict) -> dict:
        raise NotImplementedError

    def parse(self, raw: dict) -> Parsed:
        raise NotImplementedError

    def request_params(self, req: dict) -> dict:
        """The request minus prompt text, for the log."""
        raise NotImplementedError

    # ---- shared
    @property
    def client(self):
        if self._client is None:
            self._client = self.make_client()
        return self._client

    def call(self, mcfg: dict, prompt: str, max_tokens: int) -> RawResult:
        req = self.build_request(mcfg, prompt, max_tokens)
        _ = self.client          # create the client up front: a missing key must abort the run, not become a failed call
        last = None
        for attempt in range(1, self.max_attempts + 1):
            t0 = time.time()
            try:
                raw = self.send(req)
            except Exception as e:  # noqa: BLE001 - vendor SDKs raise many types
                last = e
                if is_retryable(e) and attempt < self.max_attempts:
                    self._sleep(self.base_delay * (2 ** (attempt - 1)))
                    continue
                raise CallFailed(f"{self.vendor}: {type(e).__name__}: {str(e)[:500]}") from e
            return RawResult(vendor=self.vendor, request_params=self.request_params(req), raw=raw,
                             parsed=self.parse(raw), latency_s=round(time.time() - t0, 3),
                             timestamp=datetime.now(timezone.utc).isoformat(), attempts=attempt)
        raise CallFailed(f"{self.vendor}: retries exhausted: {last}")
