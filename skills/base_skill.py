"""
Skill基类
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Any


class BaseSkill(ABC):
    """Skill基类"""

    def __init__(self, name: str, description: str):
        """
        初始化Skill

        Args:
            name: Skill名称
            description: Skill描述
        """
        self.name = name
        self.description = description
        self.commands = {}  # 子命令字典

    @abstractmethod
    def register_commands(self):
        """注册子命令（子类实现）"""
        pass

    def add_command(self, name: str, func: callable, description: str, args_schema: dict = None):
        """
        添加子命令

        Args:
            name: 命令名称
            func: 命令函数
            description: 命令描述
            args_schema: 参数schema
        """
        self.commands[name] = {
            "func": func,
            "description": description,
            "args_schema": args_schema or {}
        }

    def execute(self, command: str, **kwargs) -> Any:
        """
        执行命令

        Args:
            command: 命令名称
            **kwargs: 命令参数

        Returns:
            命令执行结果
        """
        if command not in self.commands:
            raise ValueError(f"命令 '{command}' 不存在。可用命令: {list(self.commands.keys())}")

        cmd_info = self.commands[command]
        return cmd_info["func"](**kwargs)

    def get_tools_schema(self) -> List[Dict]:
        """
        获取工具schema（OpenAI Function Calling格式）

        Returns:
            工具schema列表
        """
        tools = []

        for cmd_name, cmd_info in self.commands.items():
            tool = {
                "type": "function",
                "function": {
                    "name": f"{self.name}_{cmd_name}",
                    "description": f"{self.description} - {cmd_info['description']}",
                    "parameters": cmd_info["args_schema"]
                }
            }
            tools.append(tool)

        return tools

    def help(self) -> str:
        """获取帮助信息"""
        help_text = f"\n{self.name} - {self.description}\n\n"
        help_text += "可用命令:\n"

        for cmd_name, cmd_info in self.commands.items():
            help_text += f"  /{self.name} {cmd_name} - {cmd_info['description']}\n"

        return help_text
