"""
Skill注册管理器 - 自动发现和管理skills
"""

import os
import importlib
import inspect
from typing import Dict, Optional, List

from .base_skill import BaseSkill


class SkillRegistry:
    """Skill注册中心"""

    def __init__(self, auto_discover: bool = True):
        """
        初始化注册中心

        Args:
            auto_discover: 是否自动发现skills
        """
        self._skills: Dict[str, BaseSkill] = {}

        if auto_discover:
            self._auto_discover()

    def _auto_discover(self):
        """自动发现并注册skills"""
        skills_dir = os.path.dirname(__file__)

        for filename in os.listdir(skills_dir):
            # 只处理 *_skill.py 文件
            if filename.endswith('_skill.py') and filename != 'base_skill.py':
                module_name = filename[:-3]  # 去掉.py

                try:
                    # 导入模块
                    module = importlib.import_module(f'skills.{module_name}')

                    # 查找Skill类
                    for item_name in dir(module):
                        item = getattr(module, item_name)

                        # 检查是否是BaseSkill的子类
                        if (inspect.isclass(item) and
                            issubclass(item, BaseSkill) and
                            item != BaseSkill):

                            print(f"  发现skill: {item_name}")

                            # 注册（但先不实例化，等需要时再实例化）
                            self._skills[module_name] = {
                                "class": item,
                                "instance": None,
                                "module": module_name
                            }

                except Exception as e:
                    print(f"  ⚠️  加载skill失败 {module_name}: {e}")

    def register(self, skill_instance: BaseSkill):
        """
        手动注册skill实例

        Args:
            skill_instance: Skill实例
        """
        self._skills[skill_instance.name] = {
            "class": skill_instance.__class__,
            "instance": skill_instance,
            "module": skill_instance.__class__.__module__
        }

    def register_class(self, skill_class: type, *init_args, **init_kwargs):
        """
        注册skill类（延迟实例化）

        Args:
            skill_class: Skill类
            *init_args: 初始化参数
            **init_kwargs: 初始化关键字参数
        """
        # 从类名推断skill名称
        # DataSkill -> data_skill
        module_name = skill_class.__name__.replace('Skill', '').lower() + '_skill'

        self._skills[module_name] = {
            "class": skill_class,
            "instance": None,
            "module": module_name,
            "init_args": init_args,
            "init_kwargs": init_kwargs
        }

    def get(self, name: str) -> Optional[BaseSkill]:
        """
        获取skill实例

        Args:
            name: Skill名称（如 "data"）或模块名（如 "data_skill"）

        Returns:
            Skill实例
        """
        # 尝试直接查找
        if name in self._skills:
            skill_info = self._skills[name]
        # 尝试添加_skill后缀
        elif f"{name}_skill" in self._skills:
            skill_info = self._skills[f"{name}_skill"]
        else:
            return None

        # 如果还没实例化，现在实例化
        if skill_info["instance"] is None:
            print(f"  初始化skill: {name}")

            init_args = skill_info.get("init_args", ())
            init_kwargs = skill_info.get("init_kwargs", {})

            try:
                skill_info["instance"] = skill_info["class"](*init_args, **init_kwargs)
            except Exception as e:
                print(f"  ❌ 初始化skill失败 {name}: {e}")
                return None

        return skill_info["instance"]

    def list_all(self) -> List[str]:
        """列出所有已注册的skills"""
        return list(self._skills.keys())

    def list_available(self) -> Dict[str, str]:
        """列出所有可用的skills及其描述"""
        result = {}

        for name, info in self._skills.items():
            skill = self.get(name)
            if skill:
                result[skill.name] = skill.description

        return result

    def get_tools_schema(self) -> List[Dict]:
        """
        获取所有skills的工具schema（用于OpenAI Function Calling）

        Returns:
            工具schema列表
        """
        all_tools = []

        for name in self._skills.keys():
            skill = self.get(name)
            if skill:
                all_tools.extend(skill.get_tools_schema())

        return all_tools
