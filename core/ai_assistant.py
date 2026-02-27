"""
AI助手 - 自然语言交互
"""

import json
import os
from typing import Optional, Callable, Dict, Any

from openai import OpenAI


class AIAssistant:
    """AI助手 - 处理自然语言命令"""

    def __init__(self, config: dict):
        """
        初始化AI助手

        Args:
            config: AI配置
        """
        self.config = config
        self.provider = config.get('provider', 'deepseek')

        # 初始化LLM客户端
        self._init_llm_client()

        # 注册可用的工具
        self.tools = {}
        self.tools_schema = []

    def _init_llm_client(self):
        """初始化LLM客户端"""
        if self.provider == 'deepseek':
            api_key = os.getenv(self.config['deepseek']['api_key_env'])
            if not api_key:
                raise ValueError(f"请设置环境变量: {self.config['deepseek']['api_key_env']}")

            self.client = OpenAI(
                api_key=api_key,
                base_url=self.config['deepseek']['base_url']
            )
            self.model = self.config['deepseek']['model']

        elif self.provider == 'openai':
            api_key = os.getenv(self.config['openai']['api_key_env'])
            if not api_key:
                raise ValueError(f"请设置环境变量: {self.config['openai']['api_key_env']}")

            self.client = OpenAI(api_key=api_key)
            self.model = self.config['openai']['model']

        else:
            raise ValueError(f"不支持的LLM提供商: {self.provider}")

    def register_tool(self, name: str, func: Callable, schema: dict):
        """
        注册工具

        Args:
            name: 工具名称
            func: 工具函数
            schema: 工具schema（OpenAI Function格式）
        """
        self.tools[name] = func
        self.tools_schema.append({
            "type": "function",
            "function": schema
        })

    def chat(self, user_input: str, context: Optional[Dict[str, Any]] = None) -> str:
        """
        处理用户输入

        Args:
            user_input: 用户输入
            context: 上下文信息

        Returns:
            AI回复
        """
        # 构建系统提示
        system_prompt = self._build_system_prompt()

        # 构建消息
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_input}
        ]

        # 如果有上下文，添加到消息中
        if context:
            messages.insert(1, {
                "role": "system",
                "content": f"当前上下文信息:\n{json.dumps(context, ensure_ascii=False, indent=2)}"
            })

        # 调用LLM
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            tools=self.tools_schema if self.tools_schema else None,
            tool_choice="auto" if self.tools_schema else None,
            temperature=self.config.get(self.provider, {}).get('temperature', 0.3)
        )

        message = response.choices[0].message

        # 如果LLM要调用工具
        if message.tool_calls:
            return self._handle_tool_calls(message, messages)
        else:
            return message.content

    def _build_system_prompt(self) -> str:
        """构建系统提示"""
        return """你是一个量化研究助手，帮助用户管理期货数据、因子测试和策略回测。

你的职责：
1. 理解用户的自然语言需求
2. 调用相应的工具完成任务
3. 用简洁、专业的语言回复用户

可用的数据品种：
- RB (螺纹钢), HC (热轧卷板), I (铁矿石)
- J (焦炭), JM (焦煤), FG (玻璃)
- MA (甲醇), TA (PTA), ZC (动力煤)
等共80+品种

可用的数据频率：
- 1d (日线)
- 60m, 30m, 15m, 5m, 1m (分钟线)

注意事项：
- 日期格式使用 YYYYMMDD，如 20200101
- 品种代码使用大写，如 RB, HC, I
- 默认进行增量更新，除非用户明确要求全量更新
"""

    def _handle_tool_calls(self, message, messages: list) -> str:
        """处理工具调用"""
        results = []

        for tool_call in message.tool_calls:
            tool_name = tool_call.function.name
            tool_args = json.loads(tool_call.function.arguments)

            print(f"\n🔧 调用工具: {tool_name}")
            print(f"   参数: {json.dumps(tool_args, ensure_ascii=False)}\n")

            # 执行工具
            if tool_name in self.tools:
                try:
                    result = self.tools[tool_name](**tool_args)
                    result_str = str(result)
                except Exception as e:
                    result_str = f"错误: {e}"

                results.append({
                    "tool_call_id": tool_call.id,
                    "role": "tool",
                    "name": tool_name,
                    "content": result_str
                })
            else:
                results.append({
                    "tool_call_id": tool_call.id,
                    "role": "tool",
                    "name": tool_name,
                    "content": f"错误: 工具 {tool_name} 不存在"
                })

        # 将工具结果加入消息历史
        messages.append(message)
        messages.extend(results)

        # 让LLM生成最终回复
        final_response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=self.config.get(self.provider, {}).get('temperature', 0.3)
        )

        return final_response.choices[0].message.content
