"""
Backtest - 统一回测模块

流程: Alpha → Position → Backtest
计算复用 calc_tools
"""

import pandas as pd
import numpy as np
from typing import Dict, Optional, Union, List
from dataclasses import dataclass, field

from .calc_tools import CalcTools

# 全局 calc 实例
_calc = CalcTools()


@dataclass
class BacktestResult:
    """回测结果"""
    # 核心数据
    positions: pd.DataFrame          # 仓位矩阵 (日期 × 品种)
    portfolio_returns: pd.Series     # 组合收益序列
    equity_curve: pd.Series          # 权益曲线

    # 绩效指标
    total_return: float = 0.0
    annual_return: float = 0.0
    annual_volatility: float = 0.0
    sharpe: float = 0.0
    sortino: float = 0.0
    max_drawdown: float = 0.0
    calmar: float = 0.0
    win_rate: float = 0.0
    profit_factor: float = 0.0

    # 交易统计
    n_trades: int = 0
    turnover: float = 0.0

    # 因子分析 (可选)
    ic_mean: float = None
    icir: float = None

    # 配置
    config: Dict = field(default_factory=dict)

    def summary(self) -> Dict:
        """返回摘要字典"""
        return {
            'total_return': f"{self.total_return:.2%}",
            'annual_return': f"{self.annual_return:.2%}",
            'annual_volatility': f"{self.annual_volatility:.2%}",
            'sharpe': f"{self.sharpe:.2f}",
            'sortino': f"{self.sortino:.2f}",
            'max_drawdown': f"{self.max_drawdown:.2%}",
            'calmar': f"{self.calmar:.2f}",
            'win_rate': f"{self.win_rate:.2%}",
            'profit_factor': f"{self.profit_factor:.2f}",
            'n_trades': self.n_trades,
            'turnover': f"{self.turnover:.2%}",
            'ic_mean': f"{self.ic_mean:.4f}" if self.ic_mean is not None else None,
            'icir': f"{self.icir:.2f}" if self.icir is not None else None,
        }


# ==================== 仓位构建 ====================

def build_positions(
    alpha: pd.DataFrame,
    method: str = 'rank_long_short',
    long_pct: float = 0.2,
    short_pct: float = 0.2,
    weighting: str = 'equal',
    normalize: str = 'neutral',
    max_weight: float = None,
    threshold_long: float = None,
    threshold_short: float = None,
) -> pd.DataFrame:
    """
    从 Alpha 构建仓位矩阵

    Args:
        alpha: 因子/信号值 (日期 × 品种)
        method: 仓位生成方法
            - rank_long_short: 截面排名，多空各N%
            - quantile: 截面分组
            - zscore: 截面标准化当权重
            - threshold: 阈值法 (时序)
            - direct: 直接使用 alpha 值
        long_pct: 做多比例 (method=rank_long_short)
        short_pct: 做空比例 (method=rank_long_short)
        weighting: 加权方式
            - equal: 等权
            - alpha: 按 alpha 值加权
            - rank: 按排名加权
        normalize: 归一化方式
            - neutral: 市场中性 (多空各50%)
            - long_only: 纯多头 (总和=1)
            - none: 不归一化
        max_weight: 单品种最大权重
        threshold_long: 做多阈值 (method=threshold)
        threshold_short: 做空阈值 (method=threshold)

    Returns:
        仓位矩阵 (日期 × 品种), 值为权重
    """
    positions = pd.DataFrame(0.0, index=alpha.index, columns=alpha.columns)

    if method == 'rank_long_short':
        positions = _build_rank_long_short(alpha, long_pct, short_pct, weighting)

    elif method == 'quantile':
        positions = _build_quantile(alpha, n_groups=5, long_group=5, short_group=1, weighting=weighting)

    elif method == 'zscore':
        positions = _build_zscore(alpha)

    elif method == 'threshold':
        positions = _build_threshold(alpha, threshold_long or 0, threshold_short or 0)

    elif method == 'direct':
        positions = alpha.copy()

    else:
        raise ValueError(f"未知方法: {method}")

    # 归一化
    if normalize == 'neutral':
        positions = _normalize_neutral(positions)
    elif normalize == 'long_only':
        positions = _normalize_long_only(positions)

    # 约束最大权重
    if max_weight is not None:
        positions = positions.clip(-max_weight, max_weight)
        # 重新归一化
        if normalize == 'neutral':
            positions = _normalize_neutral(positions)
        elif normalize == 'long_only':
            positions = _normalize_long_only(positions)

    return positions


def _build_rank_long_short(
    alpha: pd.DataFrame,
    long_pct: float,
    short_pct: float,
    weighting: str
) -> pd.DataFrame:
    """截面排名多空"""
    positions = pd.DataFrame(0.0, index=alpha.index, columns=alpha.columns)

    for date in alpha.index:
        row = alpha.loc[date].dropna()
        if len(row) < 5:
            continue

        n = len(row)
        n_long = max(1, int(n * long_pct))
        n_short = max(1, int(n * short_pct))

        # 排序 (降序，最大的排第1)
        ranked = row.rank(ascending=False)

        long_symbols = ranked[ranked <= n_long].index
        short_symbols = ranked[ranked > n - n_short].index

        if weighting == 'equal':
            positions.loc[date, long_symbols] = 1.0
            positions.loc[date, short_symbols] = -1.0
        elif weighting == 'alpha':
            # 按 alpha 值加权
            long_weights = row[long_symbols].abs()
            short_weights = row[short_symbols].abs()
            positions.loc[date, long_symbols] = long_weights
            positions.loc[date, short_symbols] = -short_weights
        elif weighting == 'rank':
            # 按排名加权 (排名越高权重越大)
            long_ranks = ranked[long_symbols]
            short_ranks = ranked[short_symbols]
            positions.loc[date, long_symbols] = 1.0 / long_ranks
            positions.loc[date, short_symbols] = -1.0 / (n - short_ranks + 1)

    return positions


def _build_quantile(
    alpha: pd.DataFrame,
    n_groups: int,
    long_group: int,
    short_group: int,
    weighting: str
) -> pd.DataFrame:
    """截面分组"""
    positions = pd.DataFrame(0.0, index=alpha.index, columns=alpha.columns)

    for date in alpha.index:
        row = alpha.loc[date].dropna()
        if len(row) < n_groups:
            continue

        try:
            groups = pd.qcut(row, n_groups, labels=range(1, n_groups + 1), duplicates='drop')
        except ValueError:
            continue

        long_symbols = groups[groups == long_group].index
        short_symbols = groups[groups == short_group].index

        if weighting == 'equal':
            positions.loc[date, long_symbols] = 1.0
            positions.loc[date, short_symbols] = -1.0
        elif weighting == 'alpha':
            positions.loc[date, long_symbols] = row[long_symbols].abs()
            positions.loc[date, short_symbols] = -row[short_symbols].abs()

    return positions


def _build_zscore(alpha: pd.DataFrame) -> pd.DataFrame:
    """截面标准化当权重"""
    positions = pd.DataFrame(0.0, index=alpha.index, columns=alpha.columns)

    for date in alpha.index:
        row = alpha.loc[date].dropna()
        if len(row) < 3:
            continue

        mean = row.mean()
        std = row.std()
        if std > 0:
            zscore = (row - mean) / std
            positions.loc[date, row.index] = zscore

    return positions


def _build_threshold(
    alpha: pd.DataFrame,
    threshold_long: float,
    threshold_short: float
) -> pd.DataFrame:
    """阈值法 (时序)"""
    positions = pd.DataFrame(0.0, index=alpha.index, columns=alpha.columns)
    positions[alpha > threshold_long] = 1.0
    positions[alpha < threshold_short] = -1.0
    return positions


def _normalize_neutral(positions: pd.DataFrame) -> pd.DataFrame:
    """归一化为市场中性 (多空各50%)"""
    result = positions.copy()

    for date in positions.index:
        row = positions.loc[date]
        long_sum = row[row > 0].sum()
        short_sum = row[row < 0].abs().sum()

        if long_sum > 0:
            result.loc[date, row > 0] = row[row > 0] / long_sum * 0.5
        if short_sum > 0:
            result.loc[date, row < 0] = row[row < 0] / short_sum * 0.5

    return result


def _normalize_long_only(positions: pd.DataFrame) -> pd.DataFrame:
    """归一化为纯多头 (总和=1)"""
    result = positions.copy()
    result[result < 0] = 0  # 去掉空头

    for date in positions.index:
        row_sum = result.loc[date].sum()
        if row_sum > 0:
            result.loc[date] = result.loc[date] / row_sum

    return result


# ==================== 回测执行 ====================

def run(
    positions: pd.DataFrame,
    prices: pd.DataFrame,
    raw_prices: pd.DataFrame = None,
    cost: float = 0.0002,
    slippage: float = 0.0001,
    stop_loss: float = None,
    take_profit: float = None,
) -> BacktestResult:
    """
    执行回测

    Args:
        positions: 仓位矩阵 (日期 × 品种)
        prices: 后复权价格矩阵 (日期 × 品种)，如 closew
        raw_prices: 原始价格矩阵 (日期 × 品种)，如 close。
                   如提供，收益率 = (prices[t] - prices[t-1]) / raw_prices[t-1]
                   不提供则使用简单 pct_change
        cost: 交易成本 (单边)
        slippage: 滑点
        stop_loss: 止损比例
        take_profit: 止盈比例

    Returns:
        BacktestResult
    """
    # 对齐数据
    common_idx = positions.index.intersection(prices.index)
    common_cols = positions.columns.intersection(prices.columns)

    if len(common_idx) == 0 or len(common_cols) == 0:
        raise ValueError("仓位和价格数据无交集")

    positions = positions.loc[common_idx, common_cols].fillna(0)
    prices = prices.loc[common_idx, common_cols]

    # 应用止损止盈
    if stop_loss or take_profit:
        positions = _apply_stops(positions, prices, stop_loss, take_profit)

    # 计算收益
    if raw_prices is not None:
        # 正确方式: (smooth[t] - smooth[t-1]) / raw[t-1]
        raw_prices = raw_prices.loc[common_idx, common_cols]
        price_diff = prices.diff()
        returns = price_diff / raw_prices.shift(1)
    else:
        # 简单方式 (当没有原始价格时)
        returns = prices.pct_change()

    # 策略收益 = 昨日仓位 × 今日收益
    portfolio_returns = (positions.shift(1) * returns).sum(axis=1)

    # 计算换手
    position_changes = positions.diff().abs().sum(axis=1)
    turnover = position_changes.mean()

    # 扣除成本
    costs = position_changes * (cost + slippage)
    portfolio_returns = portfolio_returns - costs

    # 权益曲线
    equity_curve = (1 + portfolio_returns).cumprod()

    # 计算绩效 (复用 calc_tools)
    perf = _calc.performance_summary(portfolio_returns)

    # 交易统计
    n_trades = (positions.diff().fillna(0) != 0).sum().sum()

    return BacktestResult(
        positions=positions,
        portfolio_returns=portfolio_returns,
        equity_curve=equity_curve,
        total_return=perf['total_return'],
        annual_return=perf['annual_return'],
        annual_volatility=perf['annual_volatility'],
        sharpe=perf['sharpe'],
        sortino=perf['sortino'],
        max_drawdown=perf['max_drawdown'],
        calmar=perf['calmar'],
        win_rate=perf['win_rate'],
        profit_factor=perf['profit_factor'],
        n_trades=n_trades,
        turnover=turnover,
        config={
            'cost': cost,
            'slippage': slippage,
            'stop_loss': stop_loss,
            'take_profit': take_profit,
            'n_days': len(common_idx),
            'n_symbols': len(common_cols),
        }
    )


def _apply_stops(
    positions: pd.DataFrame,
    prices: pd.DataFrame,
    stop_loss: float,
    take_profit: float
) -> pd.DataFrame:
    """应用止损止盈"""
    result = positions.copy()

    for symbol in positions.columns:
        entry_price = None
        entry_direction = 0

        for i, date in enumerate(positions.index):
            pos = positions.iloc[i][symbol]
            price = prices.iloc[i][symbol]

            if pd.isna(price) or pd.isna(pos):
                continue

            # 开仓
            if entry_price is None and pos != 0:
                entry_price = price
                entry_direction = 1 if pos > 0 else -1

            # 检查止损止盈
            elif entry_price is not None and entry_price > 0:
                pnl_pct = entry_direction * (price - entry_price) / entry_price

                if stop_loss and pnl_pct <= -stop_loss:
                    result.iloc[i, result.columns.get_loc(symbol)] = 0
                    entry_price = None
                elif take_profit and pnl_pct >= take_profit:
                    result.iloc[i, result.columns.get_loc(symbol)] = 0
                    entry_price = None
                elif pos == 0:
                    entry_price = None
                elif (pos > 0) != (entry_direction > 0):
                    # 反向
                    entry_price = price
                    entry_direction = 1 if pos > 0 else -1

    return result


# ==================== 统一入口 ====================

def backtest(
    alpha: pd.DataFrame = None,
    positions: pd.DataFrame = None,
    prices: pd.DataFrame = None,
    raw_prices: pd.DataFrame = None,
    universe: List[str] = None,
    # 仓位构建参数
    method: str = 'rank_long_short',
    long_pct: float = 0.2,
    short_pct: float = 0.2,
    weighting: str = 'equal',
    normalize: str = 'neutral',
    max_weight: float = None,
    threshold_long: float = None,
    threshold_short: float = None,
    # 回测参数
    cost: float = 0.0002,
    slippage: float = 0.0001,
    stop_loss: float = None,
    take_profit: float = None,
    # 是否计算 IC
    calc_ic: bool = False,
) -> BacktestResult:
    """
    统一回测入口

    Args:
        alpha: 因子/信号值 (二选一)
        positions: 仓位矩阵 (二选一)
        prices: 后复权价格数据 (必需)，如 closew
        raw_prices: 原始价格数据 (可选)，如 close
                   提供后收益率 = (prices[t] - prices[t-1]) / raw_prices[t-1]
        universe: 品种列表 (可选过滤)
        method: 仓位生成方法 (当使用 alpha 时)
        calc_ic: 是否计算 IC (当使用 alpha 时)
        ... 其他参数见 build_positions 和 run

    Returns:
        BacktestResult

    Examples:
        # 从 alpha 回测 (带原始价格)
        result = backtest(alpha=my_factor, prices=closew, raw_prices=close)

        # 直接仓位回测
        result = backtest(positions=my_positions, prices=prices)
    """
    if alpha is None and positions is None:
        raise ValueError("必须提供 alpha 或 positions")

    if prices is None:
        raise ValueError("必须提供 prices")

    # 过滤品种
    if universe is not None:
        if alpha is not None:
            alpha = alpha[[c for c in alpha.columns if c in universe]]
        if positions is not None:
            positions = positions[[c for c in positions.columns if c in universe]]
        prices = prices[[c for c in prices.columns if c in universe]]
        if raw_prices is not None:
            raw_prices = raw_prices[[c for c in raw_prices.columns if c in universe]]

    # 构建仓位
    if positions is None:
        positions = build_positions(
            alpha=alpha,
            method=method,
            long_pct=long_pct,
            short_pct=short_pct,
            weighting=weighting,
            normalize=normalize,
            max_weight=max_weight,
            threshold_long=threshold_long,
            threshold_short=threshold_short,
        )

    # 执行回测
    result = run(
        positions=positions,
        prices=prices,
        raw_prices=raw_prices,
        cost=cost,
        slippage=slippage,
        stop_loss=stop_loss,
        take_profit=take_profit,
    )

    # 计算 IC (可选)
    if calc_ic and alpha is not None:
        # 计算收益率
        if raw_prices is not None:
            # 正确方式: (smooth[t] - smooth[t-1]) / raw[t-1]
            price_diff = prices.diff()
            returns = price_diff / raw_prices.shift(1)
        else:
            returns = prices.pct_change()
        ic_series = _calc.ic(alpha.shift(1), returns)  # 因子滞后一期
        ic_stats = _calc.ic_summary(ic_series)
        result.ic_mean = ic_stats['ic_mean']
        result.icir = ic_stats['icir']

    return result
