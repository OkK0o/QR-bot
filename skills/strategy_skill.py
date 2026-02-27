"""
策略管理Skill - 因子组合与策略回测
"""

import os
from typing import List, Optional, Dict, Any, Union
from datetime import datetime

import pandas as pd
import numpy as np

from .base_skill import BaseSkill
from core.data import DataManager
import tools


# 策略代码模板
STRATEGY_TEMPLATE = '''"""
策略: {name}
描述: {description}
类型: {strategy_type}
创建时间: {created_at}
"""

import pandas as pd
import numpy as np
from typing import Dict
import tools


def generate_signal(data: pd.DataFrame, factors: Dict[str, pd.DataFrame]) -> pd.DataFrame:
    """
    生成交易信号

    Args:
        data: 原始数据 MultiIndex DataFrame
        factors: 因子字典 {{factor_name: factor_values}}

    Returns:
        DataFrame: index=日期, columns=品种, values=信号 (1=多, -1=空, 0=无)
    """
{code}
'''


class StrategySkill(BaseSkill):
    """
    策略管理技能

    命令：
    - create: 创建策略
    - backtest: 策略回测
    - list: 列出所有策略
    - get: 获取策略详情
    - delete: 删除策略
    - combine: 组合多个因子创建策略
    """

    def __init__(self, data_manager: DataManager):
        super().__init__(
            name="strategy",
            description="策略管理 - 创建策略、组合因子、策略回测"
        )
        self.data_manager = data_manager
        self.register_commands()

    def register_commands(self):
        """注册子命令"""

        self.add_command(
            name="create",
            func=self.create_strategy,
            description="创建策略",
            args_schema={
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "策略名称"},
                    "description": {"type": "string", "description": "策略描述"},
                    "strategy_type": {"type": "string", "description": "策略类型: single_factor, multi_factor, custom"},
                    "config": {"type": "object", "description": "策略配置"}
                },
                "required": ["name", "description"]
            }
        )

        self.add_command(
            name="combine",
            func=self.combine_factors,
            description="组合多个因子创建策略",
            args_schema={
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "策略名称"},
                    "factors": {"type": "array", "items": {"type": "object"}, "description": "因子配置列表"},
                    "method": {"type": "string", "description": "组合方法: equal_weight, ic_weight, custom_weight"},
                    "top_n": {"type": "integer", "description": "选取前N个品种做多"},
                    "bottom_n": {"type": "integer", "description": "选取后N个品种做空"}
                },
                "required": ["name", "factors"]
            }
        )

        self.add_command(
            name="backtest",
            func=self.backtest_strategy,
            description="策略回测",
            args_schema={
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "策略名称"},
                    "start_date": {"type": "string", "description": "开始日期"},
                    "end_date": {"type": "string", "description": "结束日期"},
                    "initial_capital": {"type": "number", "description": "初始资金"},
                    "cost": {"type": "number", "description": "交易成本(单边)"},
                    "save": {"type": "boolean", "description": "是否保存结果"}
                },
                "required": ["name"]
            }
        )

        self.add_command(
            name="list",
            func=self.list_strategies,
            description="列出所有策略",
            args_schema={
                "type": "object",
                "properties": {
                    "strategy_type": {"type": "string", "description": "按类型过滤"}
                }
            }
        )

        self.add_command(
            name="get",
            func=self.get_strategy,
            description="获取策略详情",
            args_schema={
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "策略名称"}
                },
                "required": ["name"]
            }
        )

        self.add_command(
            name="delete",
            func=self.delete_strategy,
            description="删除策略",
            args_schema={
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "策略名称"}
                },
                "required": ["name"]
            }
        )

    def create_strategy(
        self,
        name: str,
        description: str,
        strategy_type: str = "custom",
        config: Dict = None
    ) -> Dict[str, Any]:
        """
        创建策略

        Args:
            name: 策略名称
            description: 策略描述
            strategy_type: 策略类型 (single_factor, multi_factor, custom)
            config: 策略配置
        """
        # 检查是否已存在
        if tools.workspace.get('strategy', name):
            return {"success": False, "message": f"策略 '{name}' 已存在"}

        config = config or {}
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # 生成默认代码
        if strategy_type == "single_factor":
            code = self._generate_single_factor_code(config)
        elif strategy_type == "multi_factor":
            code = self._generate_multi_factor_code(config)
        else:
            code = '''    # 自定义策略逻辑
    # TODO: 实现信号生成
    close = tools.data.get_field(data, 'closew')
    signal = pd.DataFrame(0, index=close.index, columns=close.columns)
    return signal'''

        # 生成完整代码
        code_content = STRATEGY_TEMPLATE.format(
            name=name,
            description=description,
            strategy_type=strategy_type,
            created_at=created_at,
            code=code
        )

        # 验证代码
        validation = tools.code.validate(code_content)
        if not validation['valid']:
            return {"success": False, "message": f"代码验证失败: {validation['error']}"}

        # 创建策略
        try:
            item_dir = tools.workspace.create(
                item_type='strategy',
                name=name,
                description=description,
                code=code_content,
                category=strategy_type,
                metadata={
                    "strategy_type": strategy_type,
                    "config": config
                }
            )

            return {
                "success": True,
                "name": name,
                "description": description,
                "strategy_type": strategy_type,
                "path": item_dir
            }

        except Exception as e:
            return {"success": False, "message": str(e)}

    def _generate_single_factor_code(self, config: Dict) -> str:
        """生成单因子策略代码"""
        factor_name = config.get('factor_name', 'momentum_20d')
        top_n = config.get('top_n', 5)
        bottom_n = config.get('bottom_n', 5)

        return f'''    # 单因子策略: {factor_name}
    factor = factors.get('{factor_name}')
    if factor is None:
        raise ValueError("因子 '{factor_name}' 未提供")

    signal = pd.DataFrame(0, index=factor.index, columns=factor.columns)

    for date in factor.index:
        row = factor.loc[date].dropna()
        if len(row) < {top_n + bottom_n}:
            continue

        # 排序: 值大的做多，值小的做空
        sorted_symbols = row.sort_values()
        long_symbols = sorted_symbols.tail({top_n}).index
        short_symbols = sorted_symbols.head({bottom_n}).index

        signal.loc[date, long_symbols] = 1
        signal.loc[date, short_symbols] = -1

    return signal'''

    def _generate_multi_factor_code(self, config: Dict) -> str:
        """生成多因子策略代码"""
        factor_weights = config.get('factor_weights', {})
        top_n = config.get('top_n', 5)
        bottom_n = config.get('bottom_n', 5)

        weights_str = str(factor_weights)

        return f'''    # 多因子策略
    weights = {weights_str}

    # 计算综合因子
    combined = None
    for factor_name, weight in weights.items():
        factor = factors.get(factor_name)
        if factor is None:
            continue

        # 标准化
        factor_norm = tools.stat.cs_zscore(factor)

        if combined is None:
            combined = factor_norm * weight
        else:
            # 对齐后加权
            combined, factor_norm = tools.data.align(combined, factor_norm)
            combined = combined + factor_norm * weight

    if combined is None:
        raise ValueError("无有效因子")

    signal = pd.DataFrame(0, index=combined.index, columns=combined.columns)

    for date in combined.index:
        row = combined.loc[date].dropna()
        if len(row) < {top_n + bottom_n}:
            continue

        sorted_symbols = row.sort_values()
        long_symbols = sorted_symbols.tail({top_n}).index
        short_symbols = sorted_symbols.head({bottom_n}).index

        signal.loc[date, long_symbols] = 1
        signal.loc[date, short_symbols] = -1

    return signal'''

    def combine_factors(
        self,
        name: str,
        factors: List[Dict],
        method: str = "equal_weight",
        top_n: int = 5,
        bottom_n: int = 5
    ) -> Dict[str, Any]:
        """
        组合多个因子创建策略

        Args:
            name: 策略名称
            factors: 因子配置列表 [{"name": "momentum_20d", "weight": 0.5}, ...]
            method: 组合方法 (equal_weight, ic_weight, custom_weight)
            top_n: 做多数量
            bottom_n: 做空数量
        """
        # 验证因子存在
        factor_names = []
        for f in factors:
            factor_name = f.get('name')
            if not tools.workspace.get('factor', factor_name):
                return {"success": False, "message": f"因子 '{factor_name}' 不存在"}
            factor_names.append(factor_name)

        # 计算权重
        if method == "equal_weight":
            weight = 1.0 / len(factors)
            factor_weights = {f['name']: weight for f in factors}
        elif method == "custom_weight":
            factor_weights = {f['name']: f.get('weight', 1.0) for f in factors}
            # 归一化
            total = sum(factor_weights.values())
            factor_weights = {k: v/total for k, v in factor_weights.items()}
        else:
            # ic_weight: 需要先回测计算 IC
            factor_weights = {f['name']: 1.0/len(factors) for f in factors}

        description = f"多因子策略: {', '.join(factor_names)} ({method})"

        return self.create_strategy(
            name=name,
            description=description,
            strategy_type="multi_factor",
            config={
                "factor_weights": factor_weights,
                "method": method,
                "top_n": top_n,
                "bottom_n": bottom_n
            }
        )

    def backtest_strategy(
        self,
        name: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        initial_capital: float = 1000000,
        cost: float = 0.0001,
        save: bool = True
    ) -> Dict[str, Any]:
        """
        策略回测

        时间对齐 (避免数据泄露):
        - signal[t]: t 日收盘后生成
        - 交易: t+1 日开盘执行
        - 收益: open[t+2] / open[t+1] - 1

        Args:
            name: 策略名称
            start_date: 开始日期
            end_date: 结束日期
            initial_capital: 初始资金
            cost: 交易成本(单边)
            save: 是否保存结果
        """
        # 1. 获取策略信息
        strategy_info = tools.workspace.get('strategy', name)
        if strategy_info is None:
            return {"success": False, "message": f"策略不存在: {name}"}

        # 2. 加载数据
        start_date = tools.parse.date(start_date) if start_date else None
        end_date = tools.parse.date(end_date) if end_date else None
        data = self.data_manager.load_data(start_date=start_date, end_date=end_date)

        # 3. 加载所需因子
        config = strategy_info.get('config', {})
        factors_dict = {}

        # 收集所有需要的因子名称
        factor_names_to_load = set()

        # 多因子策略: 从 factor_weights 获取
        factor_weights = config.get('factor_weights', {})
        factor_names_to_load.update(factor_weights.keys())

        # 单因子策略: 从 factor_name 获取
        if config.get('factor_name'):
            factor_names_to_load.add(config['factor_name'])

        # 加载所有因子
        for factor_name in factor_names_to_load:
            factor_values = tools.workspace.load_values('factor', factor_name)
            if factor_values is None:
                return {"success": False, "message": f"因子 '{factor_name}' 无计算值"}
            factors_dict[factor_name] = factor_values

        # 4. 执行策略代码生成信号
        try:
            code = tools.workspace.load_code('strategy', name)
            exec_globals = tools.code.execute(code)
            generate_signal = exec_globals['generate_signal']
            signal = generate_signal(data, factors_dict)
        except Exception as e:
            return {"success": False, "message": f"信号生成失败: {e}"}

        # 5. 计算收益 (时间对齐)
        returns = tools.data.get_returns(data, price_field='openw', periods=1, forward=True, cost=0)

        # 信号[t] 对应 收益[t+1] (t日收盘看信号，t+1开盘建仓，t+2开盘平仓)
        signal_shifted = signal.shift(1)
        signal_aligned, returns_aligned = tools.data.align(signal_shifted, returns)

        # 去掉 NaN
        valid_mask = signal_aligned.notna().any(axis=1) & returns_aligned.notna().any(axis=1)
        signal_aligned = signal_aligned[valid_mask]
        returns_aligned = returns_aligned[valid_mask]

        if len(signal_aligned) < 10:
            return {"success": False, "message": f"数据量不足: {len(signal_aligned)} 天"}

        # 6. 计算策略收益
        try:
            # 每日收益 = sum(signal * returns) / sum(abs(signal))
            # 即等权持仓的平均收益
            daily_pnl = (signal_aligned * returns_aligned).sum(axis=1)
            position_count = signal_aligned.abs().sum(axis=1).replace(0, np.nan)
            strategy_returns = daily_pnl / position_count

            # 扣除交易成本 (换手)
            turnover = signal_aligned.diff().abs().sum(axis=1) / 2
            turnover_rate = turnover / position_count.shift(1).fillna(1)
            strategy_returns = strategy_returns - turnover_rate * cost * 2

            strategy_returns = strategy_returns.dropna()

            # 计算绩效
            performance = tools.calc.performance_summary(strategy_returns)

            # 净值曲线
            nav = (1 + strategy_returns).cumprod()

        except Exception as e:
            return {"success": False, "message": f"收益计算失败: {e}"}

        # 7. 汇总结果
        result = {
            "success": True,
            "strategy_name": name,
            "config": {
                "start_date": str(signal_aligned.index[0].date()),
                "end_date": str(signal_aligned.index[-1].date()),
                "n_days": len(signal_aligned),
                "initial_capital": initial_capital,
                "cost": cost
            },
            "performance": performance,
            "statistics": {
                "avg_position_count": position_count.mean(),
                "avg_turnover_rate": turnover_rate.mean(),
                "total_trades": int(turnover.sum())
            },
            "data": {
                "returns": strategy_returns,
                "nav": nav,
                "signal": signal_aligned
            }
        }

        # 8. 保存结果
        if save:
            backtest_name = f"{name}_bt_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

            tools.workspace.create(
                item_type='backtest',
                name=backtest_name,
                description=f"{name} 策略回测 ({result['config']['start_date']}~{result['config']['end_date']})",
                code="",
                category="strategy_backtest",
                metadata={
                    "strategy_name": name,
                    "config": result['config'],
                    "performance": {k: float(v) if isinstance(v, (int, float, np.floating)) else v
                                   for k, v in performance.items()},
                    "statistics": result['statistics']
                }
            )

            tools.workspace.save_values('backtest', backtest_name, strategy_returns.to_frame('returns'), label='returns')
            tools.workspace.save_values('backtest', backtest_name, nav.to_frame('nav'), label='nav')

            result['backtest_name'] = backtest_name

        return result

    def list_strategies(self, strategy_type: str = None) -> Dict[str, Any]:
        """列出所有策略"""
        strategies = tools.workspace.list('strategy')

        if strategy_type:
            strategies = [s for s in strategies if s.get('category') == strategy_type]

        return {
            "success": True,
            "count": len(strategies),
            "strategies": strategies
        }

    def get_strategy(self, name: str) -> Dict[str, Any]:
        """获取策略详情"""
        strategy_info = tools.workspace.get('strategy', name)
        if strategy_info is None:
            return {"success": False, "message": f"策略不存在: {name}"}

        code = tools.workspace.load_code('strategy', name)

        return {
            "success": True,
            **strategy_info,
            "code": code
        }

    def delete_strategy(self, name: str) -> Dict[str, Any]:
        """删除策略"""
        if tools.workspace.delete('strategy', name):
            return {"success": True, "message": f"已删除: {name}"}
        return {"success": False, "message": f"策略不存在: {name}"}

    def quick_report(self, name: str) -> str:
        """生成策略快速报告"""
        result = self.backtest_strategy(name, save=False)

        if not result['success']:
            return f"回测失败: {result.get('message', '未知错误')}"

        perf = result['performance']
        stats = result['statistics']
        config = result['config']

        report = f"""
=== {name} 策略回测报告 ===

[配置]
日期范围: {config['start_date']} ~ {config['end_date']}
交易天数: {config['n_days']}
交易成本: {config['cost']*100:.2f}%

[持仓统计]
平均持仓数: {stats['avg_position_count']:.1f}
平均换手率: {stats['avg_turnover_rate']:.2%}
总交易次数: {stats['total_trades']}

[绩效指标]
总收益: {perf.get('total_return', 0):.2%}
年化收益: {perf.get('annual_return', 0):.2%}
年化波动: {perf.get('annual_volatility', 0):.2%}
夏普比率: {perf.get('sharpe', 0):.3f}
索提诺比率: {perf.get('sortino', 0):.3f}
最大回撤: {perf.get('max_drawdown', 0):.2%}
卡玛比率: {perf.get('calmar', 0):.3f}
胜率: {perf.get('win_rate', 0):.2%}
盈亏比: {perf.get('profit_factor', 0):.2f}
"""
        return report
