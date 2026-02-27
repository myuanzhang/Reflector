"""配置管理模块"""

import os
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional, Literal

from dotenv import load_dotenv


LLMProvider = Literal["openai", "anthropic", "google", "gemini", "qwen", "deepseek", "mimo", "glm"]


@dataclass
class LLMConfig:
    """LLM 配置"""
    provider: LLMProvider = "openai"
    api_key: str = ""
    model: str = "gpt-4-turbo"
    base_url: Optional[str] = None
    temperature: float = 0.7
    max_tokens: int = 4096


@dataclass
class StorageConfig:
    """存储配置"""
    base_path: Path = field(default_factory=lambda: Path.home() / "Documents" / "02-Project" / "Reflector" / "articles")
    
    def __post_init__(self):
        if isinstance(self.base_path, str):
            self.base_path = Path(self.base_path)


@dataclass
class Config:
    """全局配置"""
    llm: LLMConfig = field(default_factory=LLMConfig)
    storage: StorageConfig = field(default_factory=StorageConfig)
    jina_api_key: Optional[str] = None
    
    @classmethod
    def load(cls, env_file: Optional[str] = None) -> "Config":
        """从环境变量加载配置"""
        # 加载 .env 文件
        if env_file:
            load_dotenv(env_file)
        else:
            # 尝试从当前目录和项目根目录加载
            load_dotenv()
            project_root = Path(__file__).parent.parent
            load_dotenv(project_root / ".env")
        
        # 确定 LLM provider
        provider = os.getenv("LLM_PROVIDER", "openai").lower()
        
        # 根据 provider 加载对应配置
        llm_config = cls._load_llm_config(provider)
        
        # 存储配置
        storage_path = os.getenv("REFLECTOR_STORAGE_PATH")
        if storage_path:
            storage_config = StorageConfig(base_path=Path(storage_path))
        else:
            storage_config = StorageConfig()
        
        jina_key = os.getenv("JINA_API_KEY")
        
        return cls(llm=llm_config, storage=storage_config, jina_api_key=jina_key)
    
    @classmethod
    def _load_llm_config(cls, provider: str) -> LLMConfig:
        """根据 provider 加载 LLM 配置"""
        provider_configs = {
            "openai": {
                "api_key_env": "OPENAI_API_KEY",
                "model_env": "OPENAI_MODEL",
                "base_url_env": "OPENAI_BASE_URL",
                "default_model": "gpt-4-turbo",
            },
            "anthropic": {
                "api_key_env": "ANTHROPIC_API_KEY",
                "model_env": "ANTHROPIC_MODEL",
                "base_url_env": "ANTHROPIC_BASE_URL",
                "default_model": "claude-3-5-sonnet-20241022",
            },
            "google": {
                "api_key_env": "GOOGLE_API_KEY",
                "model_env": "GOOGLE_MODEL",
                "base_url_env": "GOOGLE_BASE_URL",
                "default_model": "gemini-1.5-pro",
            },
            "qwen": {
                "api_key_env": "QWEN_API_KEY",
                "model_env": "QWEN_MODEL",
                "base_url_env": "QWEN_BASE_URL",
                "default_model": "qwen-plus",
                "default_base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
            },
            "deepseek": {
                "api_key_env": "DEEPSEEK_API_KEY",
                "model_env": "DEEPSEEK_MODEL",
                "base_url_env": "DEEPSEEK_BASE_URL",
                "default_model": "deepseek-chat",
                "default_base_url": "https://api.deepseek.com",
            },
            "mimo": {
                "api_key_env": "MIMO_API_KEY",
                "model_env": "MIMO_MODEL_NAME",
                "base_url_env": "MIMO_BASE_URL",
                "default_model": "mimo-v2-flash",
                "default_base_url": "https://api.xiaomimimo.com",
            },
            "glm": {
                "api_key_env": "GLM_API_KEY",
                "model_env": "GLM_MODEL",
                "base_url_env": "GLM_BASE_URL",
                "default_model": "glm-4",
                "default_base_url": "https://open.bigmodel.cn/api/paas/v4/",
            },
            "gemini": {
                "api_key_env": "GOOGLE_API_KEY",
                "model_env": "GOOGLE_MODEL",
                "base_url_env": "GOOGLE_BASE_URL",
                "default_model": "gemini-1.5-pro",
            },
        }
        
        if provider not in provider_configs:
            raise ValueError(f"不支持的 LLM provider: {provider}，支持: {list(provider_configs.keys())}")
        
        cfg = provider_configs[provider]
        
        api_key = os.getenv(cfg["api_key_env"], "")
        model = os.getenv(cfg["model_env"], cfg["default_model"])
        
        base_url = None
        if cfg.get("base_url_env"):
            base_url = os.getenv(cfg["base_url_env"]) or cfg.get("default_base_url")
        elif cfg.get("default_base_url"):
            base_url = cfg["default_base_url"]
        
        return LLMConfig(
            provider=provider,
            api_key=api_key,
            model=model,
            base_url=base_url,
            temperature=float(os.getenv("LLM_TEMPERATURE", "0.7")),
            max_tokens=int(os.getenv("LLM_MAX_TOKENS", "4096")),
        )
    
    def validate(self) -> list[str]:
        """验证配置，返回错误信息列表"""
        errors = []
        if not self.llm.api_key:
            provider_key_map = {
                "openai": "OPENAI_API_KEY",
                "anthropic": "ANTHROPIC_API_KEY",
                "google": "GOOGLE_API_KEY",
                "qwen": "QWEN_API_KEY",
                "deepseek": "DEEPSEEK_API_KEY",
                "glm": "GLM_API_KEY",
            }
            key_name = provider_key_map.get(self.llm.provider, f"{self.llm.provider.upper()}_API_KEY")
            errors.append(f"{key_name} 未配置")
        return errors


# 全局配置实例
_config: Optional[Config] = None


def get_config() -> Config:
    """获取全局配置"""
    global _config
    if _config is None:
        _config = Config.load()
    return _config


def reset_config():
    """重置配置（用于测试）"""
    global _config
    _config = None
