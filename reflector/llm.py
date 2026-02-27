"""LLM 客户端模块 - 支持多种模型"""

from typing import Optional

from .config import get_config, LLMConfig


class LLMClient:
    """多模型 LLM 客户端封装"""
    
    def __init__(self, config: Optional[LLMConfig] = None):
        self.config = config or get_config().llm
        self._client = None
    
    @property
    def client(self):
        """懒加载客户端"""
        if self._client is None:
            self._client = self._create_client()
        return self._client
    
    def _create_client(self):
        """根据 provider 创建对应客户端"""
        provider = self.config.provider
        
        if provider == "openai":
            return self._create_openai_client()
        elif provider == "anthropic":
            if self.config.base_url:
                return self._create_openai_compatible_client()
            return self._create_anthropic_client()
        elif provider in ("google", "gemini"):
            # 如果配置了 base_url，通常是这种 OpenAI 兼容的中转代理
            if self.config.base_url:
                return self._create_openai_compatible_client()
            return self._create_google_client()
        elif provider in ("qwen", "deepseek", "mimo", "glm"):
            # Qwen, DeepSeek, and MiMo use OpenAI 兼容接口
            return self._create_openai_compatible_client()
        else:
            raise ValueError(f"不支持的 LLM provider: {provider}")
    
    def _create_openai_client(self):
        """创建 OpenAI 客户端"""
        from openai import OpenAI
        kwargs = {"api_key": self.config.api_key}
        if self.config.base_url:
            kwargs["base_url"] = self.config.base_url
        return OpenAI(**kwargs)
    
    def _create_openai_compatible_client(self):
        """创建 OpenAI 兼容接口客户端（用于 Qwen、DeepSeek）"""
        from openai import OpenAI
        return OpenAI(
            api_key=self.config.api_key,
            base_url=self.config.base_url,
            max_retries=5,
        )
    
    def _create_anthropic_client(self):
        """创建 Anthropic 客户端"""
        from anthropic import Anthropic
        return Anthropic(api_key=self.config.api_key)
    
    def _create_google_client(self):
        """创建 Google Gemini 客户端"""
        import google.generativeai as genai
        genai.configure(api_key=self.config.api_key)
        return genai.GenerativeModel(self.config.model)
    
    def chat(
        self,
        messages: list[dict],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        """发送聊天请求"""
        provider = self.config.provider
        temp = temperature if temperature is not None else self.config.temperature
        tokens = max_tokens or self.config.max_tokens
        
        if provider in ("openai", "qwen", "deepseek", "mimo", "glm") or (
            provider in ("google", "gemini", "anthropic") and self.config.base_url
        ):
            return self._chat_openai(messages, temp, tokens)
        elif provider == "anthropic":
            return self._chat_anthropic(messages, temp, tokens)
        elif provider in ("google", "gemini"):
            return self._chat_google(messages, temp, tokens)
        else:
            raise ValueError(f"不支持的 provider: {provider}")
    
    def _chat_openai(
        self,
        messages: list[dict],
        temperature: float,
        max_tokens: int,
    ) -> str:
        """OpenAI 风格聊天"""
        try:
            response = self.client.chat.completions.create(
                model=self.config.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            return response.choices[0].message.content or ""
        except Exception as e:
            provider_name = self.config.provider.upper()
            error_msg = f"{provider_name} API Error: {str(e)}"
            if "Token error" in str(e):
                error_msg += "\n提示: 请检查 API Key 额度、模型名称是否正确，或代理服务是否正常。"
            raise Exception(error_msg) from e
    
    def _chat_anthropic(
        self,
        messages: list[dict],
        temperature: float,
        max_tokens: int,
    ) -> str:
        """Anthropic 聊天"""
        # 提取 system 消息
        system_msg = ""
        chat_messages = []
        for msg in messages:
            if msg["role"] == "system":
                system_msg = msg["content"]
            else:
                chat_messages.append(msg)
        
        response = self.client.messages.create(
            model=self.config.model,
            max_tokens=max_tokens,
            system=system_msg,
            messages=chat_messages,
            temperature=temperature,
        )
        return response.content[0].text
    
    def _chat_google(
        self,
        messages: list[dict],
        temperature: float,
        max_tokens: int,
    ) -> str:
        """Google Gemini 聊天"""
        # 转换消息格式
        prompt_parts = []
        for msg in messages:
            role = msg["role"]
            content = msg["content"]
            if role == "system":
                prompt_parts.append(f"Instructions: {content}\n")
            elif role == "user":
                prompt_parts.append(f"User: {content}\n")
            elif role == "assistant":
                prompt_parts.append(f"Assistant: {content}\n")
        
        prompt = "".join(prompt_parts) + "Assistant: "
        
        response = self.client.generate_content(
            prompt,
            generation_config={
                "temperature": temperature,
                "max_output_tokens": max_tokens,
            }
        )
        return response.text
    
    def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        """简化的完成请求"""
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        return self.chat(messages, temperature, max_tokens)


# 全局客户端实例
_llm_client: Optional[LLMClient] = None


def get_llm_client() -> LLMClient:
    """获取全局 LLM 客户端"""
    global _llm_client
    if _llm_client is None:
        _llm_client = LLMClient()
    return _llm_client


def reset_llm_client():
    """重置 LLM 客户端（用于测试或切换 provider）"""
    global _llm_client
    _llm_client = None
