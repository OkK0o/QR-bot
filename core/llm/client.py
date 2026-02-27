"""
LLM客户端抽象层

设计目标：
1. 现在使用OpenAI SDK直接调用
2. 后期可以无缝替换成LangChain
3. 业务代码不需要修改
"""

import os
from typing import List, Dict, Any, Optional
from abc import ABC, abstractmethod


class BaseLLMClient(ABC):
    """LLM客户端基类（定义接口）"""

    @abstractmethod
    def chat(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict]] = None,
        temperature: float = 0.3,
        **kwargs
    ) -> Dict[str, Any]:
        """
        聊天接口

        Args:
            messages: 消息列表 [{"role": "user", "content": "..."}]
            tools: 工具列表（OpenAI Function Calling格式）
            temperature: 温度
            **kwargs: 其他参数

        Returns:
            {"content": "回复内容", "tool_calls": [...]}
        """
        pass

    @abstractmethod
    def generate(self, prompt: str, temperature: float = 0.3, **kwargs) -> str:
        """
        简单生成接口

        Args:
            prompt: 提示词
            temperature: 温度
            **kwargs: 其他参数

        Returns:
            生成的文本
        """
        pass


class OpenAILLMClient(BaseLLMClient):
    """OpenAI SDK实现（当前使用）"""

    def __init__(self, api_key: str = None, base_url: str = None, model: str = "gpt-4"):
        """
        初始化OpenAI客户端

        Args:
            api_key: API密钥
            base_url: API地址（用于Deepseek等兼容API）
            model: 模型名称
        """
        from openai import OpenAI

        self.client = OpenAI(
            api_key=api_key or os.getenv("OPENAI_API_KEY"),
            base_url=base_url
        )
        self.model = model

    def chat(
        self,
        messages: List[Dict[str, str]],
        tools: Optional[List[Dict]] = None,
        temperature: float = 0.3,
        **kwargs
    ) -> Dict[str, Any]:
        """使用OpenAI SDK实现"""
        params = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            **kwargs
        }

        if tools:
            params["tools"] = tools
            params["tool_choice"] = "auto"

        response = self.client.chat.completions.create(**params)
        message = response.choices[0].message

        result = {
            "content": message.content,
            "tool_calls": []
        }

        if message.tool_calls:
            result["tool_calls"] = [
                {
                    "id": tc.id,
                    "name": tc.function.name,
                    "arguments": tc.function.arguments
                }
                for tc in message.tool_calls
            ]

        return result

    def generate(self, prompt: str, temperature: float = 0.3, **kwargs) -> str:
        """简单生成"""
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature,
            **kwargs
        )
        return response.choices[0].message.content


class LangChainLLMClient(BaseLLMClient):
    """
    LangChain实现（后期使用）

    TODO: 后期实现
    现在只是占位，展示如何集成
    """

    def __init__(self, model: str = "gpt-4"):
        """
        初始化LangChain客户端

        使用方式：
        from langchain_openai import ChatOpenAI
        self.llm = ChatOpenAI(model=model)
        """
        raise NotImplementedError("LangChain集成待实现")

        # 后期实现示例：
        # from langchain_openai import ChatOpenAI
        # from langchain.agents import AgentExecutor, create_openai_tools_agent
        # self.llm = ChatOpenAI(model=model)

    def chat(self, messages, tools=None, temperature=0.3, **kwargs):
        """
        后期实现示例：
        from langchain.schema import HumanMessage, AIMessage, SystemMessage

        lc_messages = []
        for msg in messages:
            if msg["role"] == "user":
                lc_messages.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                lc_messages.append(AIMessage(content=msg["content"]))
            elif msg["role"] == "system":
                lc_messages.append(SystemMessage(content=msg["content"]))

        response = self.llm.invoke(lc_messages, temperature=temperature)
        return {"content": response.content, "tool_calls": []}
        """
        pass

    def generate(self, prompt, temperature=0.3, **kwargs):
        """
        后期实现示例：
        response = self.llm.invoke(prompt, temperature=temperature)
        return response.content
        """
        pass


# 工厂函数
def create_llm_client(
    provider: str = "openai",
    **kwargs
) -> BaseLLMClient:
    """
    创建LLM客户端（工厂模式）

    Args:
        provider: 提供商 "openai" | "langchain"
        **kwargs: 客户端参数

    Returns:
        LLM客户端实例
    """
    if provider == "openai":
        return OpenAILLMClient(**kwargs)
    elif provider == "langchain":
        return LangChainLLMClient(**kwargs)
    else:
        raise ValueError(f"不支持的provider: {provider}")


# 便捷导出
LLMClient = create_llm_client
