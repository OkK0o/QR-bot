"""
CalcTools - 可扩展的计算工具

支持:
1. 内置指标 (IC, Sharpe, etc.)
2. 注册自定义指标
3. LLM 生成新指标
"""

import pandas as pd
import numpy as np
from scipy import stats
from typing import Any, Callable, Dict, List, Optional, Union
from functools import wraps


class CalcTools:
    """
    可扩展的计算工具

    使用示例:
        # 使用内置指标
        ic = calc.ic(factor, returns)
        sharpe = calc.sharpe(returns)

        # 注册自定义指标
        @calc.register('my_metric')
        def my_metric(returns):
            return returns.mean() / returns.std()

        # 使用自定义指标
        result = calc.compute('my_metric', returns)

        # 列出所有可用指标
        calc.list_metrics()
    """

    def __init__(self):
        # 指标注册表: {name: {'func': callable, 'description': str, 'category': str}}
        self._metrics = {}
        self._register_builtins()

    def _register_builtins(self):
        """注册内置指标"""
        # IC 相关
        self._metrics['ic'] = {
            'func': self._ic,
            'description': '信息系数 (因子与收益的相关性)',
            'category': 'factor',
            'args': ['factor', 'returns', 'method'],
        }
        self._metrics['rank_ic'] = {
            'func': self._rank_ic,
            'description': 'Rank IC (Spearman相关)',
            'category': 'factor',
            'args': ['factor', 'returns'],
        }
        self._metrics['icir'] = {
            'func': self._icir,
            'description': 'IC信息比率 (IC均值/IC标准差)',
            'category': 'factor',
            'args': ['factor', 'returns'],
        }

        # 绩效指标
        self._metrics['sharpe'] = {
            'func': self._sharpe,
            'description': '夏普比率',
            'category': 'performance',
            'args': ['returns', 'rf', 'annual_factor'],
        }
        self._metrics['sortino'] = {
            'func': self._sortino,
            'description': '索提诺比率 (下行风险调整)',
            'category': 'performance',
            'args': ['returns', 'rf', 'annual_factor'],
        }
        self._metrics['calmar'] = {
            'func': self._calmar,
            'description': '卡玛比率 (年化收益/最大回撤)',
            'category': 'performance',
            'args': ['returns', 'annual_factor'],
        }
        self._metrics['max_drawdown'] = {
            'func': self._max_drawdown,
            'description': '最大回撤',
            'category': 'performance',
            'args': ['returns'],
        }
        self._metrics['annual_return'] = {
            'func': self._annual_return,
            'description': '年化收益率',
            'category': 'performance',
            'args': ['returns', 'annual_factor'],
        }
        self._metrics['annual_volatility'] = {
            'func': self._annual_volatility,
            'description': '年化波动率',
            'category': 'performance',
            'args': ['returns', 'annual_factor'],
        }
        self._metrics['win_rate'] = {
            'func': self._win_rate,
            'description': '胜率',
            'category': 'performance',
            'args': ['returns'],
        }
        self._metrics['profit_factor'] = {
            'func': self._profit_factor,
            'description': '盈亏比',
            'category': 'performance',
            'args': ['returns'],
        }

    # ==================== 注册机制 ====================

    def register(
        self,
        name: str,
        description: str = '',
        category: str = 'custom'
    ) -> Callable:
        """
        注册自定义指标的装饰器

        Example:
            @calc.register('my_sharpe', '我的夏普比率', 'performance')
            def my_sharpe(returns, window=20):
                return returns.rolling(window).mean() / returns.rolling(window).std()
        """
        def decorator(func: Callable) -> Callable:
            self._metrics[name] = {
                'func': func,
                'description': description or func.__doc__ or '',
                'category': category,
                'args': [],  # TODO: 从函数签名提取
            }
            return func
        return decorator

    def register_func(
        self,
        name: str,
        func: Callable,
        description: str = '',
        category: str = 'custom'
    ) -> None:
        """直接注册函数"""
        self._metrics[name] = {
            'func': func,
            'description': description,
            'category': category,
            'args': [],
        }

    def unregister(self, name: str) -> bool:
        """注销指标"""
        if name in self._metrics:
            del self._metrics[name]
            return True
        return False

    def list_metrics(self, category: str = None) -> List[Dict]:
        """
        列出所有可用指标

        Args:
            category: 过滤类别 ('factor', 'performance', 'custom')
        """
        result = []
        for name, info in self._metrics.items():
            if category is None or info['category'] == category:
                result.append({
                    'name': name,
                    'description': info['description'],
                    'category': info['category'],
                })
        return result

    def compute(self, name: str, *args, **kwargs) -> Any:
        """
        计算指定指标

        Args:
            name: 指标名称
            *args, **kwargs: 传递给指标函数的参数
        """
        if name not in self._metrics:
            raise ValueError(f"未知指标: {name}. 可用指标: {list(self._metrics.keys())}")

        return self._metrics[name]['func'](*args, **kwargs)

    def get_metric_info(self, name: str) -> Optional[Dict]:
        """获取指标信息"""
        return self._metrics.get(name)

    # ==================== 便捷方法 (直接调用) ====================

    def ic(self, factor: pd.DataFrame, returns: pd.DataFrame, method: str = 'spearman') -> pd.Series:
        """计算 IC 序列"""
        return self._ic(factor, returns, method)

    def rank_ic(self, factor: pd.DataFrame, returns: pd.DataFrame) -> pd.Series:
        """计算 Rank IC"""
        return self._rank_ic(factor, returns)

    def ic_summary(self, ic_series: pd.Series) -> Dict:
        """IC 汇总统计"""
        return self._ic_summary(ic_series)

    def sharpe(self, returns: pd.Series, rf: float = 0.0, annual_factor: int = 252) -> float:
        """夏普比率"""
        return self._sharpe(returns, rf, annual_factor)

    def sortino(self, returns: pd.Series, rf: float = 0.0, annual_factor: int = 252) -> float:
        """索提诺比率"""
        return self._sortino(returns, rf, annual_factor)

    def max_drawdown(self, returns: pd.Series) -> float:
        """最大回撤"""
        return self._max_drawdown(returns)

    def calmar(self, returns: pd.Series, annual_factor: int = 252) -> float:
        """卡玛比率"""
        return self._calmar(returns, annual_factor)

    def annual_return(self, returns: pd.Series, annual_factor: int = 252) -> float:
        """年化收益"""
        return self._annual_return(returns, annual_factor)

    def win_rate(self, returns: pd.Series) -> float:
        """胜率"""
        return self._win_rate(returns)

    def profit_factor(self, returns: pd.Series) -> float:
        """盈亏比"""
        return self._profit_factor(returns)

    def quantile_returns(
        self,
        factor: pd.DataFrame,
        returns: pd.DataFrame,
        n_groups: int = 5
    ) -> pd.DataFrame:
        """分位数分组收益"""
        return self._quantile_returns(factor, returns, n_groups)

    def long_short_returns(
        self,
        factor: pd.DataFrame,
        returns: pd.DataFrame,
        n_groups: int = 5,
        long_groups: List[int] = None,
        short_groups: List[int] = None,
        leverage: float = 1.0
    ) -> pd.Series:
        """
        多空组合收益

        Args:
            long_groups: 做多的分组列表，如 [4, 5]，默认最高组
            short_groups: 做空的分组列表，如 [1, 2]，默认最低组
            leverage: 杠杆倍数
                - 1.0: 市场中性，多空各50%仓位 (默认)
                - 2.0: 多空各100%仓位
        """
        return self._long_short_returns(factor, returns, n_groups, long_groups, short_groups, leverage)

    def performance_summary(self, returns: pd.Series, rf: float = 0.0, annual_factor: int = 252) -> Dict:
        """绩效汇总"""
        return self._performance_summary(returns, rf, annual_factor)

    def factor_summary(self, factor: pd.DataFrame, returns: pd.DataFrame, n_groups: int = 5) -> Dict:
        """因子完整分析"""
        return self._factor_summary(factor, returns, n_groups)

    # ==================== 内部实现 ====================

    def _ic(self, factor: pd.DataFrame, returns: pd.DataFrame, method: str = 'spearman') -> pd.Series:
        """计算每期截面 IC"""
        common_idx = factor.index.intersection(returns.index)
        common_cols = factor.columns.intersection(returns.columns)

        factor = factor.loc[common_idx, common_cols]
        returns = returns.loc[common_idx, common_cols]

        ic_list = []
        for date in common_idx:
            f = factor.loc[date].dropna()
            r = returns.loc[date].dropna()

            common = f.index.intersection(r.index)
            if len(common) < 3:
                ic_list.append(np.nan)
                continue

            f, r = f[common], r[common]

            if method == 'spearman':
                corr, _ = stats.spearmanr(f, r)
            else:
                corr, _ = stats.pearsonr(f, r)

            ic_list.append(corr)

        return pd.Series(ic_list, index=common_idx, name='IC')

    def _rank_ic(self, factor: pd.DataFrame, returns: pd.DataFrame) -> pd.Series:
        return self._ic(factor, returns, method='spearman')

    def _icir(self, factor: pd.DataFrame, returns: pd.DataFrame) -> float:
        ic = self._ic(factor, returns)
        return ic.mean() / ic.std() if ic.std() > 0 else np.nan

    def _ic_summary(self, ic_series: pd.Series) -> Dict:
        ic = ic_series.dropna()
        if len(ic) == 0:
            return {'ic_mean': np.nan, 'ic_std': np.nan, 'icir': np.nan, 'ic_positive_ratio': np.nan}

        ic_mean = ic.mean()
        ic_std = ic.std()
        t_stat, p_value = stats.ttest_1samp(ic, 0)

        return {
            'ic_mean': ic_mean,
            'ic_std': ic_std,
            'icir': ic_mean / ic_std if ic_std > 0 else np.nan,
            'ic_positive_ratio': (ic > 0).mean(),
            'ic_abs_mean': ic.abs().mean(),
            't_stat': t_stat,
            'p_value': p_value,
        }

    def _sharpe(self, returns: pd.Series, rf: float = 0.0, annual_factor: int = 252) -> float:
        returns = returns.dropna()
        if len(returns) == 0 or returns.std() == 0:
            return np.nan
        excess = returns - rf / annual_factor
        return excess.mean() / excess.std() * np.sqrt(annual_factor)

    def _sortino(self, returns: pd.Series, rf: float = 0.0, annual_factor: int = 252) -> float:
        returns = returns.dropna()
        if len(returns) == 0:
            return np.nan
        excess = returns - rf / annual_factor
        downside = excess[excess < 0]
        if len(downside) == 0 or downside.std() == 0:
            return np.nan
        return excess.mean() / downside.std() * np.sqrt(annual_factor)

    def _max_drawdown(self, returns: pd.Series) -> float:
        returns = returns.dropna()
        if len(returns) == 0:
            return np.nan
        cumulative = (1 + returns).cumprod()
        running_max = cumulative.expanding().max()
        drawdown = (cumulative - running_max) / running_max
        return -drawdown.min()

    def _calmar(self, returns: pd.Series, annual_factor: int = 252) -> float:
        ann_ret = self._annual_return(returns, annual_factor)
        mdd = self._max_drawdown(returns)
        return ann_ret / mdd if mdd > 0 else np.nan

    def _annual_return(self, returns: pd.Series, annual_factor: int = 252) -> float:
        returns = returns.dropna()
        if len(returns) == 0:
            return np.nan
        total = (1 + returns).prod() - 1
        return (1 + total) ** (annual_factor / len(returns)) - 1

    def _annual_volatility(self, returns: pd.Series, annual_factor: int = 252) -> float:
        returns = returns.dropna()
        if len(returns) == 0:
            return np.nan
        return returns.std() * np.sqrt(annual_factor)

    def _win_rate(self, returns: pd.Series) -> float:
        returns = returns.dropna()
        return (returns > 0).mean() if len(returns) > 0 else np.nan

    def _profit_factor(self, returns: pd.Series) -> float:
        returns = returns.dropna()
        gains = returns[returns > 0].sum()
        losses = -returns[returns < 0].sum()
        return gains / losses if losses > 0 else np.inf if gains > 0 else np.nan

    def _quantile_returns(
        self,
        factor: pd.DataFrame,
        returns: pd.DataFrame,
        n_groups: int = 5
    ) -> pd.DataFrame:
        common_idx = factor.index.intersection(returns.index)
        common_cols = factor.columns.intersection(returns.columns)

        factor = factor.loc[common_idx, common_cols]
        returns = returns.loc[common_idx, common_cols]

        group_returns = pd.DataFrame(index=common_idx, columns=range(1, n_groups + 1))

        for date in common_idx:
            f = factor.loc[date].dropna()
            r = returns.loc[date].dropna()

            common = f.index.intersection(r.index)
            if len(common) < n_groups:
                continue

            f, r = f[common], r[common]

            try:
                groups = pd.qcut(f, n_groups, labels=range(1, n_groups + 1), duplicates='drop')
            except ValueError:
                continue

            for g in range(1, n_groups + 1):
                mask = groups == g
                if mask.sum() > 0:
                    group_returns.loc[date, g] = r[mask].mean()

        return group_returns.astype(float)

    def _long_short_returns(
        self,
        factor: pd.DataFrame,
        returns: pd.DataFrame,
        n_groups: int = 5,
        long_groups: List[int] = None,
        short_groups: List[int] = None,
        leverage: float = 1.0
    ) -> pd.Series:
        """
        计算多空组合收益

        Args:
            long_groups: 做多的分组列表，如 [4, 5]，默认 [n_groups]
            short_groups: 做空的分组列表，如 [1, 2]，默认 [1]
            leverage: 杠杆倍数，默认1.0表示市场中性(各50%仓位)
        """
        long_groups = long_groups or [n_groups]
        short_groups = short_groups or [1]

        group_ret = self._quantile_returns(factor, returns, n_groups)

        # 检查请求的分组是否存在
        available = set(group_ret.columns)
        missing_long = [g for g in long_groups if g not in available]
        missing_short = [g for g in short_groups if g not in available]

        if missing_long or missing_short:
            actual_groups = len(available)
            raise ValueError(
                f"分组数不足: 请求分组 {long_groups + short_groups}，"
                f"但实际只有 {actual_groups} 组 (品种数可能不足以分 {n_groups} 组)"
            )

        # 多组做多/做空时取平均
        long_ret = group_ret[long_groups].mean(axis=1)
        short_ret = group_ret[short_groups].mean(axis=1)

        # 市场中性：多头50% + 空头50% = 0.5 * (long - short)
        ls_ret = 0.5 * leverage * (long_ret - short_ret)
        ls_ret.name = f'L{long_groups}S{short_groups}'
        return ls_ret

    def _performance_summary(self, returns: pd.Series, rf: float = 0.0, annual_factor: int = 252) -> Dict:
        return {
            'total_return': (1 + returns.dropna()).prod() - 1,
            'annual_return': self._annual_return(returns, annual_factor),
            'annual_volatility': self._annual_volatility(returns, annual_factor),
            'sharpe': self._sharpe(returns, rf, annual_factor),
            'sortino': self._sortino(returns, rf, annual_factor),
            'max_drawdown': self._max_drawdown(returns),
            'calmar': self._calmar(returns, annual_factor),
            'win_rate': self._win_rate(returns),
            'profit_factor': self._profit_factor(returns),
        }

    def _factor_summary(self, factor: pd.DataFrame, returns: pd.DataFrame, n_groups: int = 5) -> Dict:
        ic_series = self._ic(factor, returns)
        ic_stats = self._ic_summary(ic_series)

        group_ret = self._quantile_returns(factor, returns, n_groups)
        group_stats = {f'group_{g}_mean': group_ret[g].mean() for g in range(1, n_groups + 1)}
        group_stats['spread'] = group_ret[n_groups].mean() - group_ret[1].mean()

        ls_ret = self._long_short_returns(factor, returns, n_groups)
        ls_perf = self._performance_summary(ls_ret)

        return {'ic': ic_stats, 'group_returns': group_stats, 'long_short': ls_perf}
