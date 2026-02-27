"""
测试 StrategySkill
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.data import DataManager
from skills import FactorSkill, StrategySkill
import tools


def test_strategy_skill():
    """测试完整的策略流程"""
    print("=" * 60)
    print("测试 StrategySkill")
    print("=" * 60)

    # 初始化
    dm = DataManager()
    factor_skill = FactorSkill(dm)
    strategy_skill = StrategySkill(dm)

    # 1. 确保因子存在
    print("\n[1] 检查因子...")
    if not tools.workspace.get('factor', 'momentum_20d'):
        print("    创建 momentum_20d 因子...")
        factor_skill.generate_factor("20日动量因子", name="momentum_20d")
        factor_skill.calculate_factor("momentum_20d")

    # 创建第二个因子用于多因子测试
    if not tools.workspace.get('factor', 'volatility_20d'):
        print("    创建 volatility_20d 因子...")
        factor_skill.generate_factor("20日波动率因子", name="volatility_20d")
        factor_skill.calculate_factor("volatility_20d")

    print("    因子准备完成")

    # 2. 创建单因子策略
    print("\n[2] 创建单因子策略...")

    # 先删除已存在的策略
    tools.workspace.delete('strategy', 'momentum_strategy')

    result = strategy_skill.create_strategy(
        name="momentum_strategy",
        description="动量单因子策略",
        strategy_type="single_factor",
        config={
            "factor_name": "momentum_20d",
            "top_n": 5,
            "bottom_n": 5
        }
    )

    if result['success']:
        print(f"    策略创建成功: {result['name']}")
    else:
        print(f"    策略创建失败: {result.get('message')}")
        return False

    # 3. 策略回测
    print("\n[3] 单因子策略回测...")
    bt_result = strategy_skill.backtest_strategy(
        name="momentum_strategy",
        cost=0.0001,
        save=True
    )

    if not bt_result['success']:
        print(f"    回测失败: {bt_result.get('message')}")
        return False

    print(f"    回测成功!")
    print(f"    日期范围: {bt_result['config']['start_date']} ~ {bt_result['config']['end_date']}")
    print(f"    交易天数: {bt_result['config']['n_days']}")

    perf = bt_result['performance']
    print(f"\n    [绩效]")
    print(f"    年化收益: {perf.get('annual_return', 0):.2%}")
    print(f"    夏普比率: {perf.get('sharpe', 0):.3f}")
    print(f"    最大回撤: {perf.get('max_drawdown', 0):.2%}")

    stats = bt_result['statistics']
    print(f"\n    [统计]")
    print(f"    平均持仓: {stats['avg_position_count']:.1f}")
    print(f"    平均换手: {stats['avg_turnover_rate']:.2%}")

    # 4. 创建多因子策略
    print("\n[4] 创建多因子策略...")

    tools.workspace.delete('strategy', 'multi_factor_strategy')

    result = strategy_skill.combine_factors(
        name="multi_factor_strategy",
        factors=[
            {"name": "momentum_20d", "weight": 0.6},
            {"name": "volatility_20d", "weight": -0.4}  # 低波动做多
        ],
        method="custom_weight",
        top_n=5,
        bottom_n=5
    )

    if result['success']:
        print(f"    策略创建成功: {result['name']}")
    else:
        print(f"    策略创建失败: {result.get('message')}")
        return False

    # 5. 多因子策略回测
    print("\n[5] 多因子策略回测...")
    bt_result = strategy_skill.backtest_strategy(
        name="multi_factor_strategy",
        cost=0.0001,
        save=True
    )

    if not bt_result['success']:
        print(f"    回测失败: {bt_result.get('message')}")
        return False

    perf = bt_result['performance']
    print(f"    年化收益: {perf.get('annual_return', 0):.2%}")
    print(f"    夏普比率: {perf.get('sharpe', 0):.3f}")
    print(f"    最大回撤: {perf.get('max_drawdown', 0):.2%}")

    # 6. 列出所有策略
    print("\n[6] 列出所有策略:")
    list_result = strategy_skill.list_strategies()
    for s in list_result['strategies']:
        print(f"    - {s['name']}: {s['description']}")

    # 7. 快速报告
    print("\n[7] 策略报告:")
    report = strategy_skill.quick_report("momentum_strategy")
    print(report)

    print("\n" + "=" * 60)
    print("测试完成!")
    print("=" * 60)

    return True


def test_workspace_summary():
    """显示工作空间摘要"""
    print("\n[工作空间摘要]")
    summary = tools.workspace.get_summary()

    print(f"因子数: {summary['factors']['count']}")
    for f in summary['factors']['items']:
        print(f"  - {f['name']}: {f['description']}")

    print(f"\n策略数: {summary['strategys']['count']}")
    for s in summary['strategys']['items']:
        print(f"  - {s['name']}: {s['description']}")

    print(f"\n回测数: {summary['backtests']['count']}")


if __name__ == "__main__":
    success = test_strategy_skill()
    if success:
        test_workspace_summary()
