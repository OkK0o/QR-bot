# LangChain集成指南

## 一、为什么现在不用LangChain？

**先做业务，后优化AI层**

当前阶段重点：
1. ✅ 数据管理系统
2. ✅ 因子/策略管理
3. ✅ 回测分析功能
4. ⏸️ AI增强（后期）

**原因**：
- 业务逻辑和AI逻辑分离，架构更清晰
- 先把核心功能做出来，AI是锦上添花
- LangChain有学习曲线，先用简单的方案快速迭代

## 二、如何设计让后期集成变容易？

### 2.1 抽象层设计

**核心思路**：业务代码只依赖接口，不依赖具体实现

```
业务代码 → 抽象接口 → 具体实现（可替换）
```

**已实现的抽象层**：

```python
core/llm/
├── __init__.py
├── client.py           # LLM客户端抽象
│   ├── BaseLLMClient          (接口)
│   ├── OpenAILLMClient        (当前实现)
│   └── LangChainLLMClient     (后期实现，已预留)
│
└── memory.py           # 对话记忆抽象
    ├── BaseConversationMemory (接口)
    ├── SimpleConversationMemory   (当前实现)
    └── LangChainConversationMemory (后期实现，已预留)
```

### 2.2 使用方式（业务代码）

```python
# workflows/factor_generate_workflow.py
from core.llm import LLMClient, ConversationMemory

class FactorGenerateWorkflow:
    def __init__(self):
        # 使用工厂函数创建，后期只需要改配置
        self.llm = LLMClient(provider="openai")  # 或 "langchain"
        self.memory = ConversationMemory(provider="simple")  # 或 "langchain"

    async def generate_code(self, context):
        # 使用统一接口，不依赖具体实现
        response = self.llm.generate(prompt="生成因子代码...")
        return response
```

**优点**：
- ✅ 业务代码不用改
- ✅ 只需要改配置：`provider="langchain"`
- ✅ 可以A/B测试：一部分用OpenAI，一部分用LangChain

## 三、后期集成步骤

### Step 1: 安装LangChain

```bash
pip install langchain langchain-openai langchain-community
```

### Step 2: 实现LangChainLLMClient

```python
# core/llm/client.py

from langchain_openai import ChatOpenAI
from langchain.schema import HumanMessage, AIMessage, SystemMessage

class LangChainLLMClient(BaseLLMClient):
    def __init__(self, model: str = "gpt-4"):
        self.llm = ChatOpenAI(model=model, temperature=0.3)

    def chat(self, messages, tools=None, temperature=0.3, **kwargs):
        # 转换消息格式
        lc_messages = []
        for msg in messages:
            if msg["role"] == "user":
                lc_messages.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                lc_messages.append(AIMessage(content=msg["content"]))
            elif msg["role"] == "system":
                lc_messages.append(SystemMessage(content=msg["content"]))

        # 调用LangChain
        if tools:
            # 使用bind_tools绑定工具
            llm_with_tools = self.llm.bind_tools(tools)
            response = llm_with_tools.invoke(lc_messages)
        else:
            response = self.llm.invoke(lc_messages)

        return {
            "content": response.content,
            "tool_calls": self._extract_tool_calls(response)
        }

    def generate(self, prompt, temperature=0.3, **kwargs):
        response = self.llm.invoke(prompt, temperature=temperature)
        return response.content
```

### Step 3: 实现LangChainConversationMemory

```python
# core/llm/memory.py

from langchain.memory import ConversationBufferMemory, ConversationSummaryMemory

class LangChainConversationMemory(BaseConversationMemory):
    def __init__(self, memory_type: str = "buffer"):
        if memory_type == "buffer":
            self.memory = ConversationBufferMemory()
        elif memory_type == "summary":
            self.memory = ConversationSummaryMemory(llm=ChatOpenAI())

    def add_message(self, role: str, content: str):
        if role == "user":
            self.memory.chat_memory.add_user_message(content)
        elif role == "assistant":
            self.memory.chat_memory.add_ai_message(content)

    def get_messages(self):
        messages = []
        for msg in self.memory.chat_memory.messages:
            messages.append({
                "role": "user" if msg.type == "human" else "assistant",
                "content": msg.content
            })
        return messages

    def clear(self):
        self.memory.clear()

    def get_summary(self):
        if hasattr(self.memory, 'buffer'):
            return self.memory.buffer
        return f"共 {len(self.memory.chat_memory.messages)} 条消息"
```

### Step 4: 更新配置

```yaml
# config.yaml
ai:
  # 切换到LangChain
  llm_provider: "langchain"  # 原来是 "openai"
  memory_provider: "langchain"  # 原来是 "simple"

  langchain:
    model: "gpt-4"
    memory_type: "summary"  # buffer | summary | window
```

### Step 5: 完成！

**业务代码完全不用改**，只需要：
1. 实现2个类（LangChainLLMClient、LangChainConversationMemory）
2. 改配置文件

## 四、LangChain的高级功能（后期可用）

### 4.1 更好的对话记忆

```python
# 自动总结长对话
from langchain.memory import ConversationSummaryMemory

memory = ConversationSummaryMemory(llm=ChatOpenAI())
# 自动将历史对话总结，节省token
```

### 4.2 Agent框架

```python
# 使用LangChain的Agent
from langchain.agents import AgentExecutor, create_openai_tools_agent

agent = create_openai_tools_agent(llm, tools, prompt)
executor = AgentExecutor(agent=agent, tools=tools)

result = executor.invoke({"input": "生成一个动量因子"})
```

### 4.3 RAG（检索增强生成）

```python
# 检索历史因子、策略、文献
from langchain.vectorstores import Chroma
from langchain.embeddings import OpenAIEmbeddings

vectorstore = Chroma(embedding_function=OpenAIEmbeddings())
# 将历史因子、策略存入向量库
# 生成新因子时，检索相似的历史因子作为参考
```

### 4.4 Chain编排

```python
# 复杂的多步骤流程
from langchain.chains import SequentialChain

chain = SequentialChain(
    chains=[
        parse_idea_chain,
        generate_code_chain,
        validate_code_chain
    ]
)

result = chain.invoke({"idea": "20日动量因子"})
```

## 五、集成时间点建议

### 阶段1（现在）- 不用LangChain ✅
**目标**：快速迭代，实现核心功能
- 数据管理
- 因子生成
- 策略回测
- 基础AI分析

### 阶段2（功能完善后）- 集成LangChain
**触发条件**：遇到以下需求
- ✅ 对话历史太长，需要自动总结
- ✅ 需要更复杂的Agent逻辑（多步推理、工具链）
- ✅ 需要RAG（检索历史因子、策略）
- ✅ 需要多Agent协作

**集成时间**：1-2天
- 实现2个类（200行代码）
- 测试和调试
- 文档更新

## 六、两种方案对比

| 维度 | 当前方案（纯Python） | LangChain方案 |
|------|---------------------|--------------|
| **学习曲线** | 低，代码简单易懂 | 中等，需要学习LangChain概念 |
| **开发速度** | 快，直接调用API | 中等，需要理解框架 |
| **功能丰富度** | 基础功能足够 | 高级功能丰富（RAG、多Agent等） |
| **依赖复杂度** | 低，只依赖openai | 中等，多个依赖包 |
| **灵活性** | 高，完全可控 | 中等，受框架限制 |
| **后期扩展** | 需要自己实现高级功能 | 高级功能开箱即用 |

## 七、总结

**现在的设计已经为LangChain预留了接口**：

✅ 抽象层清晰（BaseLLMClient、BaseConversationMemory）
✅ 业务代码不依赖具体实现
✅ 工厂模式支持配置切换
✅ 后期集成只需实现2个类（1-2天工作量）

**建议**：
1. 先用现在的方案把核心功能做出来
2. 等真正需要高级功能时再集成LangChain
3. 集成成本低，随时可以切换

---

**结论：后期集成LangChain非常方便！** 🎉
