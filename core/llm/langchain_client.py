"""
LangChain 集成

将 Skills 暴露为 LangChain Tools，支持 Agent 自动调用
"""

import os
import json
from typing import List, Dict, Any, Optional


class LangChainAgent:
    """
    基于 LangChain 的量化研究 Agent

    使用示例:
        from core.llm.langchain_client import LangChainAgent

        agent = LangChainAgent(
            model="deepseek-chat",
            api_key="sk-xxx",
            base_url="https://api.deepseek.com"
        )

        result = agent.run("创建一个20日动量因子并回测")
    """

    def __init__(
        self,
        skills: Dict[str, Any] = None,
        model: str = "deepseek-chat",
        api_key: str = None,
        base_url: str = "https://api.deepseek.com",
        temperature: float = 0.3,
        verbose: bool = True
    ):
        self.skills = skills or {}
        self.model = model
        self.temperature = temperature
        self.verbose = verbose
        self.api_key = api_key
        self.base_url = base_url

        # 延迟初始化
        self._llm = None
        self._tools = None
        self._messages = []  # 对话历史

    def _init_llm(self):
        """初始化 LLM"""
        if self._llm is not None:
            return

        from langchain_openai import ChatOpenAI

        self._llm = ChatOpenAI(
            model=self.model,
            api_key=self.api_key,
            base_url=self.base_url,
            temperature=self.temperature
        )

    def _init_tools(self):
        """初始化 Tools"""
        if self._tools is not None:
            return

        from langchain_core.tools import tool

        self._tools = []
        self._tool_funcs = {}

        # 从 Skills 创建 Tools
        for skill_name, skill in self.skills.items():
            if not hasattr(skill, 'commands'):
                continue

            for cmd_name, cmd_info in skill.commands.items():
                tool_name = f"{skill_name}_{cmd_name}"
                description = f"[{skill_name}] {cmd_info.get('description', cmd_name)}"
                func = cmd_info['func']

                # 保存函数引用
                self._tool_funcs[tool_name] = func

                # 创建工具 schema
                self._tools.append({
                    "type": "function",
                    "function": {
                        "name": tool_name,
                        "description": description,
                        "parameters": cmd_info.get('args_schema', {"type": "object", "properties": {}})
                    }
                })

        # 添加实用工具
        self._add_utility_tools()

    def _add_utility_tools(self):
        """添加实用工具"""
        import tools as t

        # 列出品种池
        def list_universes():
            universes = t.universe.list()
            result = []
            for name, info in universes.get('preset', {}).items():
                result.append(f"{name}: {info['description']} - {info['symbols']}")
            return "\n".join(result)

        self._tool_funcs["list_universes"] = list_universes
        self._tools.append({
            "type": "function",
            "function": {
                "name": "list_universes",
                "description": "列出所有可用的品种池",
                "parameters": {"type": "object", "properties": {}}
            }
        })

        # 列出因子
        def list_factors():
            factors = t.workspace.list('factor')
            if not factors:
                return "暂无因子"
            return "\n".join([f"- {f['name']}: {f.get('description', '')}" for f in factors])

        self._tool_funcs["list_factors"] = list_factors
        self._tools.append({
            "type": "function",
            "function": {
                "name": "list_factors",
                "description": "列出所有已创建的因子",
                "parameters": {"type": "object", "properties": {}}
            }
        })

        # 列出回测
        def list_backtests():
            backtests = t.workspace.list('backtest')
            if not backtests:
                return "暂无回测记录"
            return "\n".join([f"- {b['name']}" for b in backtests[:10]])

        self._tool_funcs["list_backtests"] = list_backtests
        self._tools.append({
            "type": "function",
            "function": {
                "name": "list_backtests",
                "description": "列出所有回测记录",
                "parameters": {"type": "object", "properties": {}}
            }
        })

    def _get_system_prompt(self) -> str:
        """系统提示"""
        return """你是一个专业的量化研究助手，帮助用户进行期货因子研究和回测分析。

你的能力：
1. 创建和管理因子（动量、波动率、均线等）
2. 运行因子回测，分析 IC、分组收益、多空组合
3. 生成可视化图表
4. 管理品种池（黑色系、能源化工、农产品等）
5. 创建自定义预测目标 (target)

可用品种池：
- black: 黑色系 (RB, HC, I, J, JM, SF, SM, SS)
- energy: 能源化工
- agriculture: 农产品
- nonferrous: 有色金属
- precious: 贵金属

预定义 Targets：
- return_1d_open: 1日开盘价收益率 (默认)
- return_5d_open: 5日开盘价收益率
- return_1d_close: 1日收盘价收益率
- direction_1d: 1日涨跌方向
- volatility_5d: 5日未来波动率

创建自定义 Target：
当用户描述想要预测的目标时，使用 backtest_create_target 生成计算代码。

代码模板：
```python
def calc(data):
    # data: 原始数据 DataFrame (MultiIndex columns: (symbol, field))
    # 返回: DataFrame (index=date, columns=symbols)

    # 可用工具:
    # - tools.data.get_field(data, 'closew') -> 提取字段
    # - tools.data.get_returns(data, 'openw', periods=1, forward=True) -> 收益率

    # 示例: 未来5日收益率
    return tools.data.get_returns(data, 'openw', periods=5, forward=True)
```

常用字段：
- openw, closew, highw, loww: 后复权价格 (推荐用于收益计算)
- open, close, high, low: 原始价格
- volume99, open_interest99: 成交量/持仓量

工作流程：
1. 理解用户需求
2. **只做用户要求的事情，不要额外添加步骤**
3. 完成后立即返回结果

重要原则：
- **精准执行**: 用户要IC就只算IC，不要自动做回测或绘图
- **简洁回复**: 完成任务后直接返回结果，不要继续调用更多工具
- **避免重复**: 如果因子已存在，直接使用，不要删除重建
- ICIR > 0.5 表示因子有一定预测能力
- 收益率计算: (smooth_price[t+1] - smooth_price[t]) / raw_price[t]"""

    def run(self, query: str) -> str:
        """
        运行 Agent

        Args:
            query: 用户查询

        Returns:
            Agent 回复
        """
        self._init_llm()
        self._init_tools()

        # 构建消息
        messages = [
            {"role": "system", "content": self._get_system_prompt()},
        ]
        # 添加历史对话
        messages.extend(self._messages[-10:])  # 最近10轮
        messages.append({"role": "user", "content": query})

        # 调用 LLM
        max_iterations = 25
        for i in range(max_iterations):
            response = self._llm.invoke(
                messages,
                tools=self._tools if self._tools else None
            )

            # 检查是否有工具调用
            if response.tool_calls:
                # 添加 assistant 消息
                messages.append({
                    "role": "assistant",
                    "content": response.content or "",
                    "tool_calls": [
                        {
                            "id": tc["id"],
                            "type": "function",
                            "function": {
                                "name": tc["name"],
                                "arguments": json.dumps(tc["args"], ensure_ascii=False)
                            }
                        }
                        for tc in response.tool_calls
                    ]
                })

                # 执行工具
                for tc in response.tool_calls:
                    tool_name = tc["name"]
                    tool_args = tc["args"]

                    if self.verbose:
                        print(f"\n🔧 调用工具: {tool_name}")
                        if tool_args:
                            print(f"   参数: {json.dumps(tool_args, ensure_ascii=False)}")

                    # 执行
                    if tool_name in self._tool_funcs:
                        try:
                            result = self._tool_funcs[tool_name](**tool_args)
                            if isinstance(result, dict):
                                result_str = json.dumps(result, ensure_ascii=False, default=str)
                            else:
                                result_str = str(result)
                        except Exception as e:
                            result_str = f"错误: {e}"
                            if self.verbose:
                                print(f"   ❌ {result_str}")
                    else:
                        result_str = f"工具不存在: {tool_name}"

                    if self.verbose:
                        # 截断显示
                        display = result_str[:200] + "..." if len(result_str) > 200 else result_str
                        print(f"   ✓ 结果: {display}")

                    # 添加工具结果
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tc["id"],
                        "content": result_str
                    })
            else:
                # 没有工具调用，返回结果
                final_response = response.content

                # 保存对话历史
                self._messages.append({"role": "user", "content": query})
                self._messages.append({"role": "assistant", "content": final_response})

                return final_response

        return "达到最大迭代次数"

    def chat(self, query: str) -> str:
        """run 的别名"""
        return self.run(query)

    def clear_memory(self):
        """清空对话记忆"""
        self._messages = []

    def get_tools_info(self) -> List[Dict]:
        """获取所有工具信息"""
        self._init_tools()
        return [
            {"name": t["function"]["name"], "description": t["function"]["description"]}
            for t in self._tools
        ]


def create_quant_agent(
    data_manager=None,
    model: str = "deepseek-chat",
    api_key: str = None,
    base_url: str = "https://api.deepseek.com",
    verbose: bool = True
) -> LangChainAgent:
    """
    创建量化研究 Agent

    Args:
        data_manager: DataManager 实例
        model: 模型名称
        api_key: API Key
        base_url: API Base URL
        verbose: 是否显示详细信息

    Returns:
        LangChainAgent 实例
    """
    from core.data import DataManager
    from skills import FactorSkill, BacktestSkill, PlotSkill, StrategySkill, DataSkill

    if data_manager is None:
        data_manager = DataManager()

    # LLM 配置传递给需要生成代码的 Skill
    llm_config = {
        'api_key': api_key,
        'base_url': base_url,
        'model': model
    }

    skills = {
        'data': DataSkill(data_manager),
        'factor': FactorSkill(data_manager, llm_config=llm_config),
        'backtest': BacktestSkill(data_manager),
        'plot': PlotSkill(data_manager),
        'strategy': StrategySkill(data_manager)
    }

    return LangChainAgent(
        skills=skills,
        model=model,
        api_key=api_key,
        base_url=base_url,
        verbose=verbose
    )
