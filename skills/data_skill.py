"""
数据管理Skill - 使用 tools 层重构
"""

import os
from typing import List, Optional, Dict, Any
from datetime import datetime

from .base_skill import BaseSkill
from core.data import DataManager
import tools


class DataSkill(BaseSkill):
    """
    数据管理技能

    命令：
    - update: 更新数据
    - status: 查看数据状态
    - info: 查看指定频率详情
    - load: 加载数据到内存
    """

    def __init__(self, data_manager: DataManager):
        super().__init__(
            name="data",
            description="数据管理 - 更新、查看、加载期货数据"
        )
        self.data_manager = data_manager
        self.register_commands()

    def register_commands(self):
        """注册子命令"""

        self.add_command(
            name="update",
            func=self.update_data,
            description="更新数据",
            args_schema={
                "type": "object",
                "properties": {
                    "symbols": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "品种列表，如 ['RB', 'HC', 'I']"
                    },
                    "start_date": {
                        "type": "string",
                        "description": "开始日期 YYYYMMDD"
                    },
                    "end_date": {
                        "type": "string",
                        "description": "结束日期 YYYYMMDD"
                    },
                    "frequency": {
                        "type": "string",
                        "enum": ["1d", "60m", "30m", "15m", "5m", "1m"],
                        "description": "数据频率，默认1d"
                    },
                    "adjust": {
                        "type": "string",
                        "description": "复权方式: 889/后复权(默认), 88/不复权"
                    }
                }
            }
        )

        self.add_command(
            name="status",
            func=self.get_status,
            description="查看所有频率的数据状态",
            args_schema={"type": "object", "properties": {}}
        )

        self.add_command(
            name="info",
            func=self.get_info,
            description="查看指定频率的详细信息",
            args_schema={
                "type": "object",
                "properties": {
                    "frequency": {
                        "type": "string",
                        "enum": ["1d", "60m", "30m", "15m", "5m", "1m"],
                        "description": "数据频率"
                    }
                },
                "required": ["frequency"]
            }
        )

        self.add_command(
            name="load",
            func=self.load_data,
            description="加载数据到内存",
            args_schema={
                "type": "object",
                "properties": {
                    "symbols": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "品种列表"
                    },
                    "start_date": {"type": "string", "description": "开始日期"},
                    "end_date": {"type": "string", "description": "结束日期"},
                    "frequency": {"type": "string", "description": "数据频率"},
                    "fields": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "字段列表"
                    }
                }
            }
        )

    def update_data(
        self,
        symbols: Optional[List[str]] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        frequency: str = "1d",
        adjust: str = "889",
        incremental: bool = True
    ) -> Dict[str, Any]:
        """更新数据"""
        try:
            # 标准化日期格式
            start_date = tools.parse.date(start_date) if start_date else None
            end_date = tools.parse.date(end_date) if end_date else None

            # 解析品种列表 (如果是字符串)
            if isinstance(symbols, str):
                symbols = tools.parse.symbols_list(symbols)

            data_file = self.data_manager.update_data(
                symbols=symbols,
                start_date=start_date,
                end_date=end_date,
                frequency=frequency,
                adjust=adjust,
                incremental=incremental
            )

            info = self.data_manager.get_data_info(frequency)

            return {
                "success": True,
                "message": "数据更新完成",
                "data_file": data_file,
                "frequency": frequency,
                "symbols_count": info.get('symbol_count', 0),
                "date_range": f"{info.get('start_date', '')} ~ {info.get('end_date', '')}",
                "total_rows": info.get('total_rows', 0)
            }

        except Exception as e:
            return {"success": False, "message": f"数据更新失败: {e}"}

    def get_status(self) -> Dict[str, Any]:
        """获取所有数据状态"""
        result = {"frequencies": {}}

        for freq in self.data_manager.frequencies:
            data_info = self.data_manager.get_data_info(freq)

            if data_info.get('exists'):
                result["frequencies"][freq] = {
                    "exists": True,
                    "symbol_count": data_info.get('symbol_count', 0),
                    "date_range": f"{data_info.get('start_date', '')} ~ {data_info.get('end_date', '')}",
                    "total_rows": data_info.get('total_rows', 0),
                    "file_size_mb": round(data_info.get('file_size_mb', 0), 2)
                }
            else:
                result["frequencies"][freq] = {"exists": False}

        return result

    def get_info(self, frequency: str = "1d") -> Dict[str, Any]:
        """获取指定频率的详细信息"""
        info = self.data_manager.get_data_info(frequency)

        if info['exists']:
            return {
                "exists": True,
                "frequency": frequency,
                "file_path": info['file_path'],
                "file_size_mb": round(info['file_size_mb'], 2),
                "date_range": f"{info['start_date']} ~ {info['end_date']}",
                "total_rows": info['total_rows'],
                "symbols": info['symbols'],
                "symbol_count": info['symbol_count'],
                "fields": info['fields']
            }
        else:
            return {"exists": False, "frequency": frequency}

    def load_data(
        self,
        symbols: Optional[List[str]] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        frequency: str = "1d",
        fields: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """加载数据"""
        try:
            # 标准化日期
            start_date = tools.parse.date(start_date) if start_date else None
            end_date = tools.parse.date(end_date) if end_date else None

            # 解析品种列表
            if isinstance(symbols, str):
                symbols = tools.parse.symbols_list(symbols)

            data = self.data_manager.load_data(
                symbols=symbols,
                start_date=start_date,
                end_date=end_date,
                frequency=frequency,
                fields=fields
            )

            # 使用 tools.data 获取信息
            loaded_symbols = tools.data.get_symbols(data)

            return {
                "success": True,
                "message": "数据加载完成",
                "frequency": frequency,
                "shape": data.shape,
                "symbols": loaded_symbols,
                "date_range": f"{data.index[0]} ~ {data.index[-1]}",
                "data": data
            }

        except Exception as e:
            return {"success": False, "message": f"数据加载失败: {e}"}
