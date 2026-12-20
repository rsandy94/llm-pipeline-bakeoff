"""Qwen Cloud (Singapore) adapter, OpenAI-compatible mode, used only for the neutral Qwen judge.

Checked 2026-12-19 (alibabacloud.com/help/en/model-studio/qwen3-7-plus):
  - Model: qwen3.7-plus-2026-05-26 (pinned snapshot of qwen3.7-plus). The page does NOT state the thinking default
    or an off switch. We send enable_thinking=false via extra_body (documented for older Qwen3 hybrid models).
    CONFIRM IN THE PILOT: no reasoning content / reasoning tokens may come back.
  - Base URL: https://ap-southeast-1.maas.qwencloudapi.com/compatible-mode/v1 (the /apps/anthropic URL is not used).
    Put the full URL in env var DASHSCOPE_BASE_URL. Keys are region-bound.
  - finish_reason documented values: stop, length.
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
