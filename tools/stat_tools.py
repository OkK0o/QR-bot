"""
StatTools - 可扩展的统计变换工具

支持:
1. 内置变换 (zscore, rank, rolling, etc.)
2. 注册自定义变换
3. LLM 生成新变换
"""

import pandas as pd
import numpy as np
from scipy import stats
from typing import Any, Callable, Dict, List, Optional, Union


class StatTools:
    """
    可扩展的统计变换工具

    使用示例:
        # 使用内置变换
        ranked = stat.cs_rank(factor)
        zscore = stat.ts_zscore(price, window=20)

        # 注册自定义变换
        @stat.register('my_transform')
        def my_transform(df, window=10):
            return df.rolling(window).apply(lambda x: x[-1] / x.mean())

        # 使用自定义变换
        result = stat.compute('my_transform', df, window=20)

        # 列出所有变换
        stat.list_transforms()
    """

    def __init__(self):
        self._transforms = {}
        self._register_builtins()

    def _register_builtins(self):
        """注册内置变换"""
        # 截面变换
        self._transforms['cs_rank'] = {
            'func': self._cs_rank,
            'description': '截面排名 (每行内排名)',
            'category': 'cross_section',
        }
        self._transforms['cs_zscore'] = {
            'func': self._cs_zscore,
            'description': '截面标准化',
            'category': 'cross_section',
        }
        self._transforms['cs_demean'] = {
            'func': self._cs_demean,
            'description': '截面去均值',
            'category': 'cross_section',
        }
        self._transforms['cs_winsorize'] = {
            'func': self._cs_winsorize,
            'description': '截面缩尾',
            'category': 'cross_section',
        }

        # 时序变换
        self._transforms['ts_rank'] = {
            'func': self._ts_rank,
            'description': '时序排名',
            'category': 'time_series',
        }
        self._transforms['ts_zscore'] = {
            'func': self._ts_zscore,
            'description': '时序标准化',
            'category': 'time_series',
        }
        self._transforms['ts_mean'] = {
            'func': self._ts_mean,
            'description': '滚动均值',
            'category': 'time_series',
        }
        self._transforms['ts_std'] = {
            'func': self._ts_std,
            'description': '滚动标准差',
            'category': 'time_series',
        }
        self._transforms['ts_momentum'] = {
            'func': self._ts_momentum,
            'description': '动量 (当前/N期前 - 1)',
            'category': 'time_series',
        }
        self._transforms['ts_ma'] = {
            'func': self._ts_ma,
            'description': '移动平均 (SMA/EMA/WMA)',
            'category': 'time_series',
        }
        self._transforms['ts_decay'] = {
            'func': self._ts_decay,
            'description': '衰减加权均值',
            'category': 'time_series',
        }

    # ==================== 注册机制 ====================

    def register(self, name: str, description: str = '', category: str = 'custom') -> Callable:
        """注册自定义变换的装饰器"""
        def decorator(func: Callable) -> Callable:
            self._transforms[name] = {
                'func': func,
                'description': description or func.__doc__ or '',
                'category': category,
            }
            return func
        return decorator

    def register_func(self, name: str, func: Callable, description: str = '', category: str = 'custom') -> None:
        """直接注册函数"""
        self._transforms[name] = {
            'func': func,
            'description': description,
            'category': category,
        }

    def unregister(self, name: str) -> bool:
        """注销变换"""
        if name in self._transforms:
            del self._transforms[name]
            return True
        return False

    def list_transforms(self, category: str = None) -> List[Dict]:
        """列出所有可用变换"""
        result = []
        for name, info in self._transforms.items():
            if category is None or info['category'] == category:
                result.append({
                    'name': name,
                    'description': info['description'],
                    'category': info['category'],
                })
        return result

    def compute(self, name: str, *args, **kwargs) -> Any:
        """计算指定变换"""
        if name not in self._transforms:
            raise ValueError(f"未知变换: {name}")
        return self._transforms[name]['func'](*args, **kwargs)

    # ==================== 截面变换 (便捷方法) ====================

    def cs_rank(self, df: pd.DataFrame, pct: bool = True) -> pd.DataFrame:
        """截面排名"""
        return self._cs_rank(df, pct)

    def cs_zscore(self, df: pd.DataFrame) -> pd.DataFrame:
        """截面标准化"""
        return self._cs_zscore(df)

    def cs_demean(self, df: pd.DataFrame) -> pd.DataFrame:
        """截面去均值"""
        return self._cs_demean(df)

    def cs_winsorize(self, df: pd.DataFrame, lower: float = 0.01, upper: float = 0.99) -> pd.DataFrame:
        """截面缩尾"""
        return self._cs_winsorize(df, lower, upper)

    # ==================== 时序变换 (便捷方法) ====================

    def ts_rank(self, df: pd.DataFrame, window: int) -> pd.DataFrame:
        """时序排名"""
        return self._ts_rank(df, window)

    def ts_zscore(self, df: pd.DataFrame, window: int) -> pd.DataFrame:
        """时序标准化"""
        return self._ts_zscore(df, window)

    def ts_mean(self, df: pd.DataFrame, window: int) -> pd.DataFrame:
        """滚动均值"""
        return self._ts_mean(df, window)

    def ts_std(self, df: pd.DataFrame, window: int) -> pd.DataFrame:
        """滚动标准差"""
        return self._ts_std(df, window)

    def ts_sum(self, df: pd.DataFrame, window: int) -> pd.DataFrame:
        """滚动求和"""
        return df.rolling(window).sum()

    def ts_min(self, df: pd.DataFrame, window: int) -> pd.DataFrame:
        """滚动最小值"""
        return df.rolling(window).min()

    def ts_max(self, df: pd.DataFrame, window: int) -> pd.DataFrame:
        """滚动最大值"""
        return df.rolling(window).max()

    def ts_skew(self, df: pd.DataFrame, window: int) -> pd.DataFrame:
        """滚动偏度"""
        return df.rolling(window).skew()

    def ts_kurt(self, df: pd.DataFrame, window: int) -> pd.DataFrame:
        """滚动峰度"""
        return df.rolling(window).kurt()

    def ts_corr(self, x: pd.DataFrame, y: pd.DataFrame, window: int) -> pd.DataFrame:
        """滚动相关系数"""
        return x.rolling(window).corr(y)

    def ts_momentum(self, df: pd.DataFrame, window: int) -> pd.DataFrame:
        """动量"""
        return self._ts_momentum(df, window)

    def ts_ma(self, df: pd.DataFrame, window: int, ma_type: str = 'simple') -> pd.DataFrame:
        """移动平均"""
        return self._ts_ma(df, window, ma_type)

    def ts_decay(self, df: pd.DataFrame, window: int, decay: float = 0.5) -> pd.DataFrame:
        """衰减加权"""
        return self._ts_decay(df, window, decay)

    def ts_delta(self, df: pd.DataFrame, periods: int = 1) -> pd.DataFrame:
        """差分"""
        return df.diff(periods)

    def ts_pct_change(self, df: pd.DataFrame, periods: int = 1) -> pd.DataFrame:
        """百分比变化"""
        return df.pct_change(periods)

    # ==================== 通用变换 ====================

    def clip(self, df: pd.DataFrame, lower: float = None, upper: float = None) -> pd.DataFrame:
        """裁剪"""
        return df.clip(lower=lower, upper=upper)

    def sign(self, df: pd.DataFrame) -> pd.DataFrame:
        """符号"""
        return np.sign(df)

    def abs(self, df: pd.DataFrame) -> pd.DataFrame:
        """绝对值"""
        return df.abs()

    def log(self, df: pd.DataFrame) -> pd.DataFrame:
        """对数"""
        return np.log(df)

    def exp(self, df: pd.DataFrame) -> pd.DataFrame:
        """指数"""
        return np.exp(df)

    def power(self, df: pd.DataFrame, n: float) -> pd.DataFrame:
        """幂次"""
        return df ** n

    def scale(self, df: pd.DataFrame, target_sum: float = 1.0, axis: int = 1) -> pd.DataFrame:
        """缩放到目标和"""
        abs_sum = df.abs().sum(axis=axis)
        if axis == 1:
            return df.div(abs_sum, axis=0) * target_sum
        else:
            return df.div(abs_sum, axis=1) * target_sum

    # ==================== 内部实现 ====================

    def _cs_rank(self, df: pd.DataFrame, pct: bool = True) -> pd.DataFrame:
        return df.rank(axis=1, pct=pct)

    def _cs_zscore(self, df: pd.DataFrame) -> pd.DataFrame:
        mean = df.mean(axis=1)
        std = df.std(axis=1)
        return df.sub(mean, axis=0).div(std, axis=0)

    def _cs_demean(self, df: pd.DataFrame) -> pd.DataFrame:
        return df.sub(df.mean(axis=1), axis=0)

    def _cs_winsorize(self, df: pd.DataFrame, lower: float = 0.01, upper: float = 0.99) -> pd.DataFrame:
        result = df.copy()
        for idx in df.index:
            row = df.loc[idx].dropna()
            if len(row) > 0:
                low_val = row.quantile(lower)
                high_val = row.quantile(upper)
                result.loc[idx] = row.clip(low_val, high_val)
        return result

    def _ts_rank(self, df: pd.DataFrame, window: int) -> pd.DataFrame:
        def rank_pct(x):
            return stats.rankdata(x)[-1] / len(x)
        return df.rolling(window).apply(rank_pct, raw=True)

    def _ts_zscore(self, df: pd.DataFrame, window: int) -> pd.DataFrame:
        mean = df.rolling(window).mean()
        std = df.rolling(window).std()
        return (df - mean) / std

    def _ts_mean(self, df: pd.DataFrame, window: int) -> pd.DataFrame:
        return df.rolling(window).mean()

    def _ts_std(self, df: pd.DataFrame, window: int) -> pd.DataFrame:
        return df.rolling(window).std()

    def _ts_momentum(self, df: pd.DataFrame, window: int) -> pd.DataFrame:
        return df / df.shift(window) - 1

    def _ts_ma(self, df: pd.DataFrame, window: int, ma_type: str = 'simple') -> pd.DataFrame:
        if ma_type == 'simple':
            return df.rolling(window).mean()
        elif ma_type == 'exp':
            return df.ewm(span=window, adjust=False).mean()
        elif ma_type == 'weighted':
            weights = np.arange(1, window + 1)
            return df.rolling(window).apply(lambda x: np.dot(x, weights) / weights.sum(), raw=True)
        return df.rolling(window).mean()

    def _ts_decay(self, df: pd.DataFrame, window: int, decay: float = 0.5) -> pd.DataFrame:
        weights = np.array([decay ** (window - 1 - i) for i in range(window)])
        weights = weights / weights.sum()
        return df.rolling(window).apply(lambda x: (x * weights).sum(), raw=True)
