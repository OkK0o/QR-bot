"""
Workflow基类
"""

from abc import ABC, abstractmethod
from typing import Dict, Callable, Any, Optional


class BaseWorkflow(ABC):
    """Workflow基类"""

    def __init__(self, name: str, description: str):
        """
        初始化Workflow

        Args:
            name: Workflow名称
            description: Workflow描述
        """
        self.name = name
        self.description = description

        # 状态字典：{状态名: 状态函数}
        self.states: Dict[str, Optional[Callable]] = {}

        # 转换规则：{当前状态: 下一状态}
        self.transitions: Dict[str, Any] = {}

        # 需要的工具列表
        self.required_tools: list = []

        # 子类实现初始化
        self.setup()

    @abstractmethod
    def setup(self):
        """
        子类实现：设置states、transitions和required_tools
        """
        pass

    async def run(self, context: dict, max_iterations: int = 20) -> Any:
        """
        运行workflow

        Args:
            context: 上下文信息
            max_iterations: 最大迭代次数

        Returns:
            执行结果
        """
        current_state = "start"
        iteration = 0

        # 添加workflow信息到context
        context["workflow_name"] = self.name
        context["iteration"] = 0

        while current_state != "end" and iteration < max_iterations:
            print(f"\n[Workflow: {self.name}] 状态: {current_state}")

            # 获取状态函数
            state_func = self.states.get(current_state)

            if state_func is None:
                print(f"  ❌ 未知状态: {current_state}")
                break

            # 执行状态函数
            try:
                result = await state_func(context)
            except Exception as e:
                print(f"  ❌ 状态执行失败: {e}")
                import traceback
                traceback.print_exc()
                result = {"status": "error", "error": str(e)}

            # 更新迭代计数
            iteration += 1
            context["iteration"] = iteration

            # 决定下一个状态
            next_state = self._get_next_state(current_state, result)

            if next_state is None:
                print(f"  ❌ 无法确定下一状态")
                break

            current_state = next_state

        if iteration >= max_iterations:
            print(f"  ⚠️  达到最大迭代次数 ({max_iterations})")

        # 返回最终结果
        return context.get("final_result")

    def _get_next_state(self, current_state: str, result: dict) -> Optional[str]:
        """
        根据当前状态和执行结果，决定下一状态

        Args:
            current_state: 当前状态
            result: 状态执行结果

        Returns:
            下一状态名称
        """
        transition_rule = self.transitions.get(current_state)

        if transition_rule is None:
            return "end"

        # 简单转换：直接指定下一状态
        if isinstance(transition_rule, str):
            return transition_rule

        # 条件转换：根据结果状态决定
        if isinstance(transition_rule, dict):
            status = result.get("status", "success")
            return transition_rule.get(status, "end")

        return "end"

    def get_description(self) -> str:
        """获取workflow描述"""
        return f"{self.name}: {self.description}"

    def get_state_graph(self) -> str:
        """获取状态图（Mermaid格式）"""
        lines = ["```mermaid", "graph TD"]

        for state, next_states in self.transitions.items():
            if isinstance(next_states, str):
                lines.append(f"    {state} --> {next_states}")
            elif isinstance(next_states, dict):
                for status, next_state in next_states.items():
                    lines.append(f"    {state} -->|{status}| {next_state}")

        lines.append("```")
        return "\n".join(lines)
