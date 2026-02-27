"""
DataTools - 数据操作工具
"""

import pandas as pd
import numpy as np
from typing import List, Optional, Tuple, Union


class DataTools:
    """
    数据操作工具

    处理 MultiIndex DataFrame，格式为:
    - columns: MultiIndex (symbol, field)
    - index: DatetimeIndex

    Example:
        data.columns = [('RB', 'openw'), ('RB', 'closew'), ('HC', 'openw'), ...]
    """

    def get_symbols(self, data: pd.DataFrame) -> List[str]:
        """
        获取所有品种代码

        Args:
            data: MultiIndex DataFrame

        Returns:
            排序后的品种列表
        """
        if isinstance(data.columns, pd.MultiIndex):
            return sorted(set([col[0] for col in data.columns]))
        return list(data.columns)

    def get_fields(self, data: pd.DataFrame) -> List[str]:
        """
        获取所有字段名

        Args:
            data: MultiIndex DataFrame

        Returns:
            排序后的字段列表
        """
        if isinstance(data.columns, pd.MultiIndex):
            return sorted(set([col[1] for col in data.columns]))
        return []

    def get_field(
        self,
        data: pd.DataFrame,
        field: str,
        symbols: List[str] = None
    ) -> pd.DataFrame:
        """
        提取单个字段，返回 (日期 × 品种) DataFrame

        Args:
            data: MultiIndex DataFrame
            field: 字段名 (如 'closew', 'openw', 'volume99')
            symbols: 品种列表，None 表示全部

        Returns:
            DataFrame: index=日期, columns=品种

        Example:
            >>> price = data_tools.get_field(data, 'closew')
            >>> price.columns  # ['RB', 'HC', 'I', ...]
        """
        all_symbols = self.get_symbols(data)
        symbols = symbols or all_symbols

        result = pd.DataFrame(index=data.index)
        for sym in symbols:
            if sym in all_symbols and (sym, field) in data.columns:
                result[sym] = data[(sym, field)]

        return result

    def get_returns(
        self,
        data: pd.DataFrame,
        price_field: str = 'openw',
        periods: int = 1,
        forward: bool = True,
        log_return: bool = False,
        cost: float = 0.0
    ) -> pd.DataFrame:
        """
        计算收益率

        收益率计算方式（处理主力切换）：
        - 分子：使用后复权价格 (openw) 计算价差，去除主力切换跳变
        - 分母：使用原始价格 (open) 作为基准，反映真实交易价格

        公式：ret[t] = (openw[t+1] - openw[t]) / open[t]

        时间对齐说明:
        - forward=True: 未来收益，用于回测和IC测试
        - forward=False: 历史收益

        Args:
            data: MultiIndex DataFrame
            price_field: 后复权价格字段 ('openw', 'closew', ...)
            periods: 持有周期
            forward: True=未来收益(用于回测), False=历史收益
            log_return: True=对数收益率, False=简单收益率
            cost: 交易成本 (单边)

        Returns:
            DataFrame: index=日期, columns=品种, values=收益率

        Example:
            >>> # 未来1日收益 (用于IC测试)
            >>> ret = data_tools.get_returns(data, 'openw', periods=1, forward=True)
            >>> # ret[t] = (openw[t+1] - openw[t]) / open[t]
        """
        # 后复权价格（用于计算价差，去除主力切换跳变）
        smooth_price = self.get_field(data, price_field)

        # 原始价格（用于作为分母，反映真实交易价格）
        # 如果字段以 'w' 结尾，去掉 'w' 得到原始字段
        if price_field.endswith('w'):
            raw_field = price_field[:-1]  # openw -> open, closew -> close
        else:
            raw_field = price_field
        raw_price = self.get_field(data, raw_field)

        if forward:
            # 未来收益: (smooth[t+periods] - smooth[t]) / raw[t]
            price_diff = smooth_price.shift(-periods) - smooth_price

            if log_return:
                # 对数收益近似: ln(1 + r) ≈ r (当r较小时)
                returns = np.log(1 + price_diff / raw_price)
            else:
                returns = price_diff / raw_price
        else:
            # 历史收益: (smooth[t] - smooth[t-periods]) / raw[t-periods]
            price_diff = smooth_price - smooth_price.shift(periods)
            base_price = raw_price.shift(periods)

            if log_return:
                returns = np.log(1 + price_diff / base_price)
            else:
                returns = price_diff / base_price

        # 扣除交易成本 (买入 + 卖出)
        if cost > 0:
            returns = returns - 2 * cost

        return returns

    def filter(
        self,
        data: pd.DataFrame,
        symbols: List[str] = None,
        start_date: str = None,
        end_date: str = None,
        fields: List[str] = None
    ) -> pd.DataFrame:
        """
        过滤 MultiIndex DataFrame

        Args:
            data: MultiIndex DataFrame
            symbols: 品种列表
            start_date: 开始日期 (YYYYMMDD 或可解析格式)
            end_date: 结束日期
            fields: 字段列表

        Returns:
            过滤后的 DataFrame
        """
        result = data.copy()

        # 过滤品种
        if symbols:
            cols = [c for c in result.columns if c[0] in symbols]
            result = result[cols]

        # 过滤日期
        if start_date:
            result = result[result.index >= pd.to_datetime(start_date)]

        if end_date:
            result = result[result.index <= pd.to_datetime(end_date)]

        # 过滤字段
        if fields:
            cols = [c for c in result.columns if c[1] in fields]
            result = result[cols]

        return result

    def align(
        self,
        *dfs: pd.DataFrame,
        how: str = 'inner'
    ) -> Tuple[pd.DataFrame, ...]:
        """
        对齐多个 DataFrame

        Args:
            *dfs: 要对齐的 DataFrame
            how: 'inner' 或 'outer'

        Returns:
            对齐后的 DataFrame 元组
        """
        if len(dfs) == 0:
            return tuple()

        if len(dfs) == 1:
            return (dfs[0],)

        # 获取公共索引
        if how == 'inner':
            common_index = dfs[0].index
            for df in dfs[1:]:
                common_index = common_index.intersection(df.index)
        else:  # outer
            common_index = dfs[0].index
            for df in dfs[1:]:
                common_index = common_index.union(df.index)

        common_index = common_index.sort_values()

        # 获取公共列 (如果列格式相同)
        first_cols = dfs[0].columns
        if all(df.columns.equals(first_cols) for df in dfs[1:]):
            # 列相同，只对齐索引
            return tuple(df.reindex(common_index) for df in dfs)
        else:
            # 列不同，尝试获取公共列
            if how == 'inner':
                common_cols = dfs[0].columns
                for df in dfs[1:]:
                    common_cols = common_cols.intersection(df.columns)
            else:
                common_cols = dfs[0].columns
                for df in dfs[1:]:
                    common_cols = common_cols.union(df.columns)

            return tuple(df.reindex(index=common_index, columns=common_cols) for df in dfs)

    def to_panel(
        self,
        data: pd.DataFrame
    ) -> pd.DataFrame:
        """
        MultiIndex DataFrame → 长格式 Panel

        Args:
            data: MultiIndex (symbol, field) DataFrame

        Returns:
            DataFrame with columns: [date, symbol, field1, field2, ...]
        """
        records = []
        symbols = self.get_symbols(data)
        fields = self.get_fields(data)

        for date in data.index:
            for symbol in symbols:
                row = {'date': date, 'symbol': symbol}
                for field in fields:
                    if (symbol, field) in data.columns:
                        row[field] = data.loc[date, (symbol, field)]
                records.append(row)

        return pd.DataFrame(records)

    def from_panel(
        self,
        panel: pd.DataFrame,
        date_col: str = 'date',
        symbol_col: str = 'symbol'
    ) -> pd.DataFrame:
        """
        长格式 Panel → MultiIndex DataFrame

        Args:
            panel: 长格式 DataFrame
            date_col: 日期列名
            symbol_col: 品种列名

        Returns:
            MultiIndex (symbol, field) DataFrame
        """
        # 获取字段列
        field_cols = [c for c in panel.columns if c not in [date_col, symbol_col]]

        # Pivot
        result = panel.pivot(index=date_col, columns=symbol_col, values=field_cols)

        # 调整列顺序为 (symbol, field)
        result.columns = [(col[1], col[0]) for col in result.columns]
        result = result.sort_index(axis=1)

        return result

    def dropna(
        self,
        data: pd.DataFrame,
        how: str = 'any',
        axis: int = 0,
        thresh: float = None
    ) -> pd.DataFrame:
        """
        处理缺失值

        Args:
            data: DataFrame
            how: 'any' 或 'all'
            axis: 0=按行, 1=按列
            thresh: 非空值比例阈值 (0-1)

        Returns:
            处理后的 DataFrame
        """
        if thresh is not None:
            if axis == 0:
                min_count = int(len(data.columns) * thresh)
            else:
                min_count = int(len(data.index) * thresh)
            return data.dropna(axis=axis, thresh=min_count)
        else:
            return data.dropna(how=how, axis=axis)

    def fillna(
        self,
        data: pd.DataFrame,
        method: str = 'ffill',
        value: float = None,
        limit: int = None
    ) -> pd.DataFrame:
        """
        填充缺失值

        Args:
            data: DataFrame
            method: 'ffill', 'bfill', 'value'
            value: 当 method='value' 时的填充值
            limit: 最大连续填充数

        Returns:
            填充后的 DataFrame
        """
        if method == 'value':
            return data.fillna(value)
        else:
            return data.fillna(method=method, limit=limit)

    def resample(
        self,
        data: pd.DataFrame,
        rule: str,
        agg: dict = None
    ) -> pd.DataFrame:
        """
        重采样 (降频)

        Args:
            data: DataFrame
            rule: 采样规则 ('W', 'M', 'Q', ...)
            agg: 聚合方式，如 {'closew': 'last', 'volume99': 'sum'}

        Returns:
            重采样后的 DataFrame
        """
        if agg:
            return data.resample(rule).agg(agg)
        else:
            return data.resample(rule).last()

    def lag(
        self,
        data: pd.DataFrame,
        periods: int = 1
    ) -> pd.DataFrame:
        """
        滞后数据

        Args:
            data: DataFrame
            periods: 滞后期数 (正数向后看)

        Returns:
            滞后后的 DataFrame
        """
        return data.shift(periods)

    def lead(
        self,
        data: pd.DataFrame,
        periods: int = 1
    ) -> pd.DataFrame:
        """
        超前数据

        Args:
            data: DataFrame
            periods: 超前期数

        Returns:
            超前后的 DataFrame
        """
        return data.shift(-periods)

    def diff(
        self,
        data: pd.DataFrame,
        periods: int = 1
    ) -> pd.DataFrame:
        """
        差分

        Args:
            data: DataFrame
            periods: 差分阶数

        Returns:
            差分后的 DataFrame
        """
        return data.diff(periods)

    def pct_change(
        self,
        data: pd.DataFrame,
        periods: int = 1
    ) -> pd.DataFrame:
        """
        百分比变化

        Args:
            data: DataFrame
            periods: 周期

        Returns:
            百分比变化 DataFrame
        """
        return data.pct_change(periods)
