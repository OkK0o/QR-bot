"""
Tools - 底层工具层

提供可复用的工具函数，供 Skills 和 LLM 生成的代码调用。

设计原则:
1. 函数式 - 无状态，输入输出明确
2. 文档完整 - LLM 能理解如何使用
3. 容错性强 - 处理好边界情况
4. 可扩展 - 支持动态添加自定义 tools

使用示例:
    from tools import parse, data, code, registry, calc, stat

    # 数据操作
    returns = data.get_returns(df, price_field='openw', periods=1)

    # 计算指标
    ic = calc.ic(factor, returns)

    # 添加自定义 tool
    add_tool('metric', 'my_ratio', '''
    def my_ratio(returns):
        return returns.mean() / returns.std()
    ''', '自定义比率')
"""

from .parse_tools import ParseTools
from .data_tools import DataTools
from .code_tools import CodeTools
from .registry_tools import RegistryTools
from .calc_tools import CalcTools
from .stat_tools import StatTools
from .workspace_tools import WorkspaceTools
from .plot_tools import PlotTools
from .universe_tools import UniverseTools
from . import backtest

# 创建全局实例
parse = ParseTools()
data = DataTools()
code = CodeTools()
registry = RegistryTools()
calc = CalcTools()
stat = StatTools()
workspace = WorkspaceTools()
plot = PlotTools()
universe = UniverseTools()

# 存储自定义 utils
_custom_utils = {}


# ==================== 便捷函数 ====================

def add_tool(tool_type: str, name: str, func_code: str, description: str = '', save: bool = True):
    """
    添加自定义 tool

    Args:
        tool_type: 'metric', 'transform', 'data_op', 'util'
        name: 工具名称
        func_code: 函数代码
        description: 描述
        save: 是否持久化

    Example:
        add_tool('metric', 'omega', '''
        def omega(returns, threshold=0):
            gains = returns[returns > threshold].sum()
            losses = -returns[returns < threshold].sum()
            return gains / losses if losses > 0 else float('inf')
        ''', 'Omega比率')
    """
    return code.add_tool(tool_type, name, func_code, description, save)


def remove_tool(tool_type: str, name: str, delete_file: bool = False):
    """移除自定义 tool"""
    return code.remove_tool(tool_type, name, delete_file)


def list_tools(tool_type: str = None):
    """列出自定义 tools"""
    return code.list_tools(tool_type)


def load_extensions():
    """加载所有扩展"""
    return code.load_all_extensions()


# ==================== 自动加载扩展 ====================

def _auto_load():
    """启动时自动加载已保存的扩展"""
    try:
        loaded = code.load_all_extensions()
        total = sum(len(v) for v in loaded.values())
        if total > 0:
            print(f"[tools] 已加载 {total} 个扩展: {loaded}")
    except Exception as e:
        print(f"[tools] 加载扩展失败: {e}")


# 启动时加载
_auto_load()


__all__ = [
    # 实例
    'parse', 'data', 'code', 'registry', 'calc', 'stat', 'workspace', 'plot', 'universe',
    # 模块
    'backtest',
    # 类
    'ParseTools', 'DataTools', 'CodeTools', 'RegistryTools', 'CalcTools', 'StatTools', 'WorkspaceTools', 'PlotTools', 'UniverseTools',
    # 便捷函数
    'add_tool', 'remove_tool', 'list_tools', 'load_extensions',
]
