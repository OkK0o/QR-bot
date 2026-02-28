"""
RiceQuant 数据更新器
直接调用现有的数据获取脚本
"""

import os
import sys
import subprocess
import pickle
from datetime import datetime, timedelta
from typing import List, Optional

import pandas as pd


class RQDataUpdater:
    """
    RiceQuant 数据更新器

    直接调用现有脚本：
    - getRiceQuantData_DayFreq.py  (日频数据)
    - getRiceQuantData_HourFreq.py (小时数据)
    - getRiceQuantData_MinFreq_org.py (分钟数据)

    复权方式说明：
    - 88: 不复权，简单拼接
    - 889: 后复权（T日平滑）- 默认使用
    """

    # 脚本映射
    SCRIPTS = {
        "1d": "getRiceQuantData_DayFreq.py",
        "60m": "getRiceQuantData_HourFreq.py",
        "30m": "getRiceQuantData_HourFreq.py",
        "15m": "getRiceQuantData_MinFreq_org.py",
        "5m": "getRiceQuantData_MinFreq_org.py",
        "1m": "getRiceQuantData_MinFreq_org.py",
    }

    def __init__(self, data_root: str, script_dir: str = None):
        """
        初始化数据更新器

        Args:
            data_root: 数据根目录
            script_dir: 脚本所在目录，默认为项目根目录
        """
        self.data_root = data_root
        self.script_dir = script_dir or os.path.dirname(os.path.dirname(os.path.dirname(__file__)))

        # 确保目录存在
        os.makedirs(data_root, exist_ok=True)

    def update_data(
        self,
        start_date: str,
        end_date: str,
        frequency: str = "1d",
        symbols: Optional[List[str]] = None,
        adjust: str = "889",
        add_recent: bool = False
    ) -> str:
        """
        更新数据（调用原始脚本）

        Args:
            start_date: 开始日期 'YYYYMMDD'
            end_date: 结束日期 'YYYYMMDD'
            frequency: 频率 '1d', '60m', '30m', '15m', '5m', '1m'
            symbols: 品种列表，如 ['RB', 'HC', 'I']，None则下载全部
            adjust: 复权方式 '88'=不复权, '889'=后复权(默认)
            add_recent: 是否添加近月数据（仅对日频有效）

        Returns:
            最终数据文件路径
        """
        time_period = f"{start_date}-{end_date}"

        # 确定使用的脚本
        script_name = self.SCRIPTS.get(frequency)
        if script_name is None:
            raise ValueError(f"不支持的频率: {frequency}")

        script_path = os.path.join(self.script_dir, script_name)

        if not os.path.exists(script_path):
            raise FileNotFoundError(f"脚本不存在: {script_path}")

        print(f"\n{'='*60}")
        print(f"数据更新任务")
        print(f"{'='*60}")
        print(f"时间范围: {start_date} - {end_date}")
        print(f"数据频率: {frequency}")
        print(f"复权方式: {adjust} ({'不复权' if adjust == '88' else '后复权'})")
        print(f"品种: {','.join(symbols) if symbols else '全部'}")
        print(f"使用脚本: {script_name}")
        print(f"{'='*60}\n")

        # 构建命令 (使用当前 Python 解释器，确保 venv 环境一致)
        cmd = [sys.executable, script_path, "-t", time_period, "-a", adjust]

        if symbols:
            cmd.extend(["-s", ",".join(symbols)])

        if add_recent:
            cmd.append("--add_recent")

        # 执行脚本
        print(f"📥 执行数据下载脚本...")
        print(f"命令: {' '.join(cmd)}\n")

        result = subprocess.run(
            cmd,
            cwd=self.script_dir,
            capture_output=False
        )

        if result.returncode != 0:
            raise RuntimeError(f"脚本执行失败，返回码: {result.returncode}")

        # 确定输出文件路径
        output_dir = os.path.join(self.script_dir, time_period)
        final_file = os.path.join(output_dir, f"future_all{frequency}data_{time_period}.txt")

        if not os.path.exists(final_file):
            raise FileNotFoundError(f"输出文件不存在: {final_file}")

        # 如果data_root不同于script_dir，复制文件
        if os.path.abspath(self.data_root) != os.path.abspath(self.script_dir):
            target_dir = os.path.join(self.data_root, time_period)
            os.makedirs(target_dir, exist_ok=True)

            import shutil
            target_file = os.path.join(target_dir, f"future_all{frequency}data_{time_period}.txt")
            shutil.copy2(final_file, target_file)
            final_file = target_file
            print(f"📁 数据已复制到: {target_file}")

        print(f"\n{'='*60}")
        print(f"✅ 数据更新完成!")
        print(f"最终文件: {final_file}")
        print(f"{'='*60}\n")

        return final_file

    def incremental_update(
        self,
        frequency: str = "1d",
        end_date: Optional[str] = None,
        symbols: Optional[List[str]] = None,
        adjust: str = "889"
    ) -> str:
        """
        增量更新数据

        Args:
            frequency: 频率
            end_date: 结束日期，默认为今天
            symbols: 品种列表
            adjust: 复权方式

        Returns:
            更新后的数据文件路径
        """
        # 查找最新的数据文件
        latest_file = self._find_latest_data_file(frequency)

        if latest_file is None:
            # 没有历史数据，全量下载
            print("未找到历史数据，将进行全量下载...")
            start_date = "20100101"
            end_date = end_date or datetime.now().strftime("%Y%m%d")
            return self.update_data(start_date, end_date, frequency, symbols, adjust)

        # 读取最新数据，获取最后日期
        with open(latest_file, 'rb') as f:
            data = pickle.load(f)

        last_date = data.index[-1]
        if isinstance(last_date, pd.Timestamp):
            last_date = last_date.strftime("%Y%m%d")
        else:
            last_date = str(last_date).replace("-", "")[:8]

        # 计算增量更新的起始日期
        start_date = (datetime.strptime(last_date, "%Y%m%d") + timedelta(days=1)).strftime("%Y%m%d")
        end_date = end_date or datetime.now().strftime("%Y%m%d")

        if start_date >= end_date:
            print(f"数据已是最新 (最后日期: {last_date})")
            return latest_file

        print(f"增量更新: {start_date} - {end_date}")

        # 下载增量数据
        new_file = self.update_data(start_date, end_date, frequency, symbols, adjust)

        # 合并历史数据和新数据
        print("\n🔄 合并历史数据...")
        merged_file = self._merge_historical_and_new(latest_file, new_file, frequency)

        return merged_file

    def _find_latest_data_file(self, frequency: str) -> Optional[str]:
        """查找最新的数据文件"""
        pattern = f"future_all{frequency}data_"

        search_dirs = [self.data_root, self.script_dir]

        files = []
        for search_dir in search_dirs:
            if not os.path.exists(search_dir):
                continue
            for root, dirs, filenames in os.walk(search_dir):
                for filename in filenames:
                    if filename.startswith(pattern) and filename.endswith('.txt'):
                        files.append(os.path.join(root, filename))

        if not files:
            return None

        files.sort(key=os.path.getmtime, reverse=True)
        return files[0]

    def _merge_historical_and_new(self, old_file: str, new_file: str, frequency: str) -> str:
        """合并历史数据和新数据"""
        with open(old_file, 'rb') as f:
            data_old = pickle.load(f)

        with open(new_file, 'rb') as f:
            data_new = pickle.load(f)

        # 合并
        data_merged = pd.concat([data_old, data_new])
        data_merged = data_merged[~data_merged.index.duplicated(keep='last')]
        data_merged = data_merged.sort_index()

        # 计算新的时间范围
        if isinstance(data_merged.index[0], pd.Timestamp):
            start_date = data_merged.index[0].strftime("%Y%m%d")
            end_date = data_merged.index[-1].strftime("%Y%m%d")
        else:
            start_date = str(data_merged.index[0]).replace("-", "")[:8]
            end_date = str(data_merged.index[-1]).replace("-", "")[:8]

        # 保存
        time_period = f"{start_date}-{end_date}"
        output_dir = os.path.join(self.data_root, time_period)
        os.makedirs(output_dir, exist_ok=True)

        merged_file = os.path.join(output_dir, f"future_all{frequency}data_{time_period}.txt")

        with open(merged_file, 'wb') as f:
            pickle.dump(data_merged, f)

        csv_file = os.path.join(output_dir, f"future_all{frequency}data_{time_period}.csv")
        data_merged.to_csv(csv_file)

        print(f"✅ 数据合并完成: {merged_file}")
        print(f"   总行数: {len(data_merged)}")

        return merged_file
