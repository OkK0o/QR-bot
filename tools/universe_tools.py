"""
UniverseTools - 品种池管理

管理交易品种池，支持：
1. 预定义品种池（按板块）
2. 自定义品种池
3. 动态筛选条件（最小数据天数、有效比例等）
"""

import os
import json
from typing import List, Dict, Optional, Any, Set
from datetime import datetime

import pandas as pd
import numpy as np


# 预定义品种池（按板块分类）
PRESET_UNIVERSES = {
    "black": {
        "name": "黑色系",
        "symbols": ["RB", "HC", "I", "J", "JM", "SF", "SM", "SS"],
        "description": "黑色金属及相关品种"
    },
    "nonferrous": {
        "name": "有色金属",
        "symbols": ["CU", "AL", "ZN", "PB", "NI", "SN", "BC"],
        "description": "有色金属品种"
    },
    "energy": {
        "name": "能源化工",
        "symbols": ["SC", "FU", "LU", "BU", "PG", "EB", "EG", "TA", "MA", "PP", "L", "V", "RU", "NR", "SP"],
        "description": "能源及化工品种"
    },
    "agriculture": {
        "name": "农产品",
        "symbols": ["C", "CS", "A", "M", "Y", "P", "OI", "RM", "CF", "SR", "AP", "CJ", "JD", "LH", "PK"],
        "description": "农产品及软商品"
    },
    "precious": {
        "name": "贵金属",
        "symbols": ["AU", "AG"],
        "description": "贵金属品种"
    },
    "financial": {
        "name": "金融期货",
        "symbols": ["IF", "IC", "IH", "IM", "T", "TF", "TS"],
        "description": "股指期货和国债期货"
    },
}


class UniverseTools:
    """
    品种池管理工具

    使用示例:
        from tools import universe

        # 获取预定义品种池
        symbols = universe.get("black")  # ['RB', 'HC', 'I', ...]

        # 创建自定义品种池
        universe.create("my_pool", ["RB", "HC", "CU"], "我的品种池")

        # 按条件筛选品种
        symbols = universe.filter(
            data,
            min_days=250,           # 最少250天数据
            min_valid_ratio=0.8,    # 至少80%有效
            start_date="20200101"   # 在此日期前已上市
        )

        # 获取因子和收益率的有效品种交集
        symbols = universe.get_valid_symbols(factor, returns, min_days=100)
    """

    def __init__(self, config_path: str = None):
        self._custom_universes: Dict[str, Dict] = {}
        self._config_path = config_path or os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "workspace", "universes.json"
        )
        self._load_config()

    def _load_config(self):
        """加载自定义品种池配置"""
        if os.path.exists(self._config_path):
            try:
                with open(self._config_path, 'r', encoding='utf-8') as f:
                    self._custom_universes = json.load(f)
            except Exception:
                self._custom_universes = {}

    def _save_config(self):
        """保存自定义品种池配置"""
        os.makedirs(os.path.dirname(self._config_path), exist_ok=True)
        with open(self._config_path, 'w', encoding='utf-8') as f:
            json.dump(self._custom_universes, f, ensure_ascii=False, indent=2)

    # ==================== 品种池管理 ====================

    def list(self) -> Dict[str, Any]:
        """
        列出所有可用品种池

        Returns:
            {
                "preset": {"black": {...}, ...},
                "custom": {"my_pool": {...}, ...}
            }
        """
        return {
            "preset": PRESET_UNIVERSES,
            "custom": self._custom_universes
        }

    def get(self, name: str) -> Optional[List[str]]:
        """
        获取品种池中的品种列表

        Args:
            name: 品种池名称（预定义或自定义）

        Returns:
            品种列表，不存在返回 None
        """
        if name in PRESET_UNIVERSES:
            return PRESET_UNIVERSES[name]["symbols"].copy()
        if name in self._custom_universes:
            return self._custom_universes[name]["symbols"].copy()
        return None

    def get_info(self, name: str) -> Optional[Dict]:
        """获取品种池详情"""
        if name in PRESET_UNIVERSES:
            return {**PRESET_UNIVERSES[name], "source": "preset"}
        if name in self._custom_universes:
            return {**self._custom_universes[name], "source": "custom"}
        return None

    def create(
        self,
        name: str,
        symbols: List[str],
        description: str = "",
        metadata: Dict = None
    ) -> Dict[str, Any]:
        """
        创建自定义品种池

        Args:
            name: 品种池名称
            symbols: 品种列表
            description: 描述
            metadata: 附加信息
        """
        self._custom_universes[name] = {
            "name": name,
            "symbols": list(set(symbols)),  # 去重
            "description": description,
            "metadata": metadata or {},
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        self._save_config()

        return {
            "success": True,
            "name": name,
            "count": len(symbols),
            "symbols": symbols
        }

    def delete(self, name: str) -> bool:
        """删除自定义品种池"""
        if name in self._custom_universes:
            del self._custom_universes[name]
            self._save_config()
            return True
        return False

    def update(self, name: str, symbols: List[str] = None, description: str = None) -> bool:
        """更新自定义品种池"""
        if name not in self._custom_universes:
            return False

        if symbols is not None:
            self._custom_universes[name]["symbols"] = list(set(symbols))
        if description is not None:
            self._custom_universes[name]["description"] = description

        self._custom_universes[name]["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self._save_config()
        return True

    # ==================== 动态筛选 ====================

    def filter(
        self,
        data: pd.DataFrame,
        symbols: List[str] = None,
        min_days: int = None,
        min_valid_ratio: float = None,
        start_date: str = None,
        end_date: str = None,
        field: str = "closew"
    ) -> List[str]:
        """
        按条件筛选品种

        Args:
            data: MultiIndex DataFrame (columns = (symbol, field))
            symbols: 初始品种列表（None则使用全部）
            min_days: 最少数据天数
            min_valid_ratio: 最小有效数据比例 (0-1)
            start_date: 要求在此日期前已有数据
            end_date: 要求在此日期后仍有数据
            field: 用于检查的字段

        Returns:
            符合条件的品种列表
        """
        # 获取所有品种
        all_symbols = list(set([col[0] for col in data.columns]))

        # 初始品种池
        if symbols:
            candidates = [s for s in symbols if s in all_symbols]
        else:
            candidates = all_symbols

        # 日期范围
        if start_date:
            start_date = pd.to_datetime(start_date)
            data = data[data.index >= start_date]
        if end_date:
            end_date = pd.to_datetime(end_date)
            data = data[data.index <= end_date]

        total_days = len(data)
        if total_days == 0:
            return []

        result = []

        for symbol in candidates:
            # 获取该品种的数据
            try:
                if (symbol, field) in data.columns:
                    series = data[(symbol, field)]
                else:
                    # 尝试任意字段
                    symbol_cols = [c for c in data.columns if c[0] == symbol]
                    if not symbol_cols:
                        continue
                    series = data[symbol_cols[0]]
            except Exception:
                continue

            valid_count = series.notna().sum()

            # 检查最小天数
            if min_days and valid_count < min_days:
                continue

            # 检查有效比例
            if min_valid_ratio and valid_count / total_days < min_valid_ratio:
                continue

            # 检查起始日期（品种在 start_date 时已有数据）
            if start_date:
                first_valid = series.first_valid_index()
                if first_valid is None or first_valid > start_date:
                    continue

            # 检查结束日期（品种在 end_date 时仍有数据）
            if end_date:
                last_valid = series.last_valid_index()
                if last_valid is None or last_valid < end_date:
                    continue

            result.append(symbol)

        return sorted(result)

    def get_symbol_stats(
        self,
        data: pd.DataFrame,
        symbols: List[str] = None,
        field: str = "closew"
    ) -> pd.DataFrame:
        """
        获取品种数据统计

        Returns:
            DataFrame with columns: symbol, first_date, last_date, total_days, valid_days, valid_ratio
        """
        all_symbols = list(set([col[0] for col in data.columns]))

        if symbols:
            candidates = [s for s in symbols if s in all_symbols]
        else:
            candidates = all_symbols

        stats = []
        total_days = len(data)

        for symbol in candidates:
            try:
                if (symbol, field) in data.columns:
                    series = data[(symbol, field)]
                else:
                    symbol_cols = [c for c in data.columns if c[0] == symbol]
                    if not symbol_cols:
                        continue
                    series = data[symbol_cols[0]]

                first_valid = series.first_valid_index()
                last_valid = series.last_valid_index()
                valid_count = series.notna().sum()

                stats.append({
                    "symbol": symbol,
                    "first_date": first_valid,
                    "last_date": last_valid,
                    "total_days": total_days,
                    "valid_days": valid_count,
                    "valid_ratio": valid_count / total_days if total_days > 0 else 0
                })
            except Exception:
                continue

        df = pd.DataFrame(stats)
        if len(df) > 0:
            df = df.sort_values("valid_days", ascending=False)
        return df

    # ==================== 因子/收益率交集 ====================

    def get_valid_symbols(
        self,
        factor: pd.DataFrame,
        returns: pd.DataFrame,
        min_days: int = 20,
        min_valid_ratio: float = 0.5,
        universe: str = None
    ) -> List[str]:
        """
        获取因子和收益率的有效品种交集

        Args:
            factor: 因子值 DataFrame (index=日期, columns=品种)
            returns: 收益率 DataFrame (index=日期, columns=品种)
            min_days: 因子和收益率同时有效的最少天数
            min_valid_ratio: 最小有效比例
            universe: 限定品种池名称

        Returns:
            有效品种列表
        """
        # 1. 品种交集
        factor_symbols = set(factor.columns)
        returns_symbols = set(returns.columns)
        common_symbols = factor_symbols & returns_symbols

        # 2. 如果指定了品种池，进一步筛选
        if universe:
            universe_symbols = self.get(universe)
            if universe_symbols:
                common_symbols = common_symbols & set(universe_symbols)

        # 3. 日期交集
        common_dates = factor.index.intersection(returns.index)

        if len(common_dates) == 0:
            return []

        total_days = len(common_dates)
        result = []

        for symbol in common_symbols:
            if symbol not in factor.columns or symbol not in returns.columns:
                continue

            # 计算同时有效的天数
            f = factor.loc[common_dates, symbol]
            r = returns.loc[common_dates, symbol]
            valid_mask = f.notna() & r.notna()
            valid_days = valid_mask.sum()

            # 检查条件
            if min_days and valid_days < min_days:
                continue
            if min_valid_ratio and valid_days / total_days < min_valid_ratio:
                continue

            result.append(symbol)

        return sorted(result)

    def align_to_universe(
        self,
        factor: pd.DataFrame,
        returns: pd.DataFrame,
        symbols: List[str] = None,
        universe: str = None,
        min_days: int = 20,
        min_valid_ratio: float = 0.5
    ) -> tuple:
        """
        将因子和收益率对齐到指定品种池

        Args:
            factor: 因子值 DataFrame
            returns: 收益率 DataFrame
            symbols: 直接指定品种列表
            universe: 品种池名称
            min_days: 最少有效天数
            min_valid_ratio: 最小有效比例

        Returns:
            (aligned_factor, aligned_returns, valid_symbols)
        """
        # 确定品种列表
        if symbols:
            valid_symbols = symbols
        elif universe:
            # 从品种池获取，然后与因子/收益率取交集
            pool_symbols = self.get(universe) or []
            valid_symbols = self.get_valid_symbols(
                factor, returns,
                min_days=min_days,
                min_valid_ratio=min_valid_ratio
            )
            valid_symbols = [s for s in valid_symbols if s in pool_symbols]
        else:
            # 动态计算有效品种
            valid_symbols = self.get_valid_symbols(
                factor, returns,
                min_days=min_days,
                min_valid_ratio=min_valid_ratio
            )

        if not valid_symbols:
            return None, None, []

        # 日期交集
        common_dates = factor.index.intersection(returns.index)

        # 对齐
        aligned_factor = factor.loc[common_dates, valid_symbols]
        aligned_returns = returns.loc[common_dates, valid_symbols]

        return aligned_factor, aligned_returns, valid_symbols
