"""
绘图Skill - 可视化管理与配置

可以调用 PlotTools 生成图表，同时支持修改配置和保存模板
"""

import os
import json
from typing import Dict, Any, Optional, List
from datetime import datetime

from .base_skill import BaseSkill
from core.data import DataManager
import tools


class PlotSkill(BaseSkill):
    """
    绘图技能

    命令：
    - factor: 生成因子分析图
    - backtest: 生成回测报告图
    - compare: 生成因子对比图
    - ic: 生成 IC 分析图
    - nav: 生成净值曲线图
    - config: 查看/修改绘图配置
    - templates: 管理绘图模板
    """

    # 默认配置
    DEFAULT_CONFIG = {
        "figsize": {"report": [16, 12], "single": [12, 6], "compare": [14, 8]},
        "dpi": 150,
        "style": "default",  # default, dark, minimal
        "colormap": "RdYlGn",
        "font_size": {"title": 14, "label": 11, "tick": 9},
        "colors": {
            "positive": "#2ecc71",
            "negative": "#e74c3c",
            "neutral": "#3498db",
            "line": "#2c3e50"
        },
        "grid": True,
        "output_dir": "./plots"
    }

    def __init__(self, data_manager: DataManager = None):
        super().__init__(
            name="plot",
            description="绘图管理 - 生成图表、配置样式"
        )
        self.data_manager = data_manager
        self._config = self.DEFAULT_CONFIG.copy()
        self._templates = {}
        self._load_config()
        self.register_commands()

    def _config_path(self) -> str:
        return os.path.join(tools.workspace.root, "plot_config.json")

    def _load_config(self):
        """加载配置"""
        path = self._config_path()
        if os.path.exists(path):
            with open(path, 'r') as f:
                saved = json.load(f)
                self._config.update(saved.get('config', {}))
                self._templates = saved.get('templates', {})

    def _save_config(self):
        """保存配置"""
        path = self._config_path()
        with open(path, 'w') as f:
            json.dump({
                'config': self._config,
                'templates': self._templates
            }, f, ensure_ascii=False, indent=2)

    def register_commands(self):
        """注册子命令"""

        self.add_command(
            name="factor",
            func=self.plot_factor,
            description="生成因子分析图",
            args_schema={
                "type": "object",
                "properties": {
                    "backtest_name": {"type": "string", "description": "回测名称"},
                    "factor_name": {"type": "string", "description": "因子名称 (会运行回测)"},
                    "charts": {"type": "array", "items": {"type": "string"},
                              "description": "图表类型: ic, groups, nav, all"},
                    "template": {"type": "string", "description": "使用模板"},
                    "save_path": {"type": "string", "description": "保存路径"}
                }
            }
        )

        self.add_command(
            name="compare",
            func=self.plot_compare,
            description="生成因子对比图",
            args_schema={
                "type": "object",
                "properties": {
                    "factor_names": {"type": "array", "items": {"type": "string"}},
                    "metric": {"type": "string", "default": "icir"},
                    "save_path": {"type": "string"}
                },
                "required": ["factor_names"]
            }
        )

        self.add_command(
            name="config",
            func=self.manage_config,
            description="查看/修改绘图配置",
            args_schema={
                "type": "object",
                "properties": {
                    "action": {"type": "string", "description": "get, set, reset"},
                    "key": {"type": "string", "description": "配置键"},
                    "value": {"description": "配置值"}
                }
            }
        )

        self.add_command(
            name="templates",
            func=self.manage_templates,
            description="管理绘图模板",
            args_schema={
                "type": "object",
                "properties": {
                    "action": {"type": "string", "description": "list, save, load, delete"},
                    "name": {"type": "string", "description": "模板名称"},
                    "config": {"type": "object", "description": "模板配置"}
                }
            }
        )

        self.add_command(
            name="ic",
            func=self.plot_ic,
            description="生成 IC 分析图",
            args_schema={
                "type": "object",
                "properties": {
                    "backtest_name": {"type": "string"},
                    "save_path": {"type": "string"}
                },
                "required": ["backtest_name"]
            }
        )

        self.add_command(
            name="nav",
            func=self.plot_nav,
            description="生成净值曲线图",
            args_schema={
                "type": "object",
                "properties": {
                    "backtest_name": {"type": "string"},
                    "save_path": {"type": "string"}
                },
                "required": ["backtest_name"]
            }
        )

        self.add_command(
            name="groups",
            func=self.plot_groups,
            description="生成分组收益图",
            args_schema={
                "type": "object",
                "properties": {
                    "backtest_name": {"type": "string"},
                    "save_path": {"type": "string"}
                },
                "required": ["backtest_name"]
            }
        )

    def _apply_config(self):
        """将当前配置应用到 PlotTools"""
        tools.plot.output_dir = self._config.get('output_dir', './plots')
        os.makedirs(tools.plot.output_dir, exist_ok=True)

    def plot_factor(
        self,
        backtest_name: str = None,
        factor_name: str = None,
        charts: List[str] = None,
        template: str = None,
        save_path: str = None
    ) -> Dict[str, Any]:
        """
        生成因子分析图

        Args:
            backtest_name: 已有回测名称
            factor_name: 因子名称（会运行新回测）
            charts: 图表类型列表 ['ic', 'groups', 'nav', 'all']
            template: 使用的模板名称
            save_path: 保存路径
        """
        # 应用模板
        if template and template in self._templates:
            temp_config = self._config.copy()
            self._config.update(self._templates[template])

        self._apply_config()

        # 获取回测数据
        if backtest_name:
            bt_data = tools.workspace.get('backtest', backtest_name)
            if bt_data is None:
                return {"success": False, "message": f"回测不存在: {backtest_name}"}

            # 加载详细数据
            ic_series = tools.workspace.load_values('backtest', backtest_name, 'ic_series')
            group_returns = tools.workspace.load_values('backtest', backtest_name, 'group_returns')
            ls_returns = tools.workspace.load_values('backtest', backtest_name, 'ls_returns')

            result_data = {
                'factor_name': bt_data.get('factor_name', backtest_name),
                'target': bt_data.get('target', ''),
                'config': bt_data.get('config', {}),
                'ic': bt_data.get('ic', {}),
                'long_short': {'sharpe': bt_data.get('long_short_sharpe', 0)},
                'spread': bt_data.get('spread', 0),
                'data': {
                    'ic_series': ic_series,
                    'group_returns': group_returns,
                    'ls_returns': ls_returns
                }
            }

        elif factor_name:
            # 运行回测
            from skills import BacktestSkill
            bt_skill = BacktestSkill(self.data_manager)
            bt_result = bt_skill.run_backtest(factor_name, save=False)

            if not bt_result['success']:
                return {"success": False, "message": bt_result.get('message')}

            result_data = bt_result
        else:
            return {"success": False, "message": "需要提供 backtest_name 或 factor_name"}

        # 生成图表
        charts = charts or ['all']
        paths = []

        try:
            if 'all' in charts or 'report' in charts:
                path = tools.plot.factor_report(result_data, save_path=save_path)
                paths.append(("report", path))

            if 'ic' in charts and 'all' not in charts:
                ic_series = result_data['data'].get('ic_series')
                if ic_series is not None:
                    path = tools.plot.ic_analysis(ic_series.iloc[:, 0] if hasattr(ic_series, 'iloc') else ic_series)
                    paths.append(("ic", path))

            if 'groups' in charts and 'all' not in charts:
                group_returns = result_data['data'].get('group_returns')
                if group_returns is not None:
                    path = tools.plot.group_returns(group_returns)
                    paths.append(("groups", path))

            if 'nav' in charts and 'all' not in charts:
                ls_returns = result_data['data'].get('ls_returns')
                if ls_returns is not None:
                    returns = ls_returns.iloc[:, 0] if hasattr(ls_returns, 'iloc') else ls_returns
                    path = tools.plot.nav_curve(returns)
                    paths.append(("nav", path))

        except Exception as e:
            return {"success": False, "message": f"绑定失败: {e}"}

        # 恢复配置
        if template:
            self._config = temp_config

        return {
            "success": True,
            "charts": [{"type": t, "path": p} for t, p in paths],
            "message": f"生成 {len(paths)} 张图表"
        }

    def plot_compare(
        self,
        factor_names: List[str],
        metric: str = "icir",
        target: str = None,
        save_path: str = None
    ) -> Dict[str, Any]:
        """生成因子对比图"""
        self._apply_config()

        from skills import BacktestSkill
        bt_skill = BacktestSkill(self.data_manager)

        compare_result = bt_skill.compare_factors(factor_names, target=target, metric=metric)

        if not compare_result['success']:
            return compare_result

        try:
            path = tools.plot.comparison_bar(compare_result, metric=metric, save_path=save_path)
            return {
                "success": True,
                "path": path,
                "comparison": compare_result['comparison']
            }
        except Exception as e:
            return {"success": False, "message": f"绑定失败: {e}"}

    def plot_ic(self, backtest_name: str, save_path: str = None) -> Dict[str, Any]:
        """生成 IC 分析图"""
        self._apply_config()

        ic_series = tools.workspace.load_values('backtest', backtest_name, 'ic_series')
        if ic_series is None:
            return {"success": False, "message": f"回测不存在: {backtest_name}"}

        try:
            ic = ic_series.iloc[:, 0] if hasattr(ic_series, 'iloc') else ic_series
            path = tools.plot.ic_analysis(ic, title=f"{backtest_name} IC Analysis", save_path=save_path)
            return {"success": True, "path": path}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def plot_nav(self, backtest_name: str, save_path: str = None) -> Dict[str, Any]:
        """生成净值曲线图"""
        self._apply_config()

        ls_returns = tools.workspace.load_values('backtest', backtest_name, 'ls_returns')
        if ls_returns is None:
            return {"success": False, "message": f"回测不存在: {backtest_name}"}

        try:
            returns = ls_returns.iloc[:, 0] if hasattr(ls_returns, 'iloc') else ls_returns
            path = tools.plot.nav_curve(returns, title=f"{backtest_name} NAV", save_path=save_path)
            return {"success": True, "path": path}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def plot_groups(self, backtest_name: str, save_path: str = None) -> Dict[str, Any]:
        """生成分组收益图"""
        self._apply_config()

        group_returns = tools.workspace.load_values('backtest', backtest_name, 'group_returns')
        if group_returns is None:
            return {"success": False, "message": f"回测不存在: {backtest_name}"}

        try:
            path = tools.plot.group_returns(group_returns, title=f"{backtest_name} Group Returns", save_path=save_path)
            return {"success": True, "path": path}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def manage_config(
        self,
        action: str = "get",
        key: str = None,
        value: Any = None
    ) -> Dict[str, Any]:
        """
        管理绘图配置

        Args:
            action: get(查看), set(设置), reset(重置)
            key: 配置键 (如 'dpi', 'colors.positive', 'figsize.report')
            value: 配置值
        """
        if action == "get":
            if key:
                # 支持嵌套键: colors.positive
                keys = key.split('.')
                val = self._config
                for k in keys:
                    val = val.get(k) if isinstance(val, dict) else None
                return {"success": True, "key": key, "value": val}
            else:
                return {"success": True, "config": self._config}

        elif action == "set":
            if not key:
                return {"success": False, "message": "需要指定 key"}

            # 支持嵌套设置
            keys = key.split('.')
            target = self._config
            for k in keys[:-1]:
                if k not in target:
                    target[k] = {}
                target = target[k]
            target[keys[-1]] = value

            self._save_config()
            return {"success": True, "message": f"已设置 {key} = {value}"}

        elif action == "reset":
            self._config = self.DEFAULT_CONFIG.copy()
            self._save_config()
            return {"success": True, "message": "配置已重置"}

        else:
            return {"success": False, "message": f"未知操作: {action}"}

    def manage_templates(
        self,
        action: str = "list",
        name: str = None,
        config: Dict = None
    ) -> Dict[str, Any]:
        """
        管理绘图模板

        Args:
            action: list(列出), save(保存), load(加载), delete(删除)
            name: 模板名称
            config: 模板配置 (save 时使用)
        """
        if action == "list":
            return {
                "success": True,
                "templates": list(self._templates.keys()),
                "details": self._templates
            }

        elif action == "save":
            if not name:
                return {"success": False, "message": "需要模板名称"}

            # 保存当前配置或指定配置
            self._templates[name] = config or self._config.copy()
            self._save_config()
            return {"success": True, "message": f"模板 '{name}' 已保存"}

        elif action == "load":
            if not name or name not in self._templates:
                return {"success": False, "message": f"模板不存在: {name}"}

            self._config.update(self._templates[name])
            return {"success": True, "message": f"已加载模板 '{name}'", "config": self._config}

        elif action == "delete":
            if name in self._templates:
                del self._templates[name]
                self._save_config()
                return {"success": True, "message": f"模板 '{name}' 已删除"}
            return {"success": False, "message": f"模板不存在: {name}"}

        else:
            return {"success": False, "message": f"未知操作: {action}"}
