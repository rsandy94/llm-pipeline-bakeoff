from .anthropic_adapter import AnthropicAdapter
from .deepseek_adapter import DeepSeekAdapter
from .openai_adapter import OpenAIAdapter
from .qwen_adapter import QwenAdapter

ADAPTERS = {"openai": OpenAIAdapter, "anthropic": AnthropicAdapter, "deepseek": DeepSeekAdapter, "qwen": QwenAdapter}


def get_adapter(vendor: str, cfg: dict, **kw):
    return ADAPTERS[vendor](cfg["vendors"][vendor], **kw)
