"""Alibaba Model Studio (international) adapter, OpenAI-compatible mode, used only for the neutral Qwen judge.

Verified 2026-12-19 (alibabacloud.com/help/en/model-studio: qwen-plus, deep-thinking, model-pricing):
  - Model: qwen-plus-2025-12-01 (what `qwen-plus` currently equals). Hybrid model; thinking NOT enabled by default.
  - We still send enable_thinking=false explicitly via extra_body (docs: "pass it through extra_body" in Python).
    The `false` form is inferred from the documented `true` example: CONFIRM IN THE PILOT (look for reasoning tokens).
  - Base URL: new accounts use a workspace host, https://<WorkspaceId>.ap-southeast-1.maas.aliyuncs.com/compatible-mode/v1
    (legacy https://dashscope-intl.aliyuncs.com/compatible-mode/v1). Put the full URL in env var DASHSCOPE_BASE_URL.
    Keys are region-bound: an international key against another region's host gives 401.
  - max output 32768 tokens; finish_reason documented values: stop, length.
"""
import os

from .base import MissingKey
from .deepseek_adapter import ChatCompatAdapter


class QwenAdapter(ChatCompatAdapter):
    vendor = "qwen"

    def base_url(self):
        url = os.environ.get(self.vendor_cfg["base_url_env"])
        if not url:
            raise MissingKey(f"environment variable {self.vendor_cfg['base_url_env']} is not set "
                             "(full OpenAI-compatible URL ending in /compatible-mode/v1)")
        return url

    def extra_body(self, mcfg):
        return {"enable_thinking": bool(mcfg.get("enable_thinking", False))}
