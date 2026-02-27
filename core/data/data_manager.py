"""
数据管理器 - 统一数据访问接口
"""

import os
import pickle
import re
from typing import List, Optional, Union
from datetime import datetime, timedelta

import pandas as pd
import yaml

from .updater import RQDataUpdater
from .metadata import DataMetadata


def parse_natural_date(date_str: str) -> str:
    """
    解析自然语言日期

    支持的格式：
    - 标准格式: "20200101", "2020-01-01", "2020/01/01"
    - 自然语言: "今天", "昨天", "最近一年", "去年", "今年初"
    - 相对时间: "3天前", "1个月前", "2年前"
    - 特殊词汇: "年初", "月初", "上周"

    Returns:
        YYYYMMDD格式的日期字符串
    """
    if date_str is None:
        return None

    date_str = date_str.strip()
    today = datetime.now()

    # 已经是标准格式
    if re.match(r'^\d{8}$', date_str):
        return date_str

    # YYYY-MM-DD 或 YYYY/MM/DD 格式
    if re.match(r'^\d{4}[-/]\d{2}[-/]\d{2}$', date_str):
        return date_str.replace("-", "").replace("/", "")

    # 自然语言解析
    date_str_lower = date_str.lower()

    # 今天/昨天
    if date_str in ["今天", "today"]:
        return today.strftime("%Y%m%d")

    if date_str in ["昨天", "yesterday"]:
        return (today - timedelta(days=1)).strftime("%Y%m%d")

    # 年初/月初
    if date_str in ["今年初", "年初", "今年开始"]:
        return f"{today.year}0101"

    if date_str in ["去年初", "去年开始"]:
        return f"{today.year - 1}0101"

    if date_str in ["月初", "本月初"]:
        return today.strftime("%Y%m01")

    # 最近X年/月/天
    match = re.match(r'最近(\d+)年', date_str)
    if match:
        years = int(match.group(1))
        return (today - timedelta(days=365 * years)).strftime("%Y%m%d")

    match = re.match(r'最近(\d+)个?月', date_str)
    if match:
        months = int(match.group(1))
        return (today - timedelta(days=30 * months)).strftime("%Y%m%d")

    match = re.match(r'最近(\d+)天', date_str)
    if match:
        days = int(match.group(1))
        return (today - timedelta(days=days)).strftime("%Y%m%d")

    match = re.match(r'最近(\d+)周', date_str)
    if match:
        weeks = int(match.group(1))
        return (today - timedelta(weeks=weeks)).strftime("%Y%m%d")

    # X年前/月前/天前
    match = re.match(r'(\d+)年前', date_str)
    if match:
        years = int(match.group(1))
        return (today - timedelta(days=365 * years)).strftime("%Y%m%d")

    match = re.match(r'(\d+)个?月前', date_str)
    if match:
        months = int(match.group(1))
        return (today - timedelta(days=30 * months)).strftime("%Y%m%d")

    match = re.match(r'(\d+)天前', date_str)
    if match:
        days = int(match.group(1))
        return (today - timedelta(days=days)).strftime("%Y%m%d")

    # 去年/前年
    if date_str == "去年":
        return f"{today.year - 1}0101"

    if date_str == "前年":
        return f"{today.year - 2}0101"

    # 特定年份
    match = re.match(r'^(\d{4})年?$', date_str)
    if match:
        return f"{match.group(1)}0101"

    # 无法解析，返回原值
    return date_str


def parse_adjust_method(adjust_str: str) -> str:
    """
    解析复权方式

    支持的格式：
    - 数字: "88", "889"
    - 中文: "不复权", "后复权", "前复权"
    - 英文: "none", "post", "pre"
    """
    if adjust_str is None:
        return "889"  # 默认后复权

    adjust_str = adjust_str.strip().lower()

    # 直接是88/889
    if adjust_str in ["88", "889"]:
        return adjust_str

    # 中文映射
    if adjust_str in ["不复权", "无复权", "原始"]:
        return "88"

    if adjust_str in ["后复权", "向后复权"]:
        return "889"

    # 英文映射
    if adjust_str in ["none", "raw"]:
        return "88"

    if adjust_str in ["post", "backward"]:
        return "889"

    # 默认返回889
    return "889"


class DataManager:
    """数据管理器 - 负责数据的更新、加载、管理"""

    def __init__(self, config_file: str = "config.yaml"):
        """
        初始化数据管理器

        Args:
            config_file: 配置文件路径
        """
        # 加载配置
        with open(config_file, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)

        self.data_root = self.config['data']['root_dir']
        self.frequencies = self.config['data']['frequencies']

        # 获取项目根目录（脚本所在目录）
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

        # 初始化数据更新器（直接调用原始脚本）
        self.updater = RQDataUpdater(
            data_root=self.data_root,
            script_dir=project_root
        )

        # 初始化元信息管理器
        self.metadata = DataMetadata(data_root=self.data_root)

        # 数据缓存
        self._cache = {}

    def update_data(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        frequency: str = "1d",
        symbols: Optional[List[str]] = None,
        adjust: str = "889",
        incremental: bool = True
    ) -> str:
        """
        更新数据

        Args:
            start_date: 开始日期，支持自然语言如"最近一年"、"2020年"
            end_date: 结束日期，支持自然语言如"今天"、"昨天"
            frequency: 频率
            symbols: 品种列表，如 ['RB', 'HC', 'I']
            adjust: 复权方式，支持"88"/"889"或"不复权"/"后复权"
            incremental: 是否增量更新

        Returns:
            数据文件路径
        """
        # 解析自然语言日期
        start_date = parse_natural_date(start_date) if start_date else None
        end_date = parse_natural_date(end_date) if end_date else datetime.now().strftime("%Y%m%d")

        # 解析复权方式
        adjust = parse_adjust_method(adjust)

        # 使用默认日期
        if start_date is None:
            start_date = self.config['data']['update']['default_start_date'].replace("-", "")

        if incremental:
            data_file = self.updater.incremental_update(
                frequency=frequency,
                end_date=end_date,
                symbols=symbols,
                adjust=adjust
            )
        else:
            data_file = self.updater.update_data(
                start_date=start_date,
                end_date=end_date,
                frequency=frequency,
                symbols=symbols,
                adjust=adjust
            )

        # 更新元信息
        self._update_metadata_after_update(data_file, frequency, adjust)

        return data_file

    def _update_metadata_after_update(self, data_file: str, frequency: str, adjust: str = "889"):
        """更新数据后刷新元信息"""
        with open(data_file, 'rb') as f:
            data = pickle.load(f)

        symbols = sorted(set([col[0] for col in data.columns]))
        fields = sorted(set([col[1] for col in data.columns]))
        start_date = str(data.index[0])[:10]
        end_date = str(data.index[-1])[:10]
        total_rows = len(data)

        self.metadata.update_data_info(
            frequency=frequency,
            data_file=data_file,
            symbols=symbols,
            start_date=start_date,
            end_date=end_date,
            total_rows=total_rows,
            fields=fields,
            adjust_method=adjust
        )

    def load_data(
        self,
        symbols: Optional[List[str]] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        frequency: str = "1d",
        fields: Optional[List[str]] = None,
        use_cache: bool = True
    ) -> pd.DataFrame:
        """
        加载数据

        Args:
            symbols: 品种列表，None则加载全部
            start_date: 开始日期，支持自然语言
            end_date: 结束日期，支持自然语言
            frequency: 频率
            fields: 需要的字段，None则全部字段
            use_cache: 是否使用缓存

        Returns:
            MultiIndex DataFrame
        """
        # 解析自然语言日期
        start_date = parse_natural_date(start_date) if start_date else None
        end_date = parse_natural_date(end_date) if end_date else None

        # 查找最新的数据文件
        data_file = self._find_data_file(frequency)

        if data_file is None:
            raise FileNotFoundError(
                f"未找到 {frequency} 数据文件。请先运行数据更新:\n"
                f"python main.py data update --frequency {frequency}"
            )

        # 检查缓存
        cache_key = f"{data_file}_{symbols}_{start_date}_{end_date}_{fields}"
        if use_cache and cache_key in self._cache:
            return self._cache[cache_key]

        # 加载数据
        print(f"📂 加载数据: {os.path.basename(data_file)}")
        with open(data_file, 'rb') as f:
            data = pickle.load(f)

        # 筛选品种
        if symbols is not None:
            cols_to_keep = [col for col in data.columns if col[0] in symbols]
            data = data[cols_to_keep]

        # 筛选日期
        if start_date is not None:
            data = data[data.index >= pd.to_datetime(start_date)]

        if end_date is not None:
            data = data[data.index <= pd.to_datetime(end_date)]

        # 筛选字段
        if fields is not None:
            cols_to_keep = [col for col in data.columns if col[1] in fields]
            data = data[cols_to_keep]

        # 缓存
        if use_cache:
            self._cache[cache_key] = data

        print(f"✅ 数据加载完成: {len(data)} 行, {len(data.columns)} 列")

        return data

    def get_data_info(self, frequency: str = "1d") -> dict:
        """获取数据信息"""
        info = self.metadata.get_data_info(frequency)

        if info is not None:
            return {"exists": True, **info}

        data_file = self._find_data_file(frequency)

        if data_file is None:
            return {
                "exists": False,
                "frequency": frequency,
                "message": "数据文件不存在"
            }

        print(f"⚠️  元信息不存在，正在从文件中读取...")
        with open(data_file, 'rb') as f:
            data = pickle.load(f)

        symbols = sorted(set([col[0] for col in data.columns]))
        fields = sorted(set([col[1] for col in data.columns]))

        info = {
            "exists": True,
            "frequency": frequency,
            "file_path": data_file,
            "file_size_mb": os.path.getsize(data_file) / 1024 / 1024,
            "symbols": symbols,
            "symbol_count": len(symbols),
            "fields": fields,
            "start_date": str(data.index[0])[:10],
            "end_date": str(data.index[-1])[:10],
            "total_rows": len(data),
            "total_columns": len(data.columns),
            "adjust_method": "889",
            "adjust_method_name": "后复权（默认）",
            "adjust_method_desc": DataMetadata.ADJUST_METHODS["889"]["description"]
        }

        self.metadata.update_data_info(
            frequency=frequency,
            data_file=data_file,
            symbols=symbols,
            start_date=info['start_date'],
            end_date=info['end_date'],
            total_rows=info['total_rows'],
            fields=fields,
            adjust_method="889"
        )

        return info

    def list_all_data(self) -> List[dict]:
        """列出所有可用的数据文件"""
        result = []
        for freq in self.frequencies:
            info = self.get_data_info(freq)
            result.append(info)
        return result

    def _find_data_file(self, frequency: str) -> Optional[str]:
        """查找指定频率的最新数据文件"""
        pattern = f"future_all{frequency}data_"

        files = []
        for root, dirs, filenames in os.walk(self.data_root):
            for filename in filenames:
                if filename.startswith(pattern) and filename.endswith('.txt'):
                    files.append(os.path.join(root, filename))

        if not files:
            return None

        files.sort(key=os.path.getmtime, reverse=True)
        return files[0]

    def get_status_report(self, frequency: str = "1d") -> str:
        """获取数据状态报告"""
        return self.metadata.get_status_report(frequency)

    def get_all_status(self) -> str:
        """获取所有频率的状态摘要"""
        return self.metadata.get_all_status()

    def clear_cache(self):
        """清理缓存"""
        self._cache.clear()
        print("✅ 缓存已清理")
