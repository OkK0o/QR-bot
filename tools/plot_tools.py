"""
PlotTools - 可视化工具

生成因子分析、回测结果的图表
"""

import os
from typing import Dict, List, Optional, Any, Union
from datetime import datetime

import pandas as pd
import numpy as np

# 延迟导入 matplotlib 避免启动时间过长
_plt = None
_sns = None


def _ensure_matplotlib():
    """确保 matplotlib 已导入"""
    global _plt, _sns
    if _plt is None:
        import matplotlib.pyplot as plt
        import matplotlib
        matplotlib.use('Agg')  # 非交互式后端
        plt.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'SimHei', 'DejaVu Sans']
        plt.rcParams['axes.unicode_minus'] = False
        _plt = plt

        try:
            import seaborn as sns
            sns.set_style("whitegrid")
            _sns = sns
        except ImportError:
            _sns = None

    return _plt, _sns


class PlotTools:
    """
    可视化工具

    使用示例:
        from tools import plot

        # IC 分析图
        plot.ic_analysis(ic_series, save_path="ic.png")

        # 分组收益图
        plot.group_returns(group_returns, save_path="groups.png")

        # 净值曲线
        plot.nav_curve(returns, save_path="nav.png")

        # 综合报告
        plot.factor_report(backtest_result, save_path="report.png")
    """

    def __init__(self, output_dir: str = "./plots"):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

    def _get_save_path(self, name: str, ext: str = "png") -> str:
        """生成保存路径"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return os.path.join(self.output_dir, f"{name}_{timestamp}.{ext}")

    def ic_analysis(
        self,
        ic_series: pd.Series,
        title: str = "IC Analysis",
        save_path: str = None
    ) -> str:
        """
        IC 分析图 (IC序列 + 累计IC + 分布)

        Args:
            ic_series: IC 时间序列
            title: 图表标题
            save_path: 保存路径

        Returns:
            图片保存路径
        """
        plt, sns = _ensure_matplotlib()

        fig, axes = plt.subplots(2, 2, figsize=(14, 10))

        ic = ic_series.dropna()

        # 1. IC 时间序列
        ax1 = axes[0, 0]
        ax1.bar(range(len(ic)), ic.values, color=['green' if x > 0 else 'red' for x in ic.values], alpha=0.7)
        ax1.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
        ax1.axhline(y=ic.mean(), color='blue', linestyle='--', label=f'Mean: {ic.mean():.4f}')
        ax1.set_title('IC Time Series')
        ax1.set_xlabel('Date')
        ax1.set_ylabel('IC')
        ax1.legend()

        # 2. 累计 IC
        ax2 = axes[0, 1]
        cumsum_ic = ic.cumsum()
        ax2.plot(range(len(cumsum_ic)), cumsum_ic.values, color='blue', linewidth=1.5)
        ax2.fill_between(range(len(cumsum_ic)), cumsum_ic.values, alpha=0.3)
        ax2.set_title('Cumulative IC')
        ax2.set_xlabel('Date')
        ax2.set_ylabel('Cumulative IC')

        # 3. IC 分布
        ax3 = axes[1, 0]
        ax3.hist(ic.values, bins=30, color='steelblue', edgecolor='white', alpha=0.7)
        ax3.axvline(x=0, color='black', linestyle='-', linewidth=1)
        ax3.axvline(x=ic.mean(), color='red', linestyle='--', label=f'Mean: {ic.mean():.4f}')
        ax3.set_title('IC Distribution')
        ax3.set_xlabel('IC')
        ax3.set_ylabel('Frequency')
        ax3.legend()

        # 4. IC 统计信息
        ax4 = axes[1, 1]
        ax4.axis('off')

        stats_text = f"""
IC Statistics
─────────────────────────
Mean:           {ic.mean():.4f}
Std:            {ic.std():.4f}
ICIR:           {ic.mean() / ic.std() if ic.std() > 0 else 0:.4f}
IC > 0:         {(ic > 0).mean():.2%}
|IC| Mean:      {ic.abs().mean():.4f}
Skewness:       {ic.skew():.4f}
Kurtosis:       {ic.kurtosis():.4f}
Min:            {ic.min():.4f}
Max:            {ic.max():.4f}
Count:          {len(ic)}
"""
        ax4.text(0.1, 0.5, stats_text, fontsize=12, fontfamily='monospace',
                verticalalignment='center', transform=ax4.transAxes)

        plt.suptitle(title, fontsize=14, fontweight='bold')
        plt.tight_layout()

        save_path = save_path or self._get_save_path("ic_analysis")
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        plt.close()

        return save_path

    def group_returns(
        self,
        group_returns: pd.DataFrame,
        title: str = "Group Returns",
        save_path: str = None
    ) -> str:
        """
        分组收益图

        Args:
            group_returns: 分组收益 DataFrame (columns = group 1,2,3...)
            title: 图表标题
            save_path: 保存路径

        Returns:
            图片保存路径
        """
        plt, sns = _ensure_matplotlib()

        fig, axes = plt.subplots(1, 2, figsize=(14, 5))

        n_groups = len(group_returns.columns)

        # 1. 各组平均收益柱状图
        ax1 = axes[0]
        means = [group_returns[g].mean() for g in group_returns.columns]
        colors = plt.cm.RdYlGn(np.linspace(0.2, 0.8, n_groups))
        bars = ax1.bar(range(1, n_groups + 1), means, color=colors, edgecolor='white')
        ax1.axhline(y=0, color='black', linestyle='-', linewidth=0.5)
        ax1.set_xlabel('Group')
        ax1.set_ylabel('Mean Return')
        ax1.set_title('Mean Return by Group')
        ax1.set_xticks(range(1, n_groups + 1))

        # 添加数值标签
        for bar, mean in zip(bars, means):
            ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height(),
                    f'{mean:.4%}', ha='center', va='bottom', fontsize=9)

        # 2. 累计收益曲线
        ax2 = axes[1]
        for g in group_returns.columns:
            cumret = (1 + group_returns[g].dropna()).cumprod()
            ax2.plot(cumret.values, label=f'Group {g}', linewidth=1.5)

        ax2.set_xlabel('Date')
        ax2.set_ylabel('Cumulative Return')
        ax2.set_title('Cumulative Return by Group')
        ax2.legend(loc='upper left')
        ax2.axhline(y=1, color='black', linestyle='--', linewidth=0.5)

        plt.suptitle(title, fontsize=14, fontweight='bold')
        plt.tight_layout()

        save_path = save_path or self._get_save_path("group_returns")
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        plt.close()

        return save_path

    def nav_curve(
        self,
        returns: pd.Series,
        benchmark: pd.Series = None,
        title: str = "NAV Curve",
        save_path: str = None
    ) -> str:
        """
        净值曲线图

        Args:
            returns: 收益率序列
            benchmark: 基准收益率序列
            title: 图表标题
            save_path: 保存路径

        Returns:
            图片保存路径
        """
        plt, sns = _ensure_matplotlib()

        fig, axes = plt.subplots(2, 1, figsize=(14, 8), gridspec_kw={'height_ratios': [3, 1]})

        returns = returns.dropna()
        nav = (1 + returns).cumprod()

        # 1. 净值曲线
        ax1 = axes[0]
        ax1.plot(nav.index, nav.values, label='Strategy', color='blue', linewidth=1.5)

        if benchmark is not None:
            bench_nav = (1 + benchmark.dropna()).cumprod()
            ax1.plot(bench_nav.index, bench_nav.values, label='Benchmark',
                    color='gray', linewidth=1, linestyle='--')

        # 绘制回撤区域
        running_max = nav.expanding().max()
        drawdown = (nav - running_max) / running_max
        ax1.fill_between(nav.index, nav.values, running_max.values,
                        alpha=0.3, color='red', label='Drawdown')

        ax1.set_ylabel('NAV')
        ax1.set_title(title)
        ax1.legend(loc='upper left')
        ax1.grid(True, alpha=0.3)

        # 2. 回撤曲线
        ax2 = axes[1]
        ax2.fill_between(drawdown.index, drawdown.values, 0, color='red', alpha=0.5)
        ax2.set_ylabel('Drawdown')
        ax2.set_xlabel('Date')
        ax2.grid(True, alpha=0.3)

        plt.tight_layout()

        save_path = save_path or self._get_save_path("nav_curve")
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        plt.close()

        return save_path

    def factor_report(
        self,
        backtest_result: Dict,
        title: str = None,
        save_path: str = None
    ) -> str:
        """
        因子综合报告图 (4合1)

        Args:
            backtest_result: run_backtest 返回的结果
            title: 图表标题
            save_path: 保存路径

        Returns:
            图片保存路径
        """
        plt, sns = _ensure_matplotlib()

        fig = plt.figure(figsize=(16, 12))

        factor_name = backtest_result.get('factor_name', 'Factor')
        target_name = backtest_result.get('target', 'return')
        title = title or f"{factor_name} vs {target_name}"

        # 获取数据
        data = backtest_result.get('data', {})
        ic_series = data.get('ic_series')
        group_returns = data.get('group_returns')
        ls_returns = data.get('ls_returns')

        if isinstance(ic_series, pd.DataFrame):
            ic_series = ic_series.iloc[:, 0]
        if isinstance(ls_returns, pd.DataFrame):
            ls_returns = ls_returns.iloc[:, 0]

        # 1. IC 时间序列 (左上)
        ax1 = fig.add_subplot(2, 2, 1)
        if ic_series is not None:
            ic = ic_series.dropna()
            colors = ['green' if x > 0 else 'red' for x in ic.values]
            ax1.bar(range(len(ic)), ic.values, color=colors, alpha=0.7, width=1)
            ax1.axhline(y=0, color='black', linewidth=0.5)
            ax1.axhline(y=ic.mean(), color='blue', linestyle='--',
                       label=f'Mean: {ic.mean():.4f}')
            ax1.set_title('IC Time Series')
            ax1.legend()

        # 2. 分组平均收益 (右上)
        ax2 = fig.add_subplot(2, 2, 2)
        if group_returns is not None:
            n_groups = len(group_returns.columns)
            means = [group_returns[g].mean() for g in group_returns.columns]
            colors = plt.cm.RdYlGn(np.linspace(0.2, 0.8, n_groups))
            bars = ax2.bar(range(1, n_groups + 1), means, color=colors)
            ax2.axhline(y=0, color='black', linewidth=0.5)
            ax2.set_xlabel('Group')
            ax2.set_ylabel('Mean Return')
            ax2.set_title('Mean Return by Group')
            ax2.set_xticks(range(1, n_groups + 1))

            for bar, mean in zip(bars, means):
                ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height(),
                        f'{mean:.3%}', ha='center', va='bottom', fontsize=8)

        # 3. 多空净值曲线 (左下)
        ax3 = fig.add_subplot(2, 2, 3)
        if ls_returns is not None:
            ls_ret = ls_returns.dropna()
            nav = (1 + ls_ret).cumprod()
            ax3.plot(nav.index, nav.values, color='blue', linewidth=1.5)

            # 回撤
            running_max = nav.expanding().max()
            ax3.fill_between(nav.index, nav.values, running_max.values,
                            alpha=0.3, color='red')

            ax3.set_ylabel('NAV')
            ax3.set_title('Long-Short NAV')
            ax3.grid(True, alpha=0.3)

        # 4. 统计信息 (右下)
        ax4 = fig.add_subplot(2, 2, 4)
        ax4.axis('off')

        ic_stats = backtest_result.get('ic', {})
        ls_stats = backtest_result.get('long_short', {})
        config = backtest_result.get('config', {})

        stats_text = f"""
Factor: {factor_name}
Target: {target_name}
Period: {config.get('date_range', 'N/A')}
Days:   {config.get('n_days', 'N/A')}

─────── IC Statistics ───────
IC Mean:    {ic_stats.get('ic_mean', 0):.4f}
ICIR:       {ic_stats.get('icir', 0):.4f}
IC > 0:     {ic_stats.get('ic_positive_ratio', 0):.2%}
t-stat:     {ic_stats.get('t_stat', 0):.3f}
p-value:    {ic_stats.get('p_value', 1):.4f}

───── Long-Short Stats ─────
Annual Ret: {ls_stats.get('annual_return', 0):.2%}
Sharpe:     {ls_stats.get('sharpe', 0):.3f}
Max DD:     {ls_stats.get('max_drawdown', 0):.2%}
Win Rate:   {ls_stats.get('win_rate', 0):.2%}
Spread:     {backtest_result.get('spread', 0):.6f}
"""
        ax4.text(0.1, 0.5, stats_text, fontsize=11, fontfamily='monospace',
                verticalalignment='center', transform=ax4.transAxes,
                bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))

        plt.suptitle(title, fontsize=14, fontweight='bold')
        plt.tight_layout()

        save_path = save_path or self._get_save_path("factor_report")
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        plt.close()

        return save_path

    def heatmap(
        self,
        data: pd.DataFrame,
        title: str = "Heatmap",
        save_path: str = None,
        cmap: str = "RdYlGn"
    ) -> str:
        """
        热力图

        Args:
            data: DataFrame
            title: 标题
            save_path: 保存路径
            cmap: 颜色映射

        Returns:
            图片保存路径
        """
        plt, sns = _ensure_matplotlib()

        fig, ax = plt.subplots(figsize=(12, 8))

        if sns:
            sns.heatmap(data, cmap=cmap, center=0, annot=True, fmt='.3f',
                       ax=ax, cbar_kws={'label': 'Value'})
        else:
            im = ax.imshow(data.values, cmap=cmap, aspect='auto')
            ax.set_xticks(range(len(data.columns)))
            ax.set_yticks(range(len(data.index)))
            ax.set_xticklabels(data.columns)
            ax.set_yticklabels(data.index)
            plt.colorbar(im, ax=ax)

        ax.set_title(title)
        plt.tight_layout()

        save_path = save_path or self._get_save_path("heatmap")
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        plt.close()

        return save_path

    def comparison_bar(
        self,
        comparison_result: Dict,
        metric: str = "icir",
        title: str = None,
        save_path: str = None
    ) -> str:
        """
        因子对比柱状图

        Args:
            comparison_result: compare_factors 返回的结果
            metric: 对比指标
            title: 标题
            save_path: 保存路径

        Returns:
            图片保存路径
        """
        plt, sns = _ensure_matplotlib()

        comparison = comparison_result.get('comparison', [])
        if not comparison:
            return None

        fig, ax = plt.subplots(figsize=(12, 6))

        factors = [r['factor'] for r in comparison]
        values = [r.get(metric, 0) for r in comparison]

        colors = plt.cm.viridis(np.linspace(0.3, 0.9, len(factors)))
        bars = ax.barh(factors, values, color=colors)

        ax.axvline(x=0, color='black', linewidth=0.5)
        ax.set_xlabel(metric.upper())
        ax.set_title(title or f"Factor Comparison ({metric.upper()})")

        # 添加数值标签
        for bar, val in zip(bars, values):
            ax.text(val, bar.get_y() + bar.get_height()/2,
                   f' {val:.4f}', va='center', fontsize=9)

        plt.tight_layout()

        save_path = save_path or self._get_save_path("comparison")
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        plt.close()

        return save_path
