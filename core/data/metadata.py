"""
数据元信息管理
"""

import json
import os
from datetime import datetime
from typing import Dict, Optional


class DataMetadata:
    """数据元信息管理"""

    # 复权方式说明
    ADJUST_METHODS = {
        "88": {
            "name": "不复权",
            "description": "合约量价数据的简单拼接，未做平滑处理"
        },
        "888": {
            "name": "前复权",
            "description": "以主力合约切换前一天（T-1日）新、旧两个主力合约收盘价做差，"
                         "之后将T-1日及以前的主力连续合约的所有价格水平整体加上或减去该价差"
        },
        "889": {
            "name": "后复权（默认）",
            "description": "以主力合约切换当天（T日）旧、新两个主力合约开盘价做差，"
                         "之后将T日及以后的主力连续合约的所有价格水平整体加上或减去该价差"
        }
    }

    def __init__(self, data_root: str):
        """
        初始化元信息管理器

        Args:
            data_root: 数据根目录
        """
        self.data_root = data_root
        self.metadata_file = os.path.join(data_root, "metadata.json")

        # 加载或初始化元信息
        self.metadata = self._load_metadata()

    def _load_metadata(self) -> dict:
        """加载元信息"""
        if os.path.exists(self.metadata_file):
            with open(self.metadata_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        else:
            return {
                "frequencies": {},
                "last_update": None
            }

    def _save_metadata(self):
        """保存元信息"""
        os.makedirs(os.path.dirname(self.metadata_file), exist_ok=True)
        with open(self.metadata_file, 'w', encoding='utf-8') as f:
            json.dump(self.metadata, f, ensure_ascii=False, indent=2)

    def update_data_info(
        self,
        frequency: str,
        data_file: str,
        symbols: list,
        start_date: str,
        end_date: str,
        total_rows: int,
        fields: list,
        adjust_method: str = "889"
    ):
        """
        更新数据信息

        Args:
            frequency: 数据频率
            data_file: 数据文件路径
            symbols: 品种列表
            start_date: 开始日期
            end_date: 结束日期
            total_rows: 总行数
            fields: 字段列表
            adjust_method: 复权方式（88/888/889）
        """
        self.metadata["frequencies"][frequency] = {
            "file_path": data_file,
            "file_size_mb": round(os.path.getsize(data_file) / 1024 / 1024, 2),
            "symbols": symbols,
            "symbol_count": len(symbols),
            "start_date": start_date,
            "end_date": end_date,
            "total_rows": total_rows,
            "fields": fields,
            "adjust_method": adjust_method,
            "adjust_method_name": self.ADJUST_METHODS[adjust_method]["name"],
            "adjust_method_desc": self.ADJUST_METHODS[adjust_method]["description"],
            "last_update": datetime.now().isoformat(),
            "version": "1.0"
        }

        self.metadata["last_update"] = datetime.now().isoformat()
        self._save_metadata()

    def get_data_info(self, frequency: str) -> Optional[Dict]:
        """
        获取数据信息

        Args:
            frequency: 数据频率

        Returns:
            数据信息字典，如果不存在返回None
        """
        return self.metadata["frequencies"].get(frequency)

    def get_all_frequencies(self) -> Dict:
        """获取所有频率的数据信息"""
        return self.metadata["frequencies"]

    def exists(self, frequency: str) -> bool:
        """检查数据是否存在"""
        return frequency in self.metadata["frequencies"]

    def get_status_report(self, frequency: str) -> str:
        """
        生成状态报告（格式化文本）

        Args:
            frequency: 数据频率

        Returns:
            格式化的状态报告
        """
        info = self.get_data_info(frequency)

        if info is None:
            return f"❌ {frequency} 数据不存在"

        report = f"""
{'='*70}
{frequency} 数据状态报告
{'='*70}

📁 基本信息
   文件路径: {info['file_path']}
   文件大小: {info['file_size_mb']} MB
   最后更新: {info['last_update'][:19]}

📊 数据范围
   时间范围: {info['start_date']} ~ {info['end_date']}
   数据量: {info['total_rows']} 行
   品种数: {info['symbol_count']} 个

🔧 复权方式
   类型: {info['adjust_method']} - {info['adjust_method_name']}
   说明: {info['adjust_method_desc']}

📋 包含品种
   {', '.join(info['symbols'])}

📝 可用字段
   {', '.join(info['fields'])}

{'='*70}
"""
        return report

    def get_all_status(self) -> str:
        """获取所有频率的状态摘要"""
        all_freqs = self.get_all_frequencies()

        if not all_freqs:
            return "❌ 暂无可用数据"

        report = f"\n{'='*70}\n所有数据状态\n{'='*70}\n\n"

        for freq, info in all_freqs.items():
            report += f"📊 {freq} 数据\n"
            report += f"   时间: {info['start_date']} ~ {info['end_date']}\n"
            report += f"   品种: {info['symbol_count']}个\n"
            report += f"   数据量: {info['total_rows']}行\n"
            report += f"   复权: {info['adjust_method']} ({info['adjust_method_name']})\n"
            report += f"   大小: {info['file_size_mb']} MB\n\n"

        return report
