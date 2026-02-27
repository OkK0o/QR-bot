"""
因子计算流程测试
"""

import os
import sys

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import numpy as np
import tools


def load_test_data():
    """加载测试数据"""
    from core.data import DataManager
    dm = DataManager()
    return dm.load_data(frequency='1d')


def test_tools_data():
    """测试 tools.data"""
    print("=" * 60)
    print("测试 tools.data")
    print("=" * 60)

    data = load_test_data()
    print(f"数据形状: {data.shape}")

    # 测试获取品种列表
    symbols = tools.data.get_symbols(data)
    print(f"品种数量: {len(symbols)}")
    print(f"前10个品种: {symbols[:10]}")

    # 测试获取字段列表
    fields = tools.data.get_fields(data)
    print(f"字段数量: {len(fields)}")
    print(f"字段: {fields}")

    # 测试获取单个字段
    close = tools.data.get_field(data, 'close')
    print(f"\nclose 字段形状: {close.shape}")
    print(f"close 预览:\n{close.tail(3)}")

    # 测试过滤
    filtered = tools.data.filter(data, symbols=['RB', 'HC', 'I'],
                                  start_date='20200101', end_date='20201231')
    print(f"\n过滤后形状: {filtered.shape}")

    # 测试获取收益率
    returns = tools.data.get_returns(data, price_field='close', periods=1, forward=True)
    print(f"\n收益率形状: {returns.shape}")
    print(f"收益率预览:\n{returns.tail(3)}")

    print("\ntools.data 测试通过")
    return data


def test_tools_stat(data):
    """测试 tools.stat"""
    print("\n" + "=" * 60)
    print("测试 tools.stat")
    print("=" * 60)

    close = tools.data.get_field(data, 'close')

    # 测试时序变换
    print("时序变换测试:")

    ma20 = tools.stat.ts_mean(close, 20)
    print(f"  ts_mean(20): {ma20.shape}")

    std20 = tools.stat.ts_std(close, 20)
    print(f"  ts_std(20): {std20.shape}")

    momentum = tools.stat.ts_momentum(close, 20)
    print(f"  ts_momentum(20): {momentum.shape}")

    # 测试截面变换
    print("\n截面变换测试:")
    returns = close.pct_change()

    ranked = tools.stat.cs_rank(returns)
    print(f"  cs_rank: {ranked.shape}")

    zscore = tools.stat.cs_zscore(returns)
    print(f"  cs_zscore: {zscore.shape}")

    print("\ntools.stat 测试通过")


def test_tools_calc(data):
    """测试 tools.calc"""
    print("\n" + "=" * 60)
    print("测试 tools.calc")
    print("=" * 60)

    # 构造因子和收益率
    close = tools.data.get_field(data, 'close')
    factor = tools.stat.ts_momentum(close, 20)  # 动量因子
    returns = tools.data.get_returns(data, 'close', periods=1, forward=True)

    # 去掉 NaN 过多的数据
    factor = factor.dropna(how='all', axis=1).dropna(how='all', axis=0)
    returns = returns.dropna(how='all', axis=1).dropna(how='all', axis=0)

    print(f"因子形状: {factor.shape}")
    print(f"收益率形状: {returns.shape}")

    # 对齐
    factor, returns = tools.data.align(factor, returns)
    print(f"对齐后: factor={factor.shape}, returns={returns.shape}")

    # 测试 IC
    ic = tools.calc.ic(factor, returns)
    print(f"\nIC 序列: {len(ic)}")
    print(f"IC 均值: {ic.mean():.4f}")
    print(f"IC 标准差: {ic.std():.4f}")

    # 测试 IC 汇总
    ic_summary = tools.calc.ic_summary(ic)
    print(f"\nIC 汇总:")
    for k, v in ic_summary.items():
        if isinstance(v, float):
            print(f"  {k}: {v:.4f}")
        else:
            print(f"  {k}: {v}")

    # 测试分组收益
    group_returns = tools.calc.quantile_returns(factor, returns, n_groups=5)
    print(f"\n分组收益形状: {group_returns.shape}")
    print(f"各组平均收益:")
    for g in group_returns.columns:
        print(f"  组{g}: {group_returns[g].mean():.6f}")

    # 测试多空收益
    ls_returns = tools.calc.long_short_returns(factor, returns, n_groups=5)
    print(f"\n多空收益: {ls_returns.mean():.6f}")

    # 测试绩效指标
    perf = tools.calc.performance_summary(ls_returns.dropna())
    print(f"\n绩效汇总:")
    for k, v in perf.items():
        if isinstance(v, float):
            print(f"  {k}: {v:.4f}")

    print("\ntools.calc 测试通过")


def test_factor_generation():
    """测试因子生成 (规则匹配)"""
    print("\n" + "=" * 60)
    print("测试因子生成")
    print("=" * 60)

    data = load_test_data()

    # 测试动量因子生成的代码
    print("测试 20日动量因子:")
    close = tools.data.get_field(data, 'close')
    momentum = tools.stat.ts_momentum(close, 20)
    print(f"  形状: {momentum.shape}")
    print(f"  最后3行:\n{momentum.tail(3)}")

    # 测试波动率因子
    print("\n测试 20日波动率因子:")
    returns = close.pct_change()
    volatility = tools.stat.ts_std(returns, 20)
    print(f"  形状: {volatility.shape}")
    print(f"  最后3行:\n{volatility.tail(3)}")

    # 测试均线偏离因子
    print("\n测试 20日均线偏离因子:")
    ma = tools.stat.ts_mean(close, 20)
    ma_deviation = (close - ma) / ma
    print(f"  形状: {ma_deviation.shape}")
    print(f"  最后3行:\n{ma_deviation.tail(3)}")

    # 测试 RSI 因子
    print("\n测试 14日RSI因子:")
    delta = close.diff()
    gain = delta.where(delta > 0, 0)
    loss = -delta.where(delta < 0, 0)
    avg_gain = tools.stat.ts_mean(gain, 14)
    avg_loss = tools.stat.ts_mean(loss, 14)
    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    print(f"  形状: {rsi.shape}")
    print(f"  最后3行:\n{rsi.tail(3)}")

    print("\n因子生成测试通过")


def test_custom_metric():
    """测试自定义指标"""
    print("\n" + "=" * 60)
    print("测试自定义指标 (add_tool)")
    print("=" * 60)

    # 添加一个自定义指标
    tools.add_tool('metric', 'test_sortino', '''
def test_sortino(returns, rf=0.0):
    """简化版 Sortino"""
    excess = returns - rf
    downside = excess[excess < 0]
    if len(downside) == 0:
        return float('inf')
    return excess.mean() / downside.std() * (252 ** 0.5)
''', '测试Sortino比率', save=False)

    # 使用
    data = load_test_data()
    returns = tools.data.get_returns(data, 'close', periods=1, forward=True)
    rb_returns = returns['RB'].dropna()

    sortino = tools.calc.compute('test_sortino', rb_returns)
    print(f"RB Sortino: {sortino:.4f}")

    # 验证
    sharpe = tools.calc.sharpe(rb_returns)
    print(f"RB Sharpe: {sharpe:.4f}")

    # 清理
    tools.remove_tool('metric', 'test_sortino')

    print("\n自定义指标测试通过")


def run_all_tests():
    """运行所有测试"""
    print("开始测试...")
    print()

    try:
        data = test_tools_data()
        test_tools_stat(data)
        test_tools_calc(data)
        test_factor_generation()
        test_custom_metric()

        print("\n" + "=" * 60)
        print("所有测试通过!")
        print("=" * 60)

    except Exception as e:
        print(f"\n测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

    return True


if __name__ == "__main__":
    run_all_tests()
