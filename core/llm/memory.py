"""
对话记忆管理抽象层

设计目标：
1. 现在使用简单的list存储
2. 后期可以无缝替换成LangChain的Memory
3. 业务代码不需要修改
"""

from typing import List, Dict, Any, Optional
from abc import ABC, abstractmethod


class BaseConversationMemory(ABC):
    """对话记忆基类（定义接口）"""

    @abstractmethod
    def add_message(self, role: str, content: str):
        """添加消息"""
        pass

    @abstractmethod
    def get_messages(self) -> List[Dict[str, str]]:
        """获取所有消息"""
        pass

    @abstractmethod
    def clear(self):
        """清空记忆"""
        pass

    @abstractmethod
    def get_summary(self) -> str:
        """获取对话摘要"""
        pass


class SimpleConversationMemory(BaseConversationMemory):
    """简单实现（当前使用）"""

    def __init__(self, max_messages: int = 50):
        """
        初始化

        Args:
            max_messages: 最大消息数量，超过则自动截断
        """
        self.messages: List[Dict[str, str]] = []
        self.max_messages = max_messages

    def add_message(self, role: str, content: str):
        """添加消息"""
        self.messages.append({
            "role": role,
            "content": content
        })

        # 超过最大数量，保留最近的消息
        if len(self.messages) > self.max_messages:
            # 保留系统消息和最近的消息
            system_msgs = [m for m in self.messages if m["role"] == "system"]
            recent_msgs = [m for m in self.messages if m["role"] != "system"][-self.max_messages:]
            self.messages = system_msgs + recent_msgs

    def get_messages(self) -> List[Dict[str, str]]:
        """获取所有消息"""
        return self.messages.copy()

    def clear(self):
        """清空记忆"""
        self.messages = []

    def get_summary(self) -> str:
        """获取对话摘要（简单实现）"""
        if not self.messages:
            return "无对话历史"

        return f"共 {len(self.messages)} 条消息"


class LangChainConversationMemory(BaseConversationMemory):
    """
    LangChain实现（后期使用）

    TODO: 后期实现
    现在只是占位，展示如何集成
    """

    def __init__(self, memory_type: str = "buffer"):
        """
        初始化LangChain Memory

        使用方式：
        from langchain.memory import ConversationBufferMemory
        self.memory = ConversationBufferMemory()

        或使用更高级的：
        from langchain.memory import ConversationSummaryMemory
        from langchain_openai import ChatOpenAI
        self.memory = ConversationSummaryMemory(llm=ChatOpenAI())
        """
        raise NotImplementedError("LangChain集成待实现")

        # 后期实现示例：
        # if memory_type == "buffer":
        #     from langchain.memory import ConversationBufferMemory
        #     self.memory = ConversationBufferMemory()
        # elif memory_type == "summary":
        #     from langchain.memory import ConversationSummaryMemory
        #     from langchain_openai import ChatOpenAI
        #     self.memory = ConversationSummaryMemory(llm=ChatOpenAI())
        # elif memory_type == "window":
        #     from langchain.memory import ConversationBufferWindowMemory
        #     self.memory = ConversationBufferWindowMemory(k=10)

    def add_message(self, role: str, content: str):
        """
        后期实现示例：
        if role == "user":
            self.memory.chat_memory.add_user_message(content)
        elif role == "assistant":
            self.memory.chat_memory.add_ai_message(content)
        """
        pass

    def get_messages(self) -> List[Dict[str, str]]:
        """
        后期实现示例：
        messages = []
        for msg in self.memory.chat_memory.messages:
            messages.append({
                "role": "user" if msg.type == "human" else "assistant",
                "content": msg.content
            })
        return messages
        """
        pass

    def clear(self):
        """
        后期实现示例：
        self.memory.clear()
        """
        pass

    def get_summary(self) -> str:
        """
        后期实现示例（如果使用ConversationSummaryMemory）：
        return self.memory.buffer
        """
        pass


# 工厂函数
def create_conversation_memory(
    provider: str = "simple",
    **kwargs
) -> BaseConversationMemory:
    """
    创建对话记忆（工厂模式）

    Args:
        provider: 提供商 "simple" | "langchain"
        **kwargs: 记忆参数

    Returns:
        记忆实例
    """
    if provider == "simple":
        return SimpleConversationMemory(**kwargs)
    elif provider == "langchain":
        return LangChainConversationMemory(**kwargs)
    else:
        raise ValueError(f"不支持的provider: {provider}")


# 便捷导出
ConversationMemory = create_conversation_memory
