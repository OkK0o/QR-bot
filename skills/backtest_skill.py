"""
回测Skill - 因子回测与绩效分析

支持自定义 target（预测目标）
"""

import os
from typing import List, Optional, Dict, Any, Union
from datetime import datetime

import pandas as pd
import numpy as np

from .base_skill import BaseSkill
from core.data import DataManager
import tools


# 预定义 targets
PRESET_TARGETS = {
    "return_1d_open": {
        "description": "1日开盘价收益率 (默认)",
        "type": "return",
        "config": {"price_field": "openw", "periods": 1}
    },
    "return_5d_open": {
        "description": "5日开盘价收益率",
        "type": "return",
        "config": {"price_field": "openw", "periods": 5}
    },
    "return_1d_close": {
        "description": "1日收盘价收益率",
        "type": "return",
        "config": {"price_field": "closew", "periods": 1}
    },
    "return_1d_settlement": {
        "description": "1日结算价收益率",
        "type": "return",
        "config": {"price_field": "settlementw", "periods": 1}
    },
    "direction_1d": {
        "description": "1日涨跌方向 (1/-1/0)",
        "type": "direction",
        "config": {"price_field": "openw", "periods": 1, "threshold": 0.0}
    },
    "volatility_5d": {
        "description": "5日未来波动率",
        "type": "volatility",
        "config": {"price_field": "closew", "window": 5}
    },
}


class BacktestSkill(BaseSkill):
    """
    因子回测技能

    命令：
    - run: 运行因子回测 (IC分析、分组收益、多空组合)
    - list: 列出所有回测记录
    - get: 获取回测详情
    - delete: 删除回测记录
    - compare: 对比多个因子
    - targets: 查看可用 targets
    - save_target: 保存自定义 target
    - fields: 查看数据可用字段
    """

    def __init__(self, data_manager: DataManager):
        super().__init__(
            name="backtest",
            description="因子回测 - IC分析、分组收益、多空组合"
        )
        self.data_manager = data_manager
        self._custom_targets = {}  # 运行时自定义 targets
        self._load_saved_targets()
        self.register_commands()

    def _load_saved_targets(self):
        """加载已保存的自定义 targets"""
        targets_file = os.path.join(tools.workspace.root, "targets.json")
        if os.path.exists(targets_file):
            import json
            with open(targets_file, 'r') as f:
                self._custom_targets = json.load(f)

    def _save_targets(self):
        """保存自定义 targets"""
        targets_file = os.path.join(tools.workspace.root, "targets.json")
        import json
        with open(targets_file, 'w') as f:
            json.dump(self._custom_targets, f, ensure_ascii=False, indent=2)

    def register_commands(self):
        """注册子命令"""

        self.add_command(
            name="run",
            func=self.run_backtest,
            description="运行因子回测",
            args_schema={
                "type": "object",
                "properties": {
                    "factor_name": {"type": "string", "description": "因子名称"},
                    "target": {"type": ["string", "object"], "description": "预测目标 (预定义名称或配置)"},
                    "universe": {"type": "string", "description": "品种池名称 (black, energy, 自定义等)"},
                    "symbols": {"type": "array", "items": {"type": "string"}, "description": "直接指定品种列表"},
                    "min_days": {"type": "integer", "description": "品种最少有效天数 (可选)", "default": 0},
                    "min_valid_ratio": {"type": "number", "description": "品种最小有效比例 (可选)", "default": 0},
                    "start_date": {"type": "string", "description": "开始日期"},
                    "end_date": {"type": "string", "description": "结束日期"},
                    "n_groups": {"type": "integer", "description": "分组数量", "default": 5},
                    "long_groups": {"type": "array", "items": {"type": "integer"}, "description": "做多的分组 (如 [4,5])，默认最高组"},
                    "short_groups": {"type": "array", "items": {"type": "integer"}, "description": "做空的分组 (如 [1,2])，默认最低组"},
                    "leverage": {"type": "number", "description": "总仓位暴露: 1.0=100%(多空各50%), 2.0=200%(多空各100%), 0.5=50%", "default": 1.0},
                    "cost": {"type": "number", "description": "交易成本(单边)", "default": 0.0},
                    "slippage": {"type": "number", "description": "滑点", "default": 0.0001},
                    "ic_method": {"type": "string", "description": "IC计算方法: spearman/pearson", "default": "spearman"},
                    "rf": {"type": "number", "description": "无风险利率 (年化)", "default": 0.0},
                    "save": {"type": "boolean", "description": "是否保存结果", "default": True}
                },
                "required": ["factor_name"]
            }
        )

        self.add_command(
            name="universes",
            func=self.list_universes,
            description="查看可用品种池",
            args_schema={"type": "object", "properties": {}}
        )

        self.add_command(
            name="symbol_stats",
            func=self.get_symbol_stats,
            description="获取品种数据统计",
            args_schema={
                "type": "object",
                "properties": {
                    "universe": {"type": "string", "description": "品种池名称"}
                }
            }
        )

        self.add_command(
            name="targets",
            func=self.list_targets,
            description="查看可用 targets",
            args_schema={"type": "object", "properties": {}}
        )

        self.add_command(
            name="save_target",
            func=self.save_target,
            description="保存自定义 target (配置式)",
            args_schema={
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Target名称"},
                    "description": {"type": "string", "description": "描述"},
                    "target_type": {"type": "string", "description": "类型: return, volatility, direction"},
                    "config": {"type": "object", "description": "配置"}
                },
                "required": ["name", "target_type", "config"]
            }
        )

        self.add_command(
            name="create_target",
            func=self.create_target,
            description="""创建自定义 target (Agent 根据用户自然语言描述生成计算代码)

示例代码:
1. 未来N日收益率:
   def calc(data):
       return tools.data.get_returns(data, 'openw', periods=5, forward=True)

2. 未来波动率:
   def calc(data):
       close = tools.data.get_field(data, 'closew')
       ret = close.pct_change()
       return ret.shift(-5).rolling(5).std() * np.sqrt(252)

3. 最大回撤:
   def calc(data):
       close = tools.data.get_field(data, 'closew')
       future = close.shift(-20) / close.rolling(20).max().shift(-20) - 1
       return future

4. 涨跌方向:
   def calc(data):
       ret = tools.data.get_returns(data, 'openw', periods=1, forward=True)
       return (ret > 0).astype(int) - (ret < 0).astype(int)
""",
            args_schema={
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Target名称 (如 return_10d, vol_future_5d)"},
                    "description": {"type": "string", "description": "自然语言描述"},
                    "code": {"type": "string", "description": "计算代码，必须定义 def calc(data) 函数，返回 DataFrame(index=date, columns=symbols)"}
                },
                "required": ["name", "code"]
            }
        )

        self.add_command(
            name="delete_target",
            func=self.delete_target,
            description="删除自定义 target",
            args_schema={
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "Target名称"}
                },
                "required": ["name"]
            }
        )

        self.add_command(
            name="fields",
            func=self.get_data_fields,
            description="查看数据可用字段",
            args_schema={"type": "object", "properties": {}}
        )

        self.add_command(
            name="list",
            func=self.list_backtests,
            description="列出所有回测记录",
            args_schema={
                "type": "object",
                "properties": {
                    "factor_name": {"type": "string", "description": "按因子过滤"}
                }
            }
        )

        self.add_command(
            name="get",
            func=self.get_backtest,
            description="获取回测详情",
            args_schema={
                "type": "object",
                "properties": {"name": {"type": "string"}},
                "required": ["name"]
            }
        )

        self.add_command(
            name="delete",
            func=self.delete_backtest,
            description="删除回测记录",
            args_schema={
                "type": "object",
                "properties": {"name": {"type": "string"}},
                "required": ["name"]
            }
        )

        self.add_command(
            name="compare",
            func=self.compare_factors,
            description="对比多个因子",
            args_schema={
                "type": "object",
                "properties": {
                    "factor_names": {"type": "array", "items": {"type": "string"}},
                    "target": {"type": ["string", "object"], "description": "预测目标"},
                    "metric": {"type": "string", "default": "icir"}
                },
                "required": ["factor_names"]
            }
        )

        self.add_command(
            name="timeseries",
            func=self.run_timeseries,
            description="运行单品种时序回测",
            args_schema={
                "type": "object",
                "properties": {
                    "symbol": {"type": "string", "description": "品种代码 (如 RB, CU)"},
                    "factor_name": {"type": "string", "description": "因子名称 (作为信号)"},
                    "method": {"type": "string", "description": "信号转仓位方法: threshold, zscore, direct", "default": "threshold"},
                    "stop_loss": {"type": "number", "description": "止损比例 (如 0.02 表示2%)"},
                    "take_profit": {"type": "number", "description": "止盈比例 (如 0.05 表示5%)"},
                    "start_date": {"type": "string", "description": "开始日期"},
                    "end_date": {"type": "string", "description": "结束日期"},
                    "cost": {"type": "number", "description": "交易成本(单边)", "default": 0.0002},
                    "slippage": {"type": "number", "description": "滑点", "default": 0.0001},
                    "save": {"type": "boolean", "description": "是否保存结果", "default": True}
                },
                "required": ["symbol", "factor_name"]
            }
        )

        self.add_command(
            name="strategy",
            func=self.run_strategy,
            description="运行策略回测 (因子/信号 → 仓位 → 回测)",
            args_schema={
                "type": "object",
                "properties": {
                    "factor_name": {"type": "string", "description": "因子名称"},
                    "universe": {"type": "string", "description": "品种池"},
                    "method": {"type": "string", "description": "仓位方法: rank_long_short, quantile, zscore, threshold", "default": "rank_long_short"},
                    "long_pct": {"type": "number", "description": "做多比例", "default": 0.2},
                    "short_pct": {"type": "number", "description": "做空比例", "default": 0.2},
                    "weighting": {"type": "string", "description": "加权方式: equal, alpha, rank", "default": "equal"},
                    "normalize": {"type": "string", "description": "归一化: neutral, long_only", "default": "neutral"},
                    "max_weight": {"type": "number", "description": "单品种最大权重"},
                    "cost": {"type": "number", "description": "交易成本(单边)", "default": 0.0002},
                    "slippage": {"type": "number", "description": "滑点", "default": 0.0001},
                    "stop_loss": {"type": "number", "description": "止损比例"},
                    "take_profit": {"type": "number", "description": "止盈比例"},
                    "calc_ic": {"type": "boolean", "description": "是否计算IC", "default": True},
                    "start_date": {"type": "string", "description": "开始日期"},
                    "end_date": {"type": "string", "description": "结束日期"},
                    "save": {"type": "boolean", "description": "是否保存结果", "default": True}
                },
                "required": ["factor_name"]
            }
        )

    def get_data_fields(self) -> Dict[str, Any]:
        """
        获取数据可用字段（供 Agent 了解数据结构）
        """
        data = self.data_manager.load_data()
        fields = tools.data.get_fields(data)
        symbols = tools.data.get_symbols(data)

        # 字段分类
        field_info = {
            "openw": "加权开盘价 (主力)", "closew": "加权收盘价 (主力)",
            "highw": "加权最高价 (主力)", "loww": "加权最低价 (主力)",
            "open": "开盘价", "close": "收盘价", "high": "最高价", "low": "最低价",
            "prev_close": "前收盘价", "settlement": "结算价",
            "settlementw": "加权结算价", "prev_settlement": "前结算价",
            "volume": "成交量", "volume99": "主力成交量", "total_turnover": "成交额",
            "open_interest": "持仓量", "open_interest99": "主力持仓量",
            "limit_up": "涨停价", "limit_down": "跌停价",
            "dominant_id": "主力合约代码", "day_session_open": "日盘开盘价",
        }

        return {
            "success": True,
            "total_fields": len(fields),
            "total_symbols": len(symbols),
            "symbols": symbols,
            "fields": {f: field_info.get(f, "") for f in fields},
            "recommended": {
                "price": ["openw", "closew", "settlementw"],
                "volume": ["volume99", "open_interest99"],
            }
        }

    def list_targets(self) -> Dict[str, Any]:
        """列出所有可用 targets"""
        all_targets = {}

        # 预定义
        for name, info in PRESET_TARGETS.items():
            all_targets[name] = {**info, "source": "preset"}

        # 自定义
        for name, info in self._custom_targets.items():
            all_targets[name] = {**info, "source": "custom"}

        return {
            "success": True,
            "count": len(all_targets),
            "targets": all_targets,
            "usage": "run_backtest(factor_name='xxx', target='return_1d_open') 或 target={'type':'return', 'config':{...}}"
        }

    def save_target(
        self,
        name: str,
        target_type: str,
        config: Dict,
        description: str = ""
    ) -> Dict[str, Any]:
        """保存自定义 target (配置式)"""
        self._custom_targets[name] = {
            "description": description or f"自定义 {target_type}",
            "type": target_type,
            "config": config
        }
        self._save_targets()

        return {
            "success": True,
            "message": f"Target '{name}' 已保存",
            "target": self._custom_targets[name]
        }

    def create_target(
        self,
        name: str,
        code: str,
        description: str = ""
    ) -> Dict[str, Any]:
        """
        创建自定义 target (Agent 根据用户描述生成代码)

        用户可以用自然语言描述预测目标，Agent 自动生成计算代码。
        Target 会持久化保存，可在后续回测中使用。

        代码格式:
        ```python
        def calc(data):
            # data: 原始 MultiIndex DataFrame
            #       columns: (symbol, field) 如 ('RB', 'closew')
            #       index: DatetimeIndex
            # 返回: DataFrame (index=date, columns=symbols)

            # 可用工具:
            # - tools.data.get_field(data, 'closew') -> DataFrame(date x symbols)
            # - tools.data.get_returns(data, 'openw', periods=1, forward=True)
            # - np, pd 已导入

            close = tools.data.get_field(data, 'closew')
            return close.shift(-5) / close - 1  # 未来5日收益
        ```

        示例:
        - "未来10日收益率" -> tools.data.get_returns(data, 'openw', periods=10, forward=True)
        - "未来5日波动率" -> ret.shift(-5).rolling(5).std() * np.sqrt(252)
        - "未来最大回撤" -> 计算未来N日内的最大回撤
        """
        # 验证代码
        try:
            # 检查是否包含 calc 函数
            if 'def calc' not in code:
                return {"success": False, "message": "代码必须包含 def calc(data) 函数"}

            # 尝试编译
            compile(code, '<string>', 'exec')
        except SyntaxError as e:
            return {"success": False, "message": f"代码语法错误: {e}"}

        # 保存
        self._custom_targets[name] = {
            "description": description or f"自定义代码 target",
            "type": "code",
            "code": code
        }
        self._save_targets()

        return {
            "success": True,
            "message": f"Target '{name}' 已创建",
            "target": {"name": name, "description": description, "type": "code"}
        }

    def delete_target(self, name: str) -> Dict[str, Any]:
        """删除自定义 target"""
        if name in PRESET_TARGETS:
            return {"success": False, "message": f"'{name}' 是预定义 target，无法删除"}

        if name not in self._custom_targets:
            return {"success": False, "message": f"Target '{name}' 不存在"}

        del self._custom_targets[name]
        self._save_targets()

        return {"success": True, "message": f"Target '{name}' 已删除"}

    def _resolve_target(self, target: Union[str, Dict, None]) -> Dict:
        """解析 target 参数"""
        if target is None:
            # 默认: 1日开盘价收益率
            return {"type": "return", "config": {"price_field": "openw", "periods": 1}}

        if isinstance(target, str):
            # 预定义或自定义名称
            if target in PRESET_TARGETS:
                t = PRESET_TARGETS[target]
                return {"type": t["type"], "config": t["config"], "name": target}
            elif target in self._custom_targets:
                t = self._custom_targets[target]
                if t["type"] == "code":
                    return {"type": "code", "code": t["code"], "name": target}
                else:
                    return {"type": t["type"], "config": t["config"], "name": target}
            else:
                raise ValueError(f"未知 target: {target}")

        if isinstance(target, dict):
            # 直接配置
            return target

        raise ValueError(f"无效的 target 格式: {target}")

    def _calculate_target_values(self, data: pd.DataFrame, target: Dict) -> pd.DataFrame:
        """计算 target 值"""
        target_type = target.get("type", "return")
        config = target.get("config", {})

        if target_type == "return":
            price_field = config.get("price_field", "openw")
            periods = config.get("periods", 1)
            log_return = config.get("log_return", False)

            return tools.data.get_returns(
                data,
                price_field=price_field,
                periods=periods,
                forward=True,
                log_return=log_return
            )

        elif target_type == "volatility":
            price_field = config.get("price_field", "closew")
            window = config.get("window", 5)

            price = tools.data.get_field(data, price_field)
            returns = price.pct_change()
            # 未来波动率: shift(-window) 后计算
            future_vol = returns.shift(-window).rolling(window).std() * np.sqrt(252)
            return future_vol

        elif target_type == "direction":
            price_field = config.get("price_field", "openw")
            periods = config.get("periods", 1)
            threshold = config.get("threshold", 0.0)

            returns = tools.data.get_returns(data, price_field, periods, forward=True)
            direction = pd.DataFrame(0, index=returns.index, columns=returns.columns)
            direction[returns > threshold] = 1
            direction[returns < -threshold] = -1
            return direction

        elif target_type == "code":
            # 代码式 target
            code = target.get("code", "")
            if not code:
                raise ValueError("代码式 target 缺少 code")

            # 执行代码
            local_vars = {"tools": tools, "pd": pd, "np": np}
            exec(code, local_vars)

            if "calc" not in local_vars:
                raise ValueError("代码中未定义 calc 函数")

            calc_func = local_vars["calc"]
            return calc_func(data)

        else:
            raise ValueError(f"未知 target 类型: {target_type}")

    def list_universes(self) -> Dict[str, Any]:
        """列出可用品种池"""
        universes = tools.universe.list()

        result = {"preset": {}, "custom": {}}
        for name, info in universes.get("preset", {}).items():
            result["preset"][name] = {
                "name": info["name"],
                "description": info["description"],
                "count": len(info["symbols"]),
                "symbols": info["symbols"]
            }
        for name, info in universes.get("custom", {}).items():
            result["custom"][name] = {
                "name": info.get("name", name),
                "description": info.get("description", ""),
                "count": len(info.get("symbols", [])),
                "symbols": info.get("symbols", [])
            }

        return {"success": True, "universes": result}

    def get_symbol_stats(self, universe: str = None) -> Dict[str, Any]:
        """获取品种数据统计"""
        data = self.data_manager.load_data()

        symbols = None
        if universe:
            symbols = tools.universe.get(universe)

        stats_df = tools.universe.get_symbol_stats(data, symbols=symbols)

        return {
            "success": True,
            "universe": universe or "all",
            "count": len(stats_df),
            "stats": stats_df.to_dict('records') if len(stats_df) > 0 else []
        }

    def run_backtest(
        self,
        factor_name: str,
        target: Union[str, Dict] = None,
        universe: str = None,
        symbols: List[str] = None,
        min_days: int = 0,
        min_valid_ratio: float = 0.0,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        n_groups: int = 5,
        long_groups: List[int] = None,
        short_groups: List[int] = None,
        leverage: float = 1.0,
        cost: float = 0.0,
        slippage: float = 0.0001,
        ic_method: str = "spearman",
        rf: float = 0.0,
        save: bool = True
    ) -> Dict[str, Any]:
        """
        运行因子回测

        品种筛选逻辑:
        1. 如果指定 symbols，直接使用
        2. 如果指定 universe，从品种池获取
        3. 取因子和收益率的品种交集
        4. 按 min_days 和 min_valid_ratio 筛选

        时间对齐 (避免数据泄露):
        - factor[t]: t 日收盘后计算
        - target[t]: t+1 日及之后的值
        - factor[t] 对应 target[t+1]

        Args:
            factor_name: 因子名称
            target: 预测目标
            universe: 品种池名称 (black, energy, agriculture 等)
            symbols: 直接指定品种列表 (优先级高于 universe)
            min_days: 品种最少有效天数
            min_valid_ratio: 品种最小有效比例
            start_date: 开始日期
            end_date: 结束日期
            n_groups: 分组数量
            cost: 交易成本(单边)
            save: 是否保存结果
        """
        # 1. 解析 target
        try:
            target_info = self._resolve_target(target)
        except ValueError as e:
            return {"success": False, "message": str(e)}

        # 2. 获取因子
        factor_info = tools.workspace.get('factor', factor_name)
        if factor_info is None:
            return {"success": False, "message": f"因子不存在: {factor_name}"}

        factor_values = tools.workspace.load_values('factor', factor_name)
        if factor_values is None:
            return {"success": False, "message": f"因子 '{factor_name}' 无计算值"}

        # 3. 加载数据
        start_date = tools.parse.date(start_date) if start_date else None
        end_date = tools.parse.date(end_date) if end_date else None
        data = self.data_manager.load_data(start_date=start_date, end_date=end_date)

        # 4. 计算 target 值
        try:
            target_values = self._calculate_target_values(data, target_info)
        except Exception as e:
            return {"success": False, "message": f"Target 计算失败: {e}"}

        # 5. 时间对齐 (关键! 避免数据泄露)
        # factor[t] 对应 target[t+1]
        factor_shifted = factor_values.shift(1)

        # 6. 品种池筛选 (新增!)
        # 使用 universe.align_to_universe 获取有效品种并对齐
        factor_aligned, target_aligned, valid_symbols = tools.universe.align_to_universe(
            factor_shifted,
            target_values,
            symbols=symbols,
            universe=universe,
            min_days=min_days,
            min_valid_ratio=min_valid_ratio
        )

        if factor_aligned is None or len(valid_symbols) == 0:
            return {"success": False, "message": "无有效品种"}

        # 去掉全为 NaN 的行
        valid_mask = factor_aligned.notna().any(axis=1) & target_aligned.notna().any(axis=1)
        factor_aligned = factor_aligned[valid_mask]
        target_aligned = target_aligned[valid_mask]

        if len(factor_aligned) < 20:
            return {"success": False, "message": f"数据量不足: {len(factor_aligned)} 天"}

        # 自动调整分组数（品种太少时）
        if len(valid_symbols) < n_groups:
            n_groups = max(2, len(valid_symbols))

        # 6. 计算指标
        try:
            ic_series = tools.calc.ic(factor_aligned, target_aligned, method=ic_method)
            ic_stats = tools.calc.ic_summary(ic_series)

            group_returns = tools.calc.quantile_returns(factor_aligned, target_aligned, n_groups)
            ls_returns = tools.calc.long_short_returns(
                factor_aligned, target_aligned, n_groups,
                long_groups=long_groups,
                short_groups=short_groups,
                leverage=leverage
            )

            # 扣除成本 (仅对 return 类型)
            if target_info.get("type") == "return" and (cost > 0 or slippage > 0):
                ls_returns = ls_returns - (cost + slippage) * 2  # 双边

            ls_performance = tools.calc.performance_summary(ls_returns, rf=rf)

        except Exception as e:
            return {"success": False, "message": f"计算失败: {e}"}

        # 7. 汇总结果
        target_name = target_info.get("name", f"{target_info['type']}_{target_info['config']}")
        result = {
            "success": True,
            "factor_name": factor_name,
            "target": target_name if isinstance(target_name, str) else str(target_info),
            "config": {
                "target_type": target_info["type"],
                "target_config": target_info["config"],
                "universe": universe,
                "n_symbols": len(valid_symbols),
                "symbols": valid_symbols,
                "min_days": min_days,
                "min_valid_ratio": min_valid_ratio,
                "n_groups": n_groups,
                "long_groups": long_groups or [n_groups],
                "short_groups": short_groups or [1],
                "leverage": leverage,
                "cost": cost,
                "slippage": slippage,
                "ic_method": ic_method,
                "rf": rf,
                "date_range": f"{factor_aligned.index[0].strftime('%Y%m%d')}~{factor_aligned.index[-1].strftime('%Y%m%d')}",
                "n_days": len(factor_aligned)
            },
            "ic": ic_stats,
            "group_returns": {
                f"group_{g}": {
                    "mean": group_returns[g].mean(),
                    "cumulative": (1 + group_returns[g].dropna()).prod() - 1
                }
                for g in range(1, n_groups + 1)
            },
            "long_short": ls_performance,
            "spread": (
                group_returns[long_groups or [n_groups]].mean(axis=1).mean() -
                group_returns[short_groups or [1]].mean(axis=1).mean()
            ),
            "data": {
                "ic_series": ic_series,
                "group_returns": group_returns,
                "ls_returns": ls_returns
            }
        }

        # 8. 保存
        if save:
            backtest_name = f"{factor_name}_bt_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

            tools.workspace.create(
                item_type='backtest',
                name=backtest_name,
                description=f"{factor_name} vs {target_name} ({result['config']['date_range']})",
                code="",
                category="factor_backtest",
                metadata={
                    "factor_name": factor_name,
                    "target": target_name,
                    "config": result['config'],
                    "ic": result['ic'],
                    "spread": result['spread'],
                    "long_short_sharpe": result['long_short']['sharpe']
                }
            )

            tools.workspace.save_values('backtest', backtest_name, ic_series.to_frame('ic'), label='ic_series')
            tools.workspace.save_values('backtest', backtest_name, group_returns, label='group_returns')
            tools.workspace.save_values('backtest', backtest_name, ls_returns.to_frame('ls_returns'), label='ls_returns')

            result['backtest_name'] = backtest_name

        return result

    def list_backtests(self, factor_name: str = None) -> Dict[str, Any]:
        """列出所有回测记录"""
        backtests = tools.workspace.list('backtest')

        formatted = []
        for bt_summary in backtests:
            bt = tools.workspace.get('backtest', bt_summary['name']) or bt_summary

            if factor_name and bt.get('factor_name') != factor_name:
                continue

            formatted.append({
                "name": bt['name'],
                "factor": bt.get('factor_name', ''),
                "target": bt.get('target', ''),
                "date_range": bt.get('config', {}).get('date_range', ''),
                "icir": round(bt.get('ic', {}).get('icir', 0), 3),
                "spread": round(bt.get('spread', 0), 6),
                "sharpe": round(bt.get('long_short_sharpe', 0), 3),
            })

        return {"success": True, "count": len(formatted), "backtests": formatted}

    def get_backtest(self, name: str) -> Dict[str, Any]:
        """获取回测详情"""
        bt_info = tools.workspace.get('backtest', name)
        if bt_info is None:
            return {"success": False, "message": f"回测不存在: {name}"}

        ic_series = tools.workspace.load_values('backtest', name, label='ic_series')
        group_returns = tools.workspace.load_values('backtest', name, label='group_returns')
        ls_returns = tools.workspace.load_values('backtest', name, label='ls_returns')

        return {
            "success": True,
            **bt_info,
            "data": {"ic_series": ic_series, "group_returns": group_returns, "ls_returns": ls_returns}
        }

    def delete_backtest(self, name: str) -> Dict[str, Any]:
        """删除回测记录"""
        if tools.workspace.delete('backtest', name):
            return {"success": True, "message": f"已删除: {name}"}
        return {"success": False, "message": f"回测不存在: {name}"}

    def compare_factors(
        self,
        factor_names: List[str],
        target: Union[str, Dict] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        metric: str = "icir"
    ) -> Dict[str, Any]:
        """对比多个因子"""
        results = []

        for factor_name in factor_names:
            bt_result = self.run_backtest(
                factor_name=factor_name,
                target=target,
                start_date=start_date,
                end_date=end_date,
                save=False
            )

            if bt_result['success']:
                results.append({
                    "factor": factor_name,
                    "ic_mean": round(bt_result['ic'].get('ic_mean', 0), 4),
                    "icir": round(bt_result['ic'].get('icir', 0), 3),
                    "spread": round(bt_result['spread'], 6),
                    "sharpe": round(bt_result['long_short'].get('sharpe', 0), 3),
                    "max_drawdown": round(bt_result['long_short'].get('max_drawdown', 0), 4),
                })
            else:
                results.append({"factor": factor_name, "error": bt_result.get('message')})

        valid = [r for r in results if 'error' not in r]
        if metric in ['icir', 'sharpe', 'spread']:
            valid = sorted(valid, key=lambda x: x.get(metric, 0), reverse=True)

        return {
            "success": True,
            "target": str(target or "return_1d_open"),
            "comparison": valid,
            "errors": [r for r in results if 'error' in r]
        }

    def quick_report(self, factor_name: str, target: Union[str, Dict] = None) -> str:
        """生成快速报告"""
        result = self.run_backtest(factor_name, target=target, save=False)

        if not result['success']:
            return f"回测失败: {result.get('message')}"

        ic = result['ic']
        ls = result['long_short']
        config = result['config']

        report = f"""
=== {factor_name} 因子回测报告 ===

[Target]
{result['target']}

[配置]
日期范围: {config['date_range']}
交易天数: {config['n_days']}
分组数: {config['n_groups']}
交易成本: {config['cost']*100:.2f}%

[IC 分析]
IC 均值: {ic.get('ic_mean', 0):.4f}
ICIR: {ic.get('icir', 0):.3f}
IC > 0: {ic.get('ic_positive_ratio', 0):.2%}
t统计量: {ic.get('t_stat', 0):.3f}
p值: {ic.get('p_value', 1):.4f}

[分组收益]
"""
        for g in range(1, config['n_groups'] + 1):
            gr = result['group_returns'].get(f'group_{g}', {})
            report += f"  Group {g}: 均值 {gr.get('mean', 0):.4%}, 累计 {gr.get('cumulative', 0):.2%}\n"

        report += f"""
多空价差: {result['spread']:.6f}

[多空绩效]
年化收益: {ls.get('annual_return', 0):.2%}
夏普比率: {ls.get('sharpe', 0):.3f}
最大回撤: {ls.get('max_drawdown', 0):.2%}
胜率: {ls.get('win_rate', 0):.2%}
"""
        return report

    def run_timeseries(
        self,
        symbol: str,
        factor_name: str,
        method: str = "threshold",
        stop_loss: float = None,
        take_profit: float = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        cost: float = 0.0002,
        slippage: float = 0.0001,
        save: bool = True
    ) -> Dict[str, Any]:
        """
        运行单品种时序回测

        Args:
            symbol: 品种代码 (如 RB, CU)
            factor_name: 因子名称 (作为交易信号)
            method: 信号转仓位方法
                - threshold: 信号>0做多，<0做空
                - zscore: 按zscore标准化
                - direct: 直接使用信号值
            stop_loss: 止损比例 (如 0.02 表示2%)
            take_profit: 止盈比例 (如 0.05 表示5%)
            start_date: 开始日期
            end_date: 结束日期
            cost: 交易成本 (单边)
            save: 是否保存结果
        """
        # 1. 获取因子值
        factor_info = tools.workspace.get('factor', factor_name)
        if factor_info is None:
            return {"success": False, "message": f"因子不存在: {factor_name}"}

        factor_values = tools.workspace.load_values('factor', factor_name)
        if factor_values is None:
            return {"success": False, "message": f"因子 '{factor_name}' 无计算值"}

        # 2. 检查品种是否存在
        if symbol not in factor_values.columns:
            available = list(factor_values.columns[:10])
            return {"success": False, "message": f"品种 {symbol} 不在因子数据中。可用: {available}..."}

        # 3. 加载价格数据
        start_date_parsed = tools.parse.date(start_date) if start_date else None
        end_date_parsed = tools.parse.date(end_date) if end_date else None
        data = self.data_manager.load_data(
            symbols=[symbol],
            start_date=start_date_parsed,
            end_date=end_date_parsed
        )

        # 提取价格 (单品种转为 DataFrame)
        # 后复权价格 (用于计算价差) 和 原始价格 (用于分母)
        prices = tools.data.get_field(data, 'closew')[[symbol]]
        raw_prices = tools.data.get_field(data, 'close')[[symbol]]

        # 4. 获取 alpha (单品种)
        alpha = factor_values[[symbol]]

        # 对齐
        common_idx = prices.index.intersection(alpha.index)
        if len(common_idx) < 20:
            return {"success": False, "message": f"数据量不足: {len(common_idx)} 天"}

        prices = prices.loc[common_idx]
        raw_prices = raw_prices.loc[common_idx]
        alpha = alpha.loc[common_idx]

        # 5. 运行回测 (使用统一 backtest 模块)
        try:
            result = tools.backtest.backtest(
                alpha=alpha,
                prices=prices,
                raw_prices=raw_prices,
                method=method,
                threshold_long=0,
                threshold_short=0,
                normalize='none',
                cost=cost,
                slippage=slippage,
                stop_loss=stop_loss,
                take_profit=take_profit,
            )
        except Exception as e:
            return {"success": False, "message": f"回测失败: {e}"}

        # 6. 构建结果
        backtest_result = {
            "success": True,
            "type": "timeseries",
            "symbol": symbol,
            "factor_name": factor_name,
            "config": {
                "method": method,
                "stop_loss": stop_loss,
                "take_profit": take_profit,
                "cost": cost,
                "slippage": slippage,
                "date_range": f"{common_idx[0].strftime('%Y%m%d')}~{common_idx[-1].strftime('%Y%m%d')}",
                "n_days": len(common_idx)
            },
            "stats": {
                "total_return": result.total_return,
                "annual_return": result.annual_return,
                "sharpe": result.sharpe,
                "max_drawdown": result.max_drawdown,
                "calmar": result.calmar,
                "win_rate": result.win_rate,
                "profit_factor": result.profit_factor,
                "n_trades": result.n_trades,
                "turnover": result.turnover,
            }
        }

        # 7. 保存结果
        if save:
            bt_name = f"{symbol}_{factor_name}_ts_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

            tools.workspace.create(
                item_type='backtest',
                name=bt_name,
                description=f"{symbol} 时序回测: {factor_name} ({method})",
                category='timeseries_backtest',
                metadata={
                    "symbol": symbol,
                    "factor_name": factor_name,
                    "method": method,
                    **backtest_result['stats']
                }
            )

            # 保存权益曲线
            equity_df = result.equity_curve.to_frame(name='equity')
            positions_df = result.positions
            tools.workspace.save_values('backtest', bt_name, equity_df, 'equity_curve')
            tools.workspace.save_values('backtest', bt_name, positions_df, 'positions')

            backtest_result['backtest_name'] = bt_name

        return backtest_result

    def run_strategy(
        self,
        factor_name: str,
        universe: str = None,
        method: str = "rank_long_short",
        long_pct: float = 0.2,
        short_pct: float = 0.2,
        weighting: str = "equal",
        normalize: str = "neutral",
        max_weight: float = None,
        cost: float = 0.0002,
        slippage: float = 0.0001,
        stop_loss: float = None,
        take_profit: float = None,
        calc_ic: bool = True,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        save: bool = True
    ) -> Dict[str, Any]:
        """
        运行策略回测 (因子 → 仓位 → 回测)

        与 run_backtest (因子分析) 不同，这里是真正的策略回测:
        - 根据因子生成每日仓位
        - 计算策略收益、夏普、回撤等

        Args:
            factor_name: 因子名称
            universe: 品种池
            method: 仓位生成方法
                - rank_long_short: 截面排名多空
                - quantile: 截面分组
                - zscore: 截面标准化
                - threshold: 阈值法
            long_pct: 做多比例
            short_pct: 做空比例
            weighting: 加权方式 (equal/alpha/rank)
            normalize: 归一化 (neutral/long_only/none)
            max_weight: 单品种最大权重
            cost: 交易成本
            stop_loss: 止损
            take_profit: 止盈
            calc_ic: 是否计算IC
            start_date: 开始日期
            end_date: 结束日期
            save: 是否保存
        """
        # 1. 获取因子
        factor_info = tools.workspace.get('factor', factor_name)
        if factor_info is None:
            return {"success": False, "message": f"因子不存在: {factor_name}"}

        factor_values = tools.workspace.load_values('factor', factor_name)
        if factor_values is None:
            return {"success": False, "message": f"因子 '{factor_name}' 无计算值"}

        # 2. 加载价格数据
        start_date_parsed = tools.parse.date(start_date) if start_date else None
        end_date_parsed = tools.parse.date(end_date) if end_date else None
        data = self.data_manager.load_data(
            start_date=start_date_parsed,
            end_date=end_date_parsed
        )
        # 后复权价格 (用于计算价差) 和 原始价格 (用于分母)
        prices = tools.data.get_field(data, 'closew')
        raw_prices = tools.data.get_field(data, 'close')

        # 3. 获取品种池
        symbols = None
        if universe:
            symbols = tools.universe.get(universe)

        # 4. 运行回测
        try:
            result = tools.backtest.backtest(
                alpha=factor_values,
                prices=prices,
                raw_prices=raw_prices,
                universe=symbols,
                method=method,
                long_pct=long_pct,
                short_pct=short_pct,
                weighting=weighting,
                normalize=normalize,
                max_weight=max_weight,
                cost=cost,
                slippage=slippage,
                stop_loss=stop_loss,
                take_profit=take_profit,
                calc_ic=calc_ic,
            )
        except Exception as e:
            return {"success": False, "message": f"回测失败: {e}"}

        # 5. 构建结果
        config = result.config
        backtest_result = {
            "success": True,
            "type": "strategy",
            "factor_name": factor_name,
            "config": {
                "universe": universe,
                "method": method,
                "long_pct": long_pct,
                "short_pct": short_pct,
                "weighting": weighting,
                "normalize": normalize,
                "max_weight": max_weight,
                "cost": cost,
                "slippage": slippage,
                "stop_loss": stop_loss,
                "take_profit": take_profit,
                "n_days": config.get('n_days'),
                "n_symbols": config.get('n_symbols'),
            },
            "performance": result.summary(),
        }

        # 6. 保存
        if save:
            bt_name = f"{factor_name}_strategy_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

            tools.workspace.create(
                item_type='backtest',
                name=bt_name,
                description=f"策略回测: {factor_name} ({method})",
                category='strategy_backtest',
                metadata={
                    "factor_name": factor_name,
                    "method": method,
                    "sharpe": result.sharpe,
                    "annual_return": result.annual_return,
                    "max_drawdown": result.max_drawdown,
                }
            )

            # 保存数据
            equity_df = result.equity_curve.to_frame(name='equity')
            tools.workspace.save_values('backtest', bt_name, equity_df, 'equity_curve')
            tools.workspace.save_values('backtest', bt_name, result.positions, 'positions')

            backtest_result['backtest_name'] = bt_name

        return backtest_result
