"""
ParseTools - 基础解析工具

注意: 复杂的自然语言解析应该交给 LLM，这里只提供简单的格式转换。
"""

import re
from datetime import datetime, timedelta
from typing import List, Optional


class ParseTools:
    """
    基础解析工具

    复杂的自然语言理解应该交给 LLM，这里只做:
    1. 格式标准化 (日期格式转换等)
    2. 简单的模式匹配
    """

    def date(self, text: str) -> Optional[str]:
        """
        标准化日期格式 → YYYYMMDD

        支持:
        - YYYYMMDD, YYYY-MM-DD, YYYY/MM/DD
        - datetime 对象
        """
        if text is None:
            return None

        if isinstance(text, datetime):
            return text.strftime("%Y%m%d")

        text = str(text).strip()

        # 已经是 YYYYMMDD
        if re.match(r'^\d{8}$', text):
            return text

        # YYYY-MM-DD 或 YYYY/MM/DD
        if re.match(r'^\d{4}[-/]\d{2}[-/]\d{2}$', text):
            return text.replace("-", "").replace("/", "")

        return text

    def date_offset(self, days: int = 0, months: int = 0, years: int = 0) -> str:
        """
        计算相对日期

        Examples:
            parse.date_offset(days=-1)   # 昨天
            parse.date_offset(years=-1)  # 一年前
        """
        today = datetime.now()
        offset = timedelta(days=days + months * 30 + years * 365)
        return (today + offset).strftime("%Y%m%d")

    def today(self) -> str:
        """今天"""
        return datetime.now().strftime("%Y%m%d")

    def symbols_list(self, text: str) -> List[str]:
        """
        分割品种列表

        Examples:
            parse.symbols_list("RB,HC,I")  → ['RB', 'HC', 'I']
            parse.symbols_list("RB HC I")  → ['RB', 'HC', 'I']
        """
        if text is None:
            return []

        # 支持逗号、空格、顿号分隔
        parts = re.split(r'[,，、\s]+', str(text).strip())
        return [p.strip().upper() for p in parts if p.strip()]

    def to_float(self, text: str, default: float = 0.0) -> float:
        """转换为浮点数"""
        try:
            return float(text)
        except (ValueError, TypeError):
            return default

    def to_int(self, text: str, default: int = 0) -> int:
        """转换为整数"""
        try:
            # 提取数字
            match = re.search(r'(\d+)', str(text))
            return int(match.group(1)) if match else default
        except (ValueError, TypeError):
            return default

    def extract_number(self, text: str) -> Optional[int]:
        """从文本中提取数字"""
        match = re.search(r'(\d+)', str(text))
        return int(match.group(1)) if match else None
