import os
from typing import Any, Dict, Optional

from dotenv import load_dotenv

from hello_agents import HelloAgentsLLM

load_dotenv()


class LLM(HelloAgentsLLM):
    """统一 LLM 入口：表里配置过的供应商走自定义逻辑，其余交给父类"""

    # 统一管理自定义模型供应商；新增供应商只需在这里加一段
    PROVIDERS: Dict[str, Dict[str, Any]] = {
        "modelscope": {
            "api_key_envs": ("MODELSCOPE_API_KEY",),
            "base_url": "https://api-inference.modelscope.cn/v1/",
            "default_model": "Qwen/Qwen2.5-VL-72B-Instruct",
            "temperature": 0.7,
            "auto_detect": False,  # 保持原行为：只有显式指定才走这里
        },
        "kimi": {
            "api_key_envs": ("KIMI_API_KEY", "MOONSHOT_API_KEY"),
            "base_url": "https://api.moonshot.cn/v1",
            "default_model": "kimi-k2.5",
            "temperature": 1.0,
            "auto_detect": True,  # 检测到 key 就自动接管
        },
    }

    def __init__(
        self,
        model: Optional[str] = None,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        provider: Optional[str] = "auto",
        **kwargs
    ):
        provider = (provider or "auto").lower().strip()
        target = self._detect_provider(provider)

        # 非自定义供应商：完全使用父类逻辑
        if target is None:
            super().__init__(
                model=model,
                api_key=api_key,
                base_url=base_url,
                provider=None if provider == "auto" else provider,
                **kwargs
            )
            return

        config = self.PROVIDERS[target]

        # 参数优先，环境变量兜底
        api_key = api_key or self._first_env(config["api_key_envs"])
        if not api_key:
            raise ValueError(
                f"{target} API Key 未配置，请设置环境变量 "
                + " 或 ".join(config["api_key_envs"])
            )

        base_url = base_url or config["base_url"]
        model = model or os.getenv(f"{target.upper()}_MODEL_ID") or config["default_model"]
        kwargs.setdefault("temperature", config["temperature"])

        # 构造统一交给父类，保证 _adapter 等内部状态完整
        # 不传 provider：让适配器按 base_url 自动选择 OpenAI 兼容协议
        super().__init__(model=model, api_key=api_key, base_url=base_url, **kwargs)
        self.provider = target

        print(f"LLM 初始化成功 | Provider: {self.provider} | Model: {self.model}")

    def _detect_provider(self, provider: str) -> Optional[str]:
        """显式指定的优先；否则只让 auto_detect 的供应商参与自动检测"""
        if provider in self.PROVIDERS:
            return provider
        if provider == "auto":
            for name, config in self.PROVIDERS.items():
                if config.get("auto_detect") and self._first_env(config["api_key_envs"]):
                    return name
        return None

    @staticmethod
    def _first_env(env_names) -> Optional[str]:
        """按顺序返回第一个已设置的环境变量值"""
        for env in env_names:
            value = os.getenv(env)
            if value:
                return value
        return None
