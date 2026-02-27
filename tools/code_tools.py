"""
CodeTools - 代码生成、执行与修改工具

支持:
1. LLM 生成代码
2. 安全执行代码
3. 修改现有代码文件 (添加函数、类等)
4. 管理 tools/skills 扩展
"""

import ast
import hashlib
import os
import re
import shutil
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Tuple

import pandas as pd
import numpy as np


class CodeTools:
    """
    代码工具

    功能:
    1. generate - LLM 生成代码
    2. execute - 安全执行代码
    3. modify - 修改现有文件
    4. add_function - 向文件添加函数
    5. add_to_registry - 向 tools/skills 注册新功能
    """

    def __init__(self, llm=None, project_root: str = None):
        """
        Args:
            llm: LLM 客户端
            project_root: 项目根目录
        """
        self.llm = llm
        self.project_root = project_root or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.backup_dir = os.path.join(self.project_root, '.backups')

    def set_llm(self, llm):
        """设置 LLM 客户端"""
        self.llm = llm

    # ==================== 代码生成 ====================

    def generate(
        self,
        description: str,
        code_type: str,
        context: dict = None
    ) -> str:
        """
        使用 LLM 生成代码

        Args:
            description: 自然语言描述
            code_type: 'factor', 'return', 'backtest', 'metric', 'transform', 'function'
            context: 额外上下文

        Returns:
            生成的代码
        """
        if self.llm is None:
            raise RuntimeError("LLM 未配置")

        prompt = self._build_prompt(code_type, description, context)
        response = self.llm.generate(prompt, temperature=0.3)
        return self.clean(response)

    def _build_prompt(self, code_type: str, description: str, context: dict = None) -> str:
        """构建 prompt"""
        context = context or {}

        prompts = {
            'metric': '''你是量化开发专家。根据描述生成一个计算指标的函数。

要求:
- 函数签名: def {name}(returns: pd.Series, **kwargs) -> float
- 处理 NaN 和空值
- 返回单个数值

描述: {description}

只输出函数代码:''',

            'transform': '''你是量化开发专家。根据描述生成一个数据变换函数。

要求:
- 函数签名: def {name}(df: pd.DataFrame, **kwargs) -> pd.DataFrame
- 输入输出都是 DataFrame
- 处理 NaN

描述: {description}

只输出函数代码:''',

            'factor': '''你是量化因子开发专家。根据描述生成因子计算代码。

数据格式:
- data: MultiIndex DataFrame, columns=(symbol, field)
- 可用字段: openw, highw, loww, closew, volume99, open_interest99

可用工具:
- tools.data.get_field(data, 'closew') → DataFrame
- tools.stat.ts_mean(df, window), ts_std, ts_momentum, cs_rank, cs_zscore

要求:
- 返回 DataFrame: index=日期, columns=品种
- 处理 NaN

描述: {description}

只输出函数体代码 (不要 def 行):''',

            'function': '''根据描述生成 Python 函数。

描述: {description}

只输出完整的函数代码:''',
        }

        template = prompts.get(code_type, prompts['function'])
        return template.format(description=description, **context)

    def clean(self, code: str) -> str:
        """清理代码"""
        code = code.strip()
        if code.startswith('```python'):
            code = code[9:]
        elif code.startswith('```'):
            code = code[3:]
        if code.endswith('```'):
            code = code[:-3]
        return code.strip()

    # ==================== 代码验证与执行 ====================

    def validate(self, code: str) -> Dict[str, Any]:
        """
        验证代码

        Returns:
            {'valid': bool, 'error': str, 'warnings': List[str]}
        """
        result = {'valid': True, 'error': None, 'warnings': []}

        # 语法检查
        try:
            ast.parse(code)
        except SyntaxError as e:
            result['valid'] = False
            result['error'] = f"语法错误 (行 {e.lineno}): {e.msg}"
            return result

        # 危险代码检查
        dangerous = [
            (r'\beval\s*\(', 'eval()'),
            (r'\bexec\s*\(', 'exec()'),
            (r'\b__import__\s*\(', '__import__()'),
            (r'\bos\.system\s*\(', 'os.system()'),
            (r'\bsubprocess\.', 'subprocess'),
            (r'open\s*\([^)]*["\']w', '写文件'),
        ]

        for pattern, name in dangerous:
            if re.search(pattern, code):
                result['warnings'].append(f"检测到 {name}")

        return result

    def execute(
        self,
        code: str,
        globals_dict: dict = None,
        entry_func: str = None
    ) -> Any:
        """
        执行代码

        Args:
            code: Python 代码
            globals_dict: 全局变量
            entry_func: 入口函数名，如果指定则返回该函数

        Returns:
            如果指定 entry_func，返回函数引用；否则返回 globals_dict
        """
        validation = self.validate(code)
        if not validation['valid']:
            raise ValueError(validation['error'])

        globals_dict = globals_dict or {}
        globals_dict.setdefault('pd', pd)
        globals_dict.setdefault('np', np)

        # 注入 tools
        try:
            import tools as tools_module
            globals_dict.setdefault('tools', tools_module)
        except ImportError:
            pass

        exec(code, globals_dict)

        if entry_func and entry_func in globals_dict:
            return globals_dict[entry_func]
        return globals_dict

    # ==================== 文件操作 ====================

    def read_file(self, filepath: str) -> str:
        """读取文件"""
        full_path = self._resolve_path(filepath)
        with open(full_path, 'r', encoding='utf-8') as f:
            return f.read()

    def write_file(self, filepath: str, content: str, backup: bool = True) -> str:
        """
        写入文件

        Args:
            filepath: 文件路径 (相对于项目根目录)
            content: 内容
            backup: 是否备份

        Returns:
            写入的完整路径
        """
        full_path = self._resolve_path(filepath)

        # 验证
        if filepath.endswith('.py'):
            validation = self.validate(content)
            if not validation['valid']:
                raise ValueError(f"代码验证失败: {validation['error']}")

        # 备份
        if backup and os.path.exists(full_path):
            self._backup_file(full_path)

        # 确保目录存在
        os.makedirs(os.path.dirname(full_path), exist_ok=True)

        with open(full_path, 'w', encoding='utf-8') as f:
            f.write(content)

        return full_path

    def _resolve_path(self, filepath: str) -> str:
        """解析路径"""
        if os.path.isabs(filepath):
            return filepath
        return os.path.join(self.project_root, filepath)

    def _backup_file(self, filepath: str):
        """备份文件"""
        os.makedirs(self.backup_dir, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = os.path.basename(filepath)
        backup_path = os.path.join(self.backup_dir, f"{filename}.{timestamp}.bak")
        shutil.copy2(filepath, backup_path)

    # ==================== 代码修改 ====================

    def add_function(
        self,
        filepath: str,
        func_code: str,
        func_name: str = None
    ) -> bool:
        """
        向文件添加函数

        Args:
            filepath: 文件路径
            func_code: 函数代码
            func_name: 函数名 (可选，自动提取)

        Returns:
            是否成功
        """
        # 验证函数代码
        validation = self.validate(func_code)
        if not validation['valid']:
            raise ValueError(f"函数代码无效: {validation['error']}")

        # 提取函数名
        if func_name is None:
            match = re.search(r'def\s+(\w+)\s*\(', func_code)
            if match:
                func_name = match.group(1)
            else:
                raise ValueError("无法提取函数名")

        # 读取现有文件
        full_path = self._resolve_path(filepath)
        if os.path.exists(full_path):
            existing = self.read_file(filepath)

            # 检查是否已存在
            if re.search(rf'def\s+{func_name}\s*\(', existing):
                raise ValueError(f"函数 {func_name} 已存在")

            # 添加到文件末尾
            new_content = existing.rstrip() + '\n\n\n' + func_code + '\n'
        else:
            new_content = func_code + '\n'

        self.write_file(filepath, new_content)
        return True

    def replace_function(
        self,
        filepath: str,
        func_name: str,
        new_code: str
    ) -> bool:
        """
        替换文件中的函数

        Args:
            filepath: 文件路径
            func_name: 函数名
            new_code: 新函数代码

        Returns:
            是否成功
        """
        content = self.read_file(filepath)
        tree = ast.parse(content)

        # 找到函数的位置
        func_node = None
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name == func_name:
                func_node = node
                break

        if func_node is None:
            raise ValueError(f"函数 {func_name} 不存在")

        # 按行分割
        lines = content.split('\n')

        # 找到函数的结束位置 (下一个同级定义或文件末尾)
        start_line = func_node.lineno - 1
        end_line = len(lines)

        # 简单方法: 找下一个 def 或 class (同缩进级别)
        indent = len(lines[start_line]) - len(lines[start_line].lstrip())
        for i in range(start_line + 1, len(lines)):
            line = lines[i]
            if line.strip() and not line.startswith(' ' * (indent + 1)):
                if line.strip().startswith('def ') or line.strip().startswith('class '):
                    end_line = i
                    break

        # 替换
        new_lines = lines[:start_line] + [new_code] + lines[end_line:]
        new_content = '\n'.join(new_lines)

        self.write_file(filepath, new_content)
        return True

    def list_functions(self, filepath: str) -> List[Dict]:
        """
        列出文件中的所有函数

        Returns:
            [{'name': str, 'lineno': int, 'docstring': str}, ...]
        """
        content = self.read_file(filepath)
        tree = ast.parse(content)

        functions = []
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                docstring = ast.get_docstring(node) or ''
                functions.append({
                    'name': node.name,
                    'lineno': node.lineno,
                    'docstring': docstring[:100] + '...' if len(docstring) > 100 else docstring,
                })

        return functions

    def list_classes(self, filepath: str) -> List[Dict]:
        """列出文件中的所有类"""
        content = self.read_file(filepath)
        tree = ast.parse(content)

        classes = []
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                docstring = ast.get_docstring(node) or ''
                methods = [n.name for n in node.body if isinstance(n, ast.FunctionDef)]
                classes.append({
                    'name': node.name,
                    'lineno': node.lineno,
                    'methods': methods,
                    'docstring': docstring[:100] + '...' if len(docstring) > 100 else docstring,
                })

        return classes

    # ==================== Tools/Skills 扩展 ====================

    def add_tool(
        self,
        tool_type: str,
        name: str,
        func_code: str,
        description: str = '',
        save: bool = True
    ) -> dict:
        """
        通用 tool 添加接口

        Args:
            tool_type: 'metric', 'transform', 'data_op', 'util'
            name: 工具名称
            func_code: 函数代码
            description: 描述
            save: 是否持久化保存到文件

        Returns:
            {'success': bool, 'name': str, 'type': str, 'path': str or None}

        Example:
            code.add_tool('metric', 'omega_ratio', '''
            def omega_ratio(returns, threshold=0):
                gains = returns[returns > threshold].sum()
                losses = -returns[returns < threshold].sum()
                return gains / losses if losses > 0 else float('inf')
            ''', 'Omega比率')
        """
        # 验证代码
        validation = self.validate(func_code)
        if not validation['valid']:
            raise ValueError(f"代码验证失败: {validation['error']}")

        # 提取函数名
        func_name = name.replace('-', '_')

        # 执行并获取函数
        try:
            func = self.execute(func_code, entry_func=func_name)
        except Exception as e:
            raise ValueError(f"执行代码失败: {e}")

        # 注册到对应的 Tools
        import tools

        if tool_type == 'metric':
            tools.calc.register_func(name, func, description, 'custom')
        elif tool_type == 'transform':
            tools.stat.register_func(name, func, description, 'custom')
        elif tool_type == 'data_op':
            # 注册到 data tools (动态添加方法)
            setattr(tools.data, name, func)
            if not hasattr(tools.data, '_custom_ops'):
                tools.data._custom_ops = {}
            tools.data._custom_ops[name] = {'func': func, 'description': description}
        elif tool_type == 'util':
            # 通用工具注册到 tools 模块级别
            setattr(tools, name, func)
            if not hasattr(tools, '_custom_utils'):
                tools._custom_utils = {}
            tools._custom_utils[name] = {'func': func, 'description': description}
        else:
            raise ValueError(f"未知 tool_type: {tool_type}. 可选: metric, transform, data_op, util")

        # 持久化保存
        file_path = None
        if save:
            file_path = self.save_extension(tool_type, name, func_code, description)

        return {
            'success': True,
            'name': name,
            'type': tool_type,
            'path': file_path,
            'description': description
        }

    def remove_tool(self, tool_type: str, name: str, delete_file: bool = False) -> bool:
        """
        移除 tool

        Args:
            tool_type: 'metric', 'transform', 'data_op', 'util'
            name: 工具名称
            delete_file: 是否删除文件
        """
        import tools

        removed = False

        if tool_type == 'metric':
            removed = tools.calc.unregister(name)
        elif tool_type == 'transform':
            removed = tools.stat.unregister(name)
        elif tool_type == 'data_op':
            if hasattr(tools.data, name):
                delattr(tools.data, name)
                if hasattr(tools.data, '_custom_ops'):
                    tools.data._custom_ops.pop(name, None)
                removed = True
        elif tool_type == 'util':
            if hasattr(tools, name):
                delattr(tools, name)
                if hasattr(tools, '_custom_utils'):
                    tools._custom_utils.pop(name, None)
                removed = True

        # 删除文件
        if delete_file:
            ext_dir = os.path.join(self.project_root, 'extensions', tool_type + 's')
            file_path = os.path.join(ext_dir, f'{name}.py')
            if os.path.exists(file_path):
                os.remove(file_path)

        return removed

    def list_tools(self, tool_type: str = None) -> List[Dict]:
        """
        列出所有自定义 tools

        Args:
            tool_type: 过滤类型，None 表示全部
        """
        import tools

        result = []

        if tool_type is None or tool_type == 'metric':
            for m in tools.calc.list_metrics(category='custom'):
                result.append({**m, 'type': 'metric'})

        if tool_type is None or tool_type == 'transform':
            for t in tools.stat.list_transforms(category='custom'):
                result.append({**t, 'type': 'transform'})

        if tool_type is None or tool_type == 'data_op':
            if hasattr(tools.data, '_custom_ops'):
                for name, info in tools.data._custom_ops.items():
                    result.append({
                        'name': name,
                        'description': info['description'],
                        'type': 'data_op'
                    })

        if tool_type is None or tool_type == 'util':
            if hasattr(tools, '_custom_utils'):
                for name, info in tools._custom_utils.items():
                    result.append({
                        'name': name,
                        'description': info['description'],
                        'type': 'util'
                    })

        return result

    # 保留旧接口兼容
    def add_metric(self, name: str, func_code: str, description: str = '') -> bool:
        """添加指标 (兼容旧接口)"""
        self.add_tool('metric', name, func_code, description)
        return True

    def add_transform(self, name: str, func_code: str, description: str = '') -> bool:
        """添加变换 (兼容旧接口)"""
        self.add_tool('transform', name, func_code, description)
        return True

    def save_extension(
        self,
        ext_type: str,
        name: str,
        func_code: str,
        description: str = ''
    ) -> str:
        """
        保存扩展到文件 (持久化)

        Args:
            ext_type: 'metric', 'transform', 'data_op', 'util'
            name: 名称
            func_code: 代码
            description: 描述

        Returns:
            保存的文件路径
        """
        ext_dir = os.path.join(self.project_root, 'extensions', ext_type + 's')
        os.makedirs(ext_dir, exist_ok=True)

        filepath = os.path.join(ext_dir, f'{name}.py')

        header = f'''"""
{ext_type.capitalize()}: {name}
描述: {description}
创建时间: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
"""

import pandas as pd
import numpy as np

'''
        content = header + func_code

        self.write_file(filepath, content, backup=False)
        return filepath

    def load_extensions(self, ext_type: str) -> List[str]:
        """
        加载指定类型的所有扩展

        Args:
            ext_type: 'metric', 'transform', 'data_op', 'util'

        Returns:
            加载的扩展名称列表
        """
        ext_dir = os.path.join(self.project_root, 'extensions', ext_type + 's')
        if not os.path.exists(ext_dir):
            return []

        loaded = []
        for filename in os.listdir(ext_dir):
            if filename.endswith('.py') and not filename.startswith('_'):
                name = filename[:-3]
                filepath = os.path.join(ext_dir, filename)

                try:
                    code = self.read_file(filepath)
                    # 使用 add_tool 但不再保存 (已经是从文件加载的)
                    self.add_tool(ext_type, name, code, save=False)
                    loaded.append(name)
                except Exception as e:
                    print(f"加载 {ext_type}/{name} 失败: {e}")

        return loaded

    def load_all_extensions(self) -> Dict[str, List[str]]:
        """
        加载所有类型的扩展

        Returns:
            {'metric': [...], 'transform': [...], 'data_op': [...], 'util': [...]}
        """
        result = {}
        for ext_type in ['metric', 'transform', 'data_op', 'util']:
            result[ext_type] = self.load_extensions(ext_type)
        return result

    # ==================== 辅助方法 ====================

    def generate_id(self, text: str) -> str:
        """生成唯一 ID"""
        content = f"{text}_{datetime.now().isoformat()}"
        return hashlib.md5(content.encode()).hexdigest()[:8]

    def indent(self, code: str, spaces: int = 4) -> str:
        """添加缩进"""
        indent_str = ' ' * spaces
        lines = code.split('\n')
        return '\n'.join(indent_str + line for line in lines)
