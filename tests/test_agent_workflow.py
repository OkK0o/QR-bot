"""
Agent 完整工作流测试

测试流程: 创建因子 → 计算 → 回测 → 可视化 → 入库
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.data import DataManager
from skills import FactorSkill, BacktestSkill, PlotSkill
import tools


def test_agent_workflow():
    """完整工作流测试"""
    print("=" * 60)
    print("Agent 完整工作流测试")
    print("=" * 60)

    # 初始化
    print("\n[1/5] 初始化数据管理器...")
    dm = DataManager()
    info = dm.get_data_info()
    print(f"  数据状态: exists={info.get('exists', False)}")

    if info.get('exists'):
        print(f"  数据范围: {info.get('start_date', 'N/A')} ~ {info.get('end_date', 'N/A')}")
        print(f"  品种数量: {info.get('symbol_count', 0)}")

    # 创建 Skills
    factor_skill = FactorSkill(dm)
    backtest_skill = BacktestSkill(dm)
    plot_skill = PlotSkill(dm)

    # ========== 测试1: 20日动量因子 ==========
    print("\n" + "=" * 60)
    print("[2/5] 创建因子: 20日动量因子")
    print("=" * 60)

    # 先检查是否已存在
    existing = factor_skill.list_factors()
    factor_name = "momentum_20d"

    if factor_name not in [f['name'] for f in existing.get('factors', [])]:
        # 使用规则引擎生成因子
        result = factor_skill.generate_factor(
            idea="20日动量因子",
            name=factor_name,
            category="momentum"
        )
        print(f"  创建结果: success={result.get('success')}")
    else:
        print(f"  因子已存在: {factor_name}")

    # 计算因子值
    print("\n[3/5] 计算因子值...")
    calc_result = factor_skill.calculate_factor(factor_name)
    print(f"  计算结果: success={calc_result.get('success')}")
    if calc_result.get('success'):
        print(f"  值形状: {calc_result.get('shape', 'N/A')}")
        print(f"  日期范围: {calc_result.get('date_range', 'N/A')}")
    else:
        print(f"  错误: {calc_result.get('message', 'Unknown error')}")

    # 运行回测
    print("\n" + "=" * 60)
    print("[4/5] 运行回测")
    print("=" * 60)

    # 使用默认 target (return_1d_open)
    bt_result = backtest_skill.run_backtest(factor_name, save=True)
    print(f"  回测结果: success={bt_result.get('success')}")

    if bt_result.get('success'):
        ic_stats = bt_result.get('ic', {})
        ls_stats = bt_result.get('long_short', {})

        print(f"\n  IC 统计:")
        print(f"    IC Mean:  {ic_stats.get('ic_mean', 0):.4f}")
        print(f"    ICIR:     {ic_stats.get('icir', 0):.4f}")
        print(f"    IC > 0:   {ic_stats.get('ic_positive_ratio', 0):.2%}")
        print(f"    t-stat:   {ic_stats.get('t_stat', 0):.3f}")

        print(f"\n  多空组合:")
        print(f"    年化收益: {ls_stats.get('annual_return', 0):.2%}")
        print(f"    Sharpe:   {ls_stats.get('sharpe', 0):.3f}")
        print(f"    最大回撤: {ls_stats.get('max_drawdown', 0):.2%}")
        print(f"    胜率:     {ls_stats.get('win_rate', 0):.2%}")

        print(f"\n  多空价差:  {bt_result.get('spread', 0):.6f}")
        print(f"  回测名称:  {bt_result.get('backtest_name', 'N/A')}")
    else:
        print(f"  错误: {bt_result.get('message', 'Unknown error')}")

    # 生成可视化
    print("\n" + "=" * 60)
    print("[5/5] 生成可视化图表")
    print("=" * 60)

    backtest_name = bt_result.get('backtest_name')
    if backtest_name:
        plot_result = plot_skill.plot_factor(backtest_name=backtest_name, charts=['all'])
        print(f"  绑定结果: success={plot_result.get('success')}")

        if plot_result.get('success'):
            for chart in plot_result.get('charts', []):
                print(f"    - {chart['type']}: {chart['path']}")
        else:
            print(f"  错误: {plot_result.get('message', 'Unknown error')}")

    # 验证入库
    print("\n" + "=" * 60)
    print("验证入库结果")
    print("=" * 60)

    # 列出因子
    factors = factor_skill.list_factors()
    print(f"\n已保存因子 ({len(factors.get('factors', []))}):")
    for f in factors.get('factors', []):
        print(f"  - {f['name']}: {f.get('description', '')[:40]}")

    # 列出回测
    backtests = backtest_skill.list_backtests()
    print(f"\n已保存回测 ({len(backtests.get('backtests', []))}):")
    for bt in backtests.get('backtests', [])[:5]:  # 最多显示5个
        print(f"  - {bt['name']}: IC={bt.get('ic_mean', 0):.4f}, ICIR={bt.get('icir', 0):.4f}")

    print("\n" + "=" * 60)
    print("工作流测试完成!")
    print("=" * 60)

    return bt_result


def test_custom_target():
    """测试自定义 target"""
    print("\n" + "=" * 60)
    print("测试自定义 Target")
    print("=" * 60)

    dm = DataManager()
    # DataManager 会按需加载数据

    backtest_skill = BacktestSkill(dm)

    # 查看可用 targets
    targets = backtest_skill.list_targets()
    print(f"\n可用 Targets:")
    for name, info in targets.get('targets', {}).items():
        print(f"  - {name}: {info.get('description', '')}")

    # 使用 5日收益率 target
    print("\n使用 5日收益率 target 回测...")
    bt_result = backtest_skill.run_backtest(
        "momentum_20d",
        target="return_5d_open",
        save=True
    )

    if bt_result.get('success'):
        print(f"  IC Mean: {bt_result['ic'].get('ic_mean', 0):.4f}")
        print(f"  ICIR:    {bt_result['ic'].get('icir', 0):.4f}")
    else:
        print(f"  错误: {bt_result.get('message')}")

    return bt_result


def test_multiple_factors():
    """测试多因子对比"""
    print("\n" + "=" * 60)
    print("测试多因子创建和对比")
    print("=" * 60)

    dm = DataManager()
    # DataManager 会按需加载数据

    factor_skill = FactorSkill(dm)
    backtest_skill = BacktestSkill(dm)
    plot_skill = PlotSkill(dm)

    # 创建波动率因子
    vol_factor_name = "volatility_20d"
    existing = factor_skill.list_factors()

    if vol_factor_name not in [f['name'] for f in existing.get('factors', [])]:
        vol_code = '''
def calculate_factor(df, tools):
    """
    20日波动率因子
    计算过去20日收益率的标准差
    """
    close = tools.data.get_field(df, 'closew')
    returns = close.pct_change()
    volatility = tools.stat.ts_std(returns, 20)
    # 取负值: 低波动率 → 高因子值
    return -volatility
'''
        result = factor_skill.create_factor(
            name=vol_factor_name,
            description="20日波动率因子: 过去20日收益率标准差的负值",
            code=vol_code
        )
        print(f"  创建 {vol_factor_name}: {result.get('success')}")

    # 计算
    factor_skill.calculate_factor(vol_factor_name)

    # 回测
    bt_result = backtest_skill.run_backtest(vol_factor_name, save=True)
    if bt_result.get('success'):
        print(f"  {vol_factor_name} ICIR: {bt_result['ic'].get('icir', 0):.4f}")

    # 对比
    print("\n因子对比:")
    compare_result = backtest_skill.compare_factors(
        ["momentum_20d", "volatility_20d"],
        metric="icir"
    )

    if compare_result.get('success'):
        for r in compare_result.get('comparison', []):
            print(f"  {r['factor']}: IC={r.get('ic_mean', 0):.4f}, ICIR={r.get('icir', 0):.4f}")

    return compare_result


if __name__ == "__main__":
    # 运行完整工作流测试
    test_agent_workflow()

    # 测试自定义 target
    test_custom_target()

    # 测试多因子
    test_multiple_factors()
