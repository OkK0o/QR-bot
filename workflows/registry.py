"""
Workflow注册管理器 - 自动发现和管理workflows
"""

import os
import importlib
import inspect
from typing import Dict, Optional, List

from .base_workflow import BaseWorkflow


class WorkflowRegistry:
    """Workflow注册中心"""

    def __init__(self, auto_discover: bool = True):
        """
        初始化注册中心

        Args:
            auto_discover: 是否自动发现workflows
        """
        self._workflows: Dict[str, BaseWorkflow] = {}

        if auto_discover:
            self._auto_discover()

    def _auto_discover(self):
        """自动发现并注册workflows"""
        workflows_dir = os.path.dirname(__file__)

        # 遍历所有子目录
        for root, dirs, files in os.walk(workflows_dir):
            for filename in files:
                # 只处理 *_workflow.py 文件
                if filename.endswith('_workflow.py') and filename != 'base_workflow.py':
                    # 计算相对路径
                    rel_path = os.path.relpath(root, workflows_dir)
                    if rel_path == '.':
                        module_path = f'workflows.{filename[:-3]}'
                    else:
                        module_path = f'workflows.{rel_path.replace(os.sep, ".")}.{filename[:-3]}'

                    try:
                        # 导入模块
                        module = importlib.import_module(module_path)

                        # 查找Workflow类
                        for item_name in dir(module):
                            item = getattr(module, item_name)

                            # 检查是否是BaseWorkflow的子类
                            if (inspect.isclass(item) and
                                issubclass(item, BaseWorkflow) and
                                item != BaseWorkflow):

                                print(f"  发现workflow: {item_name}")

                                # 注册（延迟实例化）
                                workflow_name = filename.replace('_workflow.py', '')
                                self._workflows[workflow_name] = {
                                    "class": item,
                                    "instance": None,
                                    "module": module_path
                                }

                    except Exception as e:
                        print(f"  ⚠️  加载workflow失败 {module_path}: {e}")

    def register(self, workflow_instance: BaseWorkflow):
        """
        手动注册workflow实例

        Args:
            workflow_instance: Workflow实例
        """
        self._workflows[workflow_instance.name] = {
            "class": workflow_instance.__class__,
            "instance": workflow_instance,
            "module": workflow_instance.__class__.__module__
        }

    def register_class(self, workflow_class: type, *init_args, **init_kwargs):
        """
        注册workflow类（延迟实例化）

        Args:
            workflow_class: Workflow类
            *init_args: 初始化参数
            **init_kwargs: 初始化关键字参数
        """
        # 从类名推断workflow名称
        # FactorGenerateWorkflow -> factor_generate
        name = workflow_class.__name__.replace('Workflow', '')
        # 转换为snake_case
        import re
        name = re.sub(r'(?<!^)(?=[A-Z])', '_', name).lower()

        self._workflows[name] = {
            "class": workflow_class,
            "instance": None,
            "module": workflow_class.__module__,
            "init_args": init_args,
            "init_kwargs": init_kwargs
        }

    def get(self, name: str) -> Optional[BaseWorkflow]:
        """
        获取workflow实例

        Args:
            name: Workflow名称

        Returns:
            Workflow实例
        """
        if name not in self._workflows:
            return None

        workflow_info = self._workflows[name]

        # 如果还没实例化，现在实例化
        if workflow_info["instance"] is None:
            print(f"  初始化workflow: {name}")

            init_args = workflow_info.get("init_args", ())
            init_kwargs = workflow_info.get("init_kwargs", {})

            try:
                workflow_info["instance"] = workflow_info["class"](*init_args, **init_kwargs)
            except Exception as e:
                print(f"  ❌ 初始化workflow失败 {name}: {e}")
                return None

        return workflow_info["instance"]

    def list_all(self) -> List[str]:
        """列出所有已注册的workflows"""
        return list(self._workflows.keys())

    def list_available(self) -> Dict[str, str]:
        """列出所有可用的workflows及其描述"""
        result = {}

        for name, info in self._workflows.items():
            workflow = self.get(name)
            if workflow:
                result[workflow.name] = workflow.description

        return result
