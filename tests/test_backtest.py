"""
测试 BacktestSkill
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.data import DataManager
from skills import FactorSkill, BacktestSkill
import tools


def test_backtest_skill():
    """测试完整的回测流程"""
    print("=" * 60)
    print("测试 BacktestSkill")
    print("=" * 60)

    # 初始化
    dm = DataManager()
    factor_skill = FactorSkill(dm)
    backtest_skill = BacktestSkill(dm)

    # 1. 检查因子是否存在
    print("\n[1] 检查因子...")
    factor_info = tools.workspace.get('factor', 'momentum_20d')

    if factor_info is None:
        print("    因子不存在，创建...")
        result = factor_skill.generate_factor("20日动量因子", name="momentum_20d")
        if not result['success']:
            print(f"    因子创建失败: {result.get('message')}")
            return False
        print(f"    因子创建成功: {result['name']}")

        # 计算因子值
        print("\n[2] 计算因子值...")
        calc_result = factor_skill.calculate_factor("momentum_20d")
        if not calc_result['success']:
            print(f"    计算失败: {calc_result.get('message')}")
            return False
        print(f"    计算成功: shape={calc_result['shape']}")
    else:
        print(f"    因子已存在: {factor_info['name']}, status={factor_info.get('status')}")

    # 3. 运行回测
    print("\n[3] 运行回测...")
    bt_result = backtest_skill.run_backtest(
        factor_name="momentum_20d",
        price_field="openw",
        holding_period=1,
        n_groups=5,
        cost=0.0001,  # 0.01% 交易成本
        save=True
    )

    if not bt_result['success']:
        print(f"    回测失败: {bt_result.get('message')}")
        return False

    print(f"    回测成功!")
    print(f"    日期范围: {bt_result['config']['date_range']}")
    print(f"    交易天数: {bt_result['config']['n_days']}")

    # 4. 显示 IC 分析
    print("\n[4] IC 分析:")
    ic = bt_result['ic']
    print(f"    IC 均值: {ic.get('ic_mean', 0):.4f}")
    print(f"    ICIR: {ic.get('icir', 0):.3f}")
    print(f"    IC > 0 占比: {ic.get('ic_positive_ratio', 0):.2%}")

    # 5. 显示分组收益
    print("\n[5] 分组收益:")
    for g in range(1, 6):
        gr = bt_result['group_returns'].get(f'group_{g}', {})
        print(f"    Group {g}: 日均 {gr.get('mean_return', 0):.4%}, 累计 {gr.get('cumulative', 0):.2%}")

    print(f"    多空价差 (日均): {bt_result['spread']:.6f}")

    # 6. 显示多空绩效
    print("\n[6] 多空组合:")
    ls = bt_result['long_short']
    print(f"    年化收益: {ls.get('annual_return', 0):.2%}")
    print(f"    夏普比率: {ls.get('sharpe', 0):.3f}")
    print(f"    最大回撤: {ls.get('max_drawdown', 0):.2%}")
    print(f"    胜率: {ls.get('win_rate', 0):.2%}")

    # 7. 测试列表功能
    print("\n[7] 列出回测记录:")
    list_result = backtest_skill.list_backtests()
    print(f"    共 {list_result['count']} 条记录")
    for bt in list_result['backtests'][:3]:
        print(f"    - {bt['name']}: ICIR={bt['icir']}, Sharpe={bt['sharpe']}")

    # 8. 测试快速报告
    print("\n[8] 快速报告:")
    report = backtest_skill.quick_report("momentum_20d")
    print(report)

    print("\n" + "=" * 60)
    print("测试完成!")
    print("=" * 60)

    return True


def test_workspace_structure():
    """验证 workspace 目录结构"""
    print("\n[验证 workspace 结构]")

    summary = tools.workspace.get_summary()
    print(f"因子数: {summary['factors']['count']}")
    print(f"回测数: {summary['backtests']['count']}")

    # 检查回测目录
    import os
    backtests_dir = os.path.join(tools.workspace.workspace_root, 'backtests')
    if os.path.exists(backtests_dir):
        print(f"\nbacktests/ 目录内容:")
        for item in os.listdir(backtests_dir):
            item_path = os.path.join(backtests_dir, item)
            if os.path.isdir(item_path):
                print(f"  {item}/")
                for f in os.listdir(item_path):
                    print(f"    - {f}")


if __name__ == "__main__":
    success = test_backtest_skill()
    if success:
        test_workspace_structure()
