"""
LLM抽象层 - 支持 OpenAI SDK 和 LangChain
"""

from .client import LLMClient
from .memory import ConversationMemory

# LangChain 相关（延迟导入，避免依赖问题）
def get_langchain_agent():
    from .langchain_client import LangChainAgent
    return LangChainAgent

def create_quant_agent(**kwargs):
    from .langchain_client import create_quant_agent as _create
    return _create(**kwargs)

__all__ = ['LLMClient', 'ConversationMemory', 'get_langchain_agent', 'create_quant_agent']
