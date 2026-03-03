# 分钟级因子设计方案

## 任务定义

- **预测频率**: 每分钟预测一次
- **预测目标**: 未来60分钟的收益/方向
- **数据频率**: 分钟级Level2数据（主力+次主力）

---

## 一、核心设计问题

### 1.1 时间尺度的层次结构

```
数据层级：
├─ 原始数据: 1分钟 bar
├─ 快速信号: 1-5分钟聚合
├─ 中期信号: 10-30分钟聚合
├─ 慢速信号: 60-240分钟聚合
└─ 预测目标: 未来60分钟

关键矛盾：
- 太短的窗口 → 噪声大，不稳定
- 太长的窗口 → 信号滞后，失去预测力
```

### 1.2 预测目标的定义

需要明确预测什么：

| 预测目标 | 定义 | 适用场景 |
|---------|------|---------|
| **方向** | `sign(ret_60min)` | 分类问题，做多/做空决策 |
| **收益率** | `(close[t+60] - close[t]) / close[t]` | 回归问题，预测收益幅度 |
| **最大收益** | `max(high[t:t+60]) / close[t] - 1` | 捕捉最优进场点 |
| **最小收益** | `min(low[t:t+60]) / close[t] - 1` | 风险管理 |
| **实现收益** | `(vwap[t:t+60] - close[t]) / close[t]` | 更贴近实际执行 |

**建议**: 先从**方向预测**开始（二分类），稳定后再做收益率预测。

---

## 二、数据聚合策略

### 2.1 多时间尺度聚合 (Multi-Timeframe)

不要只用1分钟数据，而是构建**多个时间尺度**的特征：

```python
# 示例：从1分钟数据聚合到多个时间尺度
time_scales = {
    # 快速信号
    '1min': 1,       # 原始频率
    '5min': 5,       # 5分钟聚合
    '15min': 15,     # 15分钟聚合

    # 中速信号
    '30min': 30,     # 30分钟聚合
    '60min': 60,     # 60分钟聚合 (1小时)

    # 慢速信号
    '240min': 240,   # 4小时聚合

    # 长期信号 ⭐ 新增
    '1D': 240 * 1,   # 日线 (假设每天4小时交易)
    '3D': 240 * 3,   # 3日线
    '5D': 240 * 5,   # 周线
}

# 每个时间尺度分别计算基本粒子
for name, scale in time_scales.items():
    resampled = resample_data(data_1min, f'{scale}min')
    features[f'basis_{name}'] = compute_basis(resampled)
    features[f'vol_ratio_{name}'] = compute_vol_ratio(resampled)
```

**原则**:
- 预测60分钟 → 需要包含日线级别的长期信号作为背景
- 去量纲分母 → 用3-5天的窗口，保持极致稳定

### 2.2 聚合方法的选择

不同字段用不同聚合方式：

| 字段类型 | 聚合方法 | 原因 |
|---------|---------|------|
| `open` | `first()` | 开盘价取第一根K线 |
| `close` | `last()` | 收盘价取最后一根K线 |
| `high` | `max()` | 最高价取最大值 |
| `low` | `min()` | 最低价取最小值 |
| `volume` | `sum()` | 成交量累加 |
| `open_interest` | `last()` | 持仓量取最新值 |
| `vwap` | `weighted_mean()` | 成交量加权平均价 |

```python
def resample_ohlcv(data_1min, freq='5min'):
    """聚合OHLCV数据"""
    return data_1min.resample(freq).agg({
        'open': 'first',
        'high': 'max',
        'low': 'min',
        'close': 'last',
        'volume': 'sum',
        'open_interest': 'last',
    })
```

---

## 三、基本粒子的时间尺度设计

### 3.1 快速粒子 (1-5分钟)

捕捉**短期动量和微观结构**：

| 粒子名称 | 计算窗口 | 说明 |
|---------|---------|------|
| `return_1min` | 1分钟 | 瞬时收益率 |
| `return_5min` | 5分钟 | 短期动量 |
| `volume_surge_1min` | `volume / mean(volume, 5min)` | 成交量突增 |
| `price_momentum_5min` | 5分钟动量 | 短期趋势 |
| `bid_ask_spread_1min` | 1分钟 | 盘口流动性 |
| `order_imbalance_1min` | 1分钟 | 买卖不平衡 |
| `basis_change_1min` | 1分钟基差变化 | 主次价差动态 |

### 3.2 中速粒子 (10-30分钟)

捕捉**中期趋势和结构变化**：

| 粒子名称 | 计算窗口 | 说明 |
|---------|---------|------|
| `return_15min` | 15分钟 | 中期动量 |
| `realized_vol_30min` | 30分钟滚动波动率 | 中期波动 |
| `volume_ratio_15min` | 15分钟主次成交量比 | 流动性迁移 |
| `correlation_30min` | 30分钟主次相关性 | 联动关系 |
| `basis_zscore_30min` | `(basis - mean(basis, 30min)) / std(basis, 30min)` | 基差偏离 |

### 3.3 慢速粒子 (60-240分钟)

提供**日内趋势背景**：

| 粒子名称 | 计算窗口 | 说明 |
|---------|---------|------|
| `trend_direction_60min` | 60分钟趋势 | 日内趋势方向 |
| `vwap_deviation_60min` | `(price - vwap_60min) / vwap_60min` | 偏离VWAP程度 |
| `vol_regime_240min` | 240分钟波动率状态 | 高/低波环境 |
| `basis_mean_120min` | 120分钟基差均值 | 日内基差水平 |

### 3.4 长期粒子 (1-5天) ⭐ 新增

提供**跨日稳定基准和长期趋势**：

| 粒子名称 | 计算窗口 | 说明 |
|---------|---------|------|
| `trend_1D` | 1天 (240分钟) | 日线趋势方向 |
| `trend_3D` | 3天 (720分钟) | 多日趋势方向 |
| `basis_mean_3D` | 3天均值 | 长期基差中枢 |
| `vol_mean_5D` | 5天均值 | 长期波动率基准 |
| `price_ma_5D` | 5天均线 | 价格长期均值 |
| `volume_ma_5D` | 5天成交量均值 | 成交量长期基准 |
| `oi_trend_3D` | 3天持仓变化 | 持仓长期趋势 |
| `correlation_5D` | 5天主次相关性 | 长期联动关系 |

**用途**：
1. **去量纲分母**: 用3-5天均值作为稳定基准
2. **长期趋势**: 判断日内操作是顺势还是逆势
3. **状态识别**: 识别多日级别的市场状态

### 3.5 跨尺度粒子

比较不同时间尺度的差异：

| 粒子名称 | 计算方法 | 说明 |
|---------|---------|------|
| `momentum_divergence` | `momentum_5min - momentum_60min` | 短期与长期动量背离 |
| `vol_expansion` | `vol_5min / vol_60min` | 波动率扩张 |
| `volume_acceleration` | `volume_5min / volume_30min` | 成交量加速 |

---

## 四、算符的窗口长度设计

### 4.1 窗口长度原则

```
预测周期 = 60分钟

快速信号窗口 < 预测周期:
  - 1-30分钟: 捕捉短期变化

稳定基准窗口 ≥ 预测周期:
  - 60-240分钟: 去量纲、提供稳定基准

规则:
1. 信号提取窗口: 5-30分钟（灵敏）
2. 标准化窗口: 60-120分钟（稳定）
3. 长期基准: 240分钟（一天）
```

### 4.2 具体窗口建议

| 算符类型 | 信号窗口 | 基准窗口 | 示例 |
|---------|---------|---------|------|
| `ts_momentum` | 5-15分钟 | - | `ts_momentum(price, 10min)` |
| `ts_std` | 30分钟 | - | `ts_std(return, 30min)` |
| `ts_zscore` | 信号20分钟 | 基准60分钟 | `(x - mean_60min) / std_60min` |
| `ts_mean` (去量纲用) | - | 60-120分钟 | `basis / ts_mean(price, 120min)` |
| `correlation` | 30-60分钟 | - | `correlation(main, sub, 60min)` |

### 4.3 示例：多尺度因子

```python
# 基本粒子（1分钟数据）
basis_1min = main_close_1min - sub_close_1min

# 多时间尺度特征
features = {
    # 快速信号（5分钟）
    'basis_momentum_5min': ts_momentum(basis_1min, 5),

    # 中速信号（30分钟）
    'basis_zscore_30min': ts_zscore(basis_1min, 30),

    # 慢速基准（120分钟，用于去量纲）
    'basis_normalized': basis_1min / ts_mean(abs(basis_1min), 120),

    # 跨尺度组合
    'basis_acceleration': ts_momentum(basis_1min, 5) - ts_momentum(basis_1min, 30),
}
```

---

## 五、完整因子示例（分钟级）

### 示例1: 基差动量因子（多尺度）

```python
# 数据：1分钟频率
main_1min = load_data('main', freq='1min')
sub_1min = load_data('sub', freq='1min')

# 基本粒子
basis = main_1min['close'] - sub_1min['close']

# 多尺度特征
basis_5min = basis.resample('5min').last()
basis_30min = basis.resample('30min').last()
basis_120min = basis.resample('120min').last()

# 算符组合
factor = {
    # 短期动量（5分钟）
    'short_momentum': ts_momentum(basis_5min, 3),  # 过去3个5分钟bar

    # 中期均值回归（30分钟）
    'mean_reversion': ts_zscore(basis_30min, 10),  # 过去10个30分钟bar

    # 去量纲（分母用120分钟保持稳定）
    'normalized_basis': basis / ts_mean(abs(basis_120min), 4),  # 过去4个120分钟bar = 8小时
}

# 最终因子（组合多尺度）
final_factor = (
    0.5 * factor['short_momentum'] +
    0.3 * factor['mean_reversion'] +
    0.2 * factor['normalized_basis']
)
```

### 示例2: 流动性迁移因子

```python
# 基本粒子（1分钟数据）
volume_ratio = main_volume_1min / sub_volume_1min

# 多尺度聚合
vol_ratio_5min = volume_ratio.resample('5min').mean()
vol_ratio_15min = volume_ratio.resample('15min').mean()
vol_ratio_60min = volume_ratio.resample('60min').mean()

# 因子构建
factor = {
    # 快速变化（5分钟窗口内的变化）
    'rapid_shift': vol_ratio_5min - vol_ratio_5min.shift(1),

    # 中速趋势（15分钟动量）
    'migration_trend': ts_momentum(vol_ratio_15min, 3),  # 过去3个15分钟bar = 45分钟

    # 偏离长期均值（60分钟作为基准）
    'deviation': (vol_ratio_15min - ts_mean(vol_ratio_60min, 4)) / ts_std(vol_ratio_60min, 4),
}

# 组合
final_factor = cs_rank(
    factor['rapid_shift'] * 0.3 +
    factor['migration_trend'] * 0.4 +
    factor['deviation'] * 0.3
)
```

### 示例3: 波动率状态切换因子

```python
# 基本粒子
return_1min = (close_1min - close_1min.shift(1)) / close_1min.shift(1)

# 多尺度波动率
vol_5min = return_1min.rolling(5).std()
vol_30min = return_1min.rolling(30).std()
vol_120min = return_1min.rolling(120).std()

# 状态识别
vol_regime = if_then_else(
    vol_30min > ts_mean(vol_120min, 2),  # 当前30分钟波动 > 过去4小时均值
    'high_vol',
    'low_vol'
)

# 基差策略（状态切换）
basis = main_close_1min - sub_close_1min
factor = regime_switch(
    # 高波动：追趋势（短窗口）
    ts_momentum(basis.resample('5min').last(), 3),

    # 低波动：均值回归（长窗口）
    ts_zscore(basis.resample('15min').last(), 10),

    # 状态指示
    vol_regime
)
```

---

## 六、避免过拟合的关键技巧

### 6.1 数据泄露防范

```python
# ❌ 错误：未来数据泄露
factor = ts_zscore(basis, window=60)  # 包含了未来30分钟的均值和标准差

# ✅ 正确：只用历史数据
factor = (basis - ts_mean(basis.shift(1), 60)) / ts_std(basis.shift(1), 60)
```

### 6.2 信号稳定性检查

```python
# 检查因子在不同时间尺度的稳定性
stability_check = {
    '5min_autocorr': factor_5min.autocorr(1),   # 应该 < 0.95（避免过度平滑）
    '30min_autocorr': factor_30min.autocorr(1), # 应该 < 0.8
    'cross_scale_corr': factor_5min.corr(factor_30min)  # 应该 0.3-0.7（有区分度）
}
```

### 6.3 特征冗余消除

```python
# 不同时间尺度的同一指标可能高度相关
# 应该保留信息增益最大的

from sklearn.feature_selection import mutual_info_regression

features = ['momentum_5min', 'momentum_15min', 'momentum_60min']
mi_scores = mutual_info_regression(X[features], y)

# 只保留MI最高的
best_scale = features[mi_scores.argmax()]
```

---

## 七、预测目标的处理

### 7.1 未来60分钟收益率

```python
# 基于开盘价的未来收益（避免使用未来收盘价）
target = (open_1min.shift(-60) - close_1min) / close_1min

# 或使用VWAP（更贴近实际执行）
target = (vwap_60min.shift(-1) - close_1min) / close_1min
```

### 7.2 分类目标（方向）

```python
# 二分类
target_binary = (target > 0).astype(int)  # 0=下跌, 1=上涨

# 三分类（考虑小幅震荡）
threshold = 0.0005  # 0.05%
target_ternary = np.select(
    [target > threshold, target < -threshold],
    [1, -1],  # 上涨、下跌
    default=0  # 震荡
)
```

### 7.3 收益分位数（更稳健）

```python
# 将连续收益率转为分位数（缓解极值影响）
target_quantile = target.rolling(240).rank(pct=True)  # 过去4小时内的排名
```

---

## 八、数据处理流程总结

```python
# 伪代码：完整流程

# Step 1: 加载1分钟数据
data_1min = load_minute_data(start, end)

# Step 2: 多尺度聚合
data_5min = resample_data(data_1min, '5min')
data_15min = resample_data(data_1min, '15min')
data_60min = resample_data(data_1min, '60min')

# Step 3: 计算基本粒子（在不同尺度）
atoms = {
    'basis_1min': compute_basis(data_1min),
    'basis_5min': compute_basis(data_5min),
    'basis_15min': compute_basis(data_15min),
    'vol_ratio_5min': compute_vol_ratio(data_5min),
    'vol_ratio_15min': compute_vol_ratio(data_15min),
}

# Step 4: 应用算符（注意窗口长度）
features = {
    # 快速信号（小窗口）
    'momentum_fast': ts_momentum(atoms['basis_5min'], 3),  # 15分钟动量

    # 中速信号（中窗口）
    'zscore_mid': ts_zscore(atoms['basis_15min'], 10),    # 150分钟zscore

    # 稳定基准（大窗口，用于归一化）
    'basis_norm': atoms['basis_1min'] / ts_mean(abs(atoms['basis_15min']), 20),  # 300分钟基准
}

# Step 5: 对齐到1分钟频率（预测频率）
features_aligned = align_to_1min(features)

# Step 6: 构建预测目标
target = compute_target_60min(data_1min)

# Step 7: 训练模型
model.fit(features_aligned, target)
```

---

## 九、关键参数速查表

| 参数 | 推荐值 | 说明 |
|------|-------|------|
| **预测周期** | 60分钟 | 未来多久的收益 |
| **最小聚合粒度** | 5分钟 | 避免1分钟噪声 |
| **快速信号窗口** | 5-30分钟 | 捕捉短期变化 |
| **中速信号窗口** | 30-60分钟 | 中期趋势 |
| **稳定基准窗口** | 120-240分钟 | 去量纲、长期基准 |
| **基本粒子时间尺度** | 1, 5, 15, 60分钟 | 多尺度组合 |
| **去量纲分母窗口** | 120分钟 | 保持稳定性 |

---

## 十、下一步实现建议

1. **先从简单目标开始**: 预测未来60分钟的方向（二分类）
2. **选择3-5个时间尺度**: 1min, 5min, 15min, 60min
3. **每个尺度构建2-3个基本粒子**: basis, vol_ratio, correlation
4. **应用1-2个算符**: momentum, zscore
5. **验证无数据泄露**: 确保只用t时刻之前的数据
6. **测试稳定性**: IC时序稳定、不同品种稳定

需要我帮你写具体的代码实现吗？
