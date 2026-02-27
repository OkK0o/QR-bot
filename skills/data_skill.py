"""
数据管理Skill - 使用 tools 层重构
"""

import os
import json
import shutil
from typing import List, Optional, Dict, Any
from datetime import datetime

from .base_skill import BaseSkill
from core.data import DataManager
import tools


class DataSkill(BaseSkill):
    """
    数据管理技能

    命令：
    - update: 更新数据 (支持自然语言指定时间范围和品种)
    - status: 查看数据状态
    - info: 查看指定频率详情
    - load: 加载数据到内存
    - versions: 查看数据版本历史
    - rollback: 回滚到指定版本
    """

    def __init__(self, data_manager: DataManager):
        super().__init__(
            name="data",
            description="数据管理 - 更新、查看、加载、版本管理期货数据"
        )
        self.data_manager = data_manager
        self._version_file = os.path.join(tools.workspace.root, "data_versions.json")
        self._load_versions()
        self.register_commands()

    def _load_versions(self):
        """加载版本历史"""
        if os.path.exists(self._version_file):
            with open(self._version_file, 'r') as f:
                self._versions = json.load(f)
        else:
            self._versions = {}

    def _save_versions(self):
        """保存版本历史"""
        os.makedirs(os.path.dirname(self._version_file), exist_ok=True)
        with open(self._version_file, 'w') as f:
            json.dump(self._versions, f, ensure_ascii=False, indent=2)

    def _record_version(self, frequency: str, file_path: str, info: Dict):
        """记录新版本"""
        if frequency not in self._versions:
            self._versions[frequency] = []

        version = {
            "version": len(self._versions[frequency]) + 1,
            "file_path": file_path,
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "date_range": f"{info.get('start_date', '')} ~ {info.get('end_date', '')}",
            "symbol_count": info.get('symbol_count', 0),
            "total_rows": info.get('total_rows', 0)
        }
        self._versions[frequency].append(version)
        self._save_versions()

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

        self.add_command(
            name="versions",
            func=self.list_versions,
            description="查看数据版本历史",
            args_schema={
                "type": "object",
                "properties": {
                    "frequency": {
                        "type": "string",
                        "enum": ["1d", "60m", "30m", "15m", "5m", "1m"],
                        "description": "数据频率，不指定则显示所有"
                    }
                }
            }
        )

        self.add_command(
            name="rollback",
            func=self.rollback_version,
            description="回滚到指定数据版本",
            args_schema={
                "type": "object",
                "properties": {
                    "frequency": {
                        "type": "string",
                        "enum": ["1d", "60m", "30m", "15m", "5m", "1m"],
                        "description": "数据频率"
                    },
                    "version": {
                        "type": "integer",
                        "description": "版本号"
                    }
                },
                "required": ["frequency", "version"]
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

            # 记录版本
            self._record_version(frequency, data_file, info)
            version_num = len(self._versions.get(frequency, []))

            return {
                "success": True,
                "message": "数据更新完成",
                "data_file": data_file,
                "frequency": frequency,
                "version": version_num,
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

    def list_versions(self, frequency: str = None) -> Dict[str, Any]:
        """列出数据版本历史"""
        if frequency:
            versions = self._versions.get(frequency, [])
            return {
                "success": True,
                "frequency": frequency,
                "count": len(versions),
                "versions": versions
            }
        else:
            result = {}
            for freq, versions in self._versions.items():
                result[freq] = {
                    "count": len(versions),
                    "latest": versions[-1] if versions else None
                }
            return {
                "success": True,
                "frequencies": result
            }

    def rollback_version(self, frequency: str, version: int) -> Dict[str, Any]:
        """回滚到指定版本"""
        versions = self._versions.get(frequency, [])

        if not versions:
            return {"success": False, "message": f"频率 {frequency} 无版本历史"}

        target = None
        for v in versions:
            if v["version"] == version:
                target = v
                break

        if target is None:
            return {"success": False, "message": f"版本 {version} 不存在"}

        old_file = target["file_path"]
        if not os.path.exists(old_file):
            return {"success": False, "message": f"版本文件不存在: {old_file}"}

        # 获取当前数据文件路径
        current_info = self.data_manager.get_data_info(frequency)
        if current_info.get("exists"):
            current_file = current_info["file_path"]
            # 备份当前文件
            backup_file = current_file + ".backup"
            if os.path.exists(current_file):
                shutil.copy2(current_file, backup_file)

        # 复制旧版本到当前位置
        try:
            target_dir = self.data_manager.data_root
            target_file = os.path.join(target_dir, os.path.basename(old_file))
            shutil.copy2(old_file, target_file)

            return {
                "success": True,
                "message": f"已回滚到版本 {version}",
                "version": target,
                "file": target_file
            }
        except Exception as e:
            return {"success": False, "message": f"回滚失败: {e}"}
