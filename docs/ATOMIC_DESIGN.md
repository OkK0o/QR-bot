# 基本粒子与算符设计方案

## 总体架构

```
原始数据 (Raw Data)
    ↓
基本粒子 (Atomic Features) - 最小信息单元
    ↓
算符 (Operators) - 信息提取与变换
    ├─ 一元算符 (单个粒子)
    ├─ 二元算符 (两个粒子)
    └─ 三元算符 (三个粒子)
    ↓
因子 (Factors) - 粒子+算符的组合
```

---

## 一、基本粒子 (Atomic Features)

> **定义**: 基本粒子是从原始数据中提取的**最小信息单元**。
> - 每个粒子携带独立的市场信息，粒子之间尽量不冗余
> - 所有粒子输出均为**无量纲**，可直接被算符组合
> - 粒子只使用当前K线和前一根K线的数据，不含窗口参数（窗口属于算符）

### 数据源

- **主力合约 (main)**: open, close, high, low, volume, open_interest
- **次主力合约 (sub)**: open, close, high, low, volume, open_interest
- **Level2数据** (如有): bid1, ask1, bid_vol1, ask_vol1
- **去量纲基准 (base)**: 5天 rolling mean，预计算

### 去量纲规则

| 粒子类型 | 去量纲方式 | 基准 |
|---------|-----------|------|
| 天然无量纲 | 无需处理 | — |
| 价格差类 | 除以 `price_base_5D` | `ts_mean(close, 5D)` |
| 成交量类 | 除以 `volume_base_5D` | `ts_mean(volume, 5D)` |
| 持仓量类 | 除以 `oi_base_5D` | `ts_mean(oi, 5D)` |

---

### A. 主力合约粒子（7个）

#### 价格维度（3个，天然无量纲）

| # | 名称 | 公式 | 信息维度 | 量纲 |
|---|------|------|---------|------|
| 1 | `ret` | `(close - prev_close) / prev_close` | 瞬时价格变化方向和幅度 | 无量纲 |
| 2 | `overnight_ret` | `(today_open - yesterday_close) / yesterday_close` | 隔夜信息冲击 | 无量纲 |
| 3 | `price_pos` | `(close - low) / (high - low)` | K线内价格相对位置 (0=最低, 1=最高) | 无量纲 |

#### 流动性维度（2个）

| # | 名称 | 公式 | 信息维度 | 量纲 |
|---|------|------|---------|------|
| 4 | `turnover` | `volume / oi` | 换手率，反映交易活跃度 | 无量纲 |
| 5 | `volume_norm` | `volume / volume_base_5D` | 成交量相对历史水平 (>1 放量, <1 缩量) | 去量纲 |

#### 持仓维度（1个，天然无量纲）

| # | 名称 | 公式 | 信息维度 | 量纲 |
|---|------|------|---------|------|
| 6 | `oi_change` | `(oi - prev_oi) / prev_oi` | 多空力量增减方向 | 无量纲 |

#### 波动维度（1个，去量纲）

| # | 名称 | 公式 | 信息维度 | 量纲 |
|---|------|------|---------|------|
| 7 | `range_norm` | `(high - low) / price_base_5D` | 当根K线振幅相对价格水平 | 去量纲 |

---

### B. 主次交互粒子（3个）

#### 期限结构维度（1个，去量纲）

| # | 名称 | 公式 | 信息维度 | 量纲 |
|---|------|------|---------|------|
| 8 | `basis_norm` | `(main_close - sub_close) / price_base_5D` | 基差相对价格水平，反映期限结构 | 去量纲 |

#### 换月维度（2个，天然无量纲）

| # | 名称 | 公式 | 信息维度 | 量纲 |
|---|------|------|---------|------|
| 9 | `volume_ratio` | `main_volume / sub_volume` | 主次成交活跃度对比，换月信号 | 无量纲 |
| 10 | `oi_ratio` | `main_oi / sub_oi` | 主次持仓意愿对比，换月信号（领先于volume_ratio） | 无量纲 |

---

### C. 次主力合约粒子（2个）

> 次主力的独立信息。其余差异已被交互粒子覆盖。

| # | 名称 | 公式 | 信息维度 | 量纲 |
|---|------|------|---------|------|
| 11 | `sub_ret` | `(sub_close - sub_prev_close) / sub_prev_close` | 次主力独立价格变化（与主力的残差含独立信息） | 无量纲 |
| 12 | `sub_volume_norm` | `sub_volume / sub_volume_base_5D` | 次主力独立流动性变化 | 去量纲 |

---

### D. Level2 粒子（2个，如有盘口数据）

| # | 名称 | 公式 | 信息维度 | 量纲 |
|---|------|------|---------|------|
| 13 | `spread_rate` | `(ask1 - bid1) / ((ask1 + bid1) / 2)` | 流动性成本 | 无量纲 |
| 14 | `depth_imbalance` | `(bid_vol1 - ask_vol1) / (bid_vol1 + ask_vol1)` | 盘口买卖力量对比 (-1到+1) | 无量纲 |

---

### 汇总

```
总计 14 个基本粒子：
├─ A. 主力合约  7 个：ret, overnight_ret, price_pos, turnover, volume_norm, oi_change, range_norm
├─ B. 主次交互  3 个：basis_norm, volume_ratio, oi_ratio
├─ C. 次主力    2 个：sub_ret, sub_volume_norm
└─ D. Level2    2 个：spread_rate, depth_imbalance

天然无量纲 10 个，需去量纲 4 个（分母统一用 5 天 rolling mean）
```

### 冗余排除说明

| 被排除的候选粒子 | 排除原因 |
|----------------|---------|
| `intraday_return = (close-open)/open` | 分钟K线上与 `ret` 高度相关 |
| `dollar_volume = volume * close` | 与 `volume_norm` 信息重叠，额外乘价格无新信息 |
| `volume_concentration = main/(main+sub)` | 与 `volume_ratio` 单调变换关系：`= ratio/(1+ratio)` |
| `roll_yield = (sub-main)/main` | 与 `basis_norm` 符号相反，完全冗余 |
| `amihud = abs(ret)/dollar_volume` | 可由 `ret` 和 `volume_norm` 通过二元算符组合得到 |

---

### E. 品种处理策略

#### 核心原则

> **因子公式统一，品种差异通过去量纲自动适配。**

```
同一套粒子公式
    ↓  每个品种独立计算（base_5D 是品种自己的）
14 个粒子值（每品种每分钟）
    ↓  同一套算符
因子值
    ↓  截面标准化（可选）
最终因子
    ↓
评估 IC / IR / Sharpe / 多空
```

#### 品种差异在哪一层被消化

| 品种差异 | 被消化的层 | 机制 |
|---------|-----------|------|
| 价格量级不同 | 粒子层 | `basis_norm`, `range_norm` 除以 `price_base_5D` |
| 成交量量级不同 | 粒子层 | `volume_norm` 除以 `volume_base_5D` |
| 波动率水平不同 | 粒子层 | `ret` 天然是百分比；`range_norm` 除以价格基准 |
| 换手率水平不同 | 粒子层 | `turnover = volume/oi` 天然标准化 |
| 流动性差异 | 粒子层 | `spread_rate` 天然是比率 |
| 换月节奏不同 | 粒子层 | `volume_ratio`, `oi_ratio` 是比率，节奏差异由算符捕捉 |
| 粒子分布尾部差异 | 算符层(可选) | `cs_rank` 或 `cs_zscore` 消除截面分布差异 |

#### 品种独立的部分

每个品种**独立计算**自己的去量纲基准：

```python
# 每个品种 i 有自己的 base
price_base_5D[i] = ts_mean(close[i], 5D)
volume_base_5D[i] = ts_mean(volume[i], 5D)
oi_base_5D[i] = ts_mean(oi[i], 5D)

# 粒子公式相同，但基准不同
basis_norm[i] = (main_close[i] - sub_close[i]) / price_base_5D[i]
volume_norm[i] = volume[i] / volume_base_5D[i]
```

#### 截面标准化（最后一步，可选）

因子值已经无量纲，但不同品种的因子分布仍可能有差异（如高波动品种的 `ret` 值域更宽）。
如果做截面多空组合，建议最终加一步截面标准化：

```python
# 方式1: 截面排名（最稳健，消除所有分布差异）
factor_final = cs_rank(factor)

# 方式2: 截面Z-score（保留幅度信息）
factor_final = cs_zscore(factor)
```

**单品种回测时不需要截面标准化**，因为只有时序维度。

#### 评估指标

| 指标 | 计算方式 | 说明 |
|------|---------|------|
| **IC** | `corr(factor[t], return[t+60min])` 按时间截面 | 因子与未来收益的相关性 |
| **IR** | `mean(IC) / std(IC)` | IC的稳定性，>0.1 可用 |
| **Sharpe** | `mean(return) / std(return) * sqrt(N)` | 多空组合的风险调整收益 |
| **多空收益** | `return(top_group) - return(bottom_group)` | 按因子排名分组 |
| **胜率** | `P(factor方向 = return方向)` | 方向预测准确率 |
| **换手率** | `mean(abs(weight[t] - weight[t-1]))` | 交易成本的代理指标 |

---

## 二、算符 (Operators)

> **定义**: 算符是序列到序列的变换函数。
> - 输入：1-3个无量纲粒子序列（或算符的输出）
> - 输出：1个新序列
> - 算符可以嵌套：算符的输出可以作为另一个算符的输入
> - 所有带窗口参数的算符，窗口单位为**分钟**（与数据频率一致）

### 窗口参数约定

| 用途 | 窗口范围 | 说明 |
|------|---------|------|
| 快速信号 | 5-30 min | 捕捉短期变化 |
| 中速信号 | 60-120 min | 中期趋势和统计量 |
| 慢速信号 | 240-1200 min (1-5天) | 长期趋势、稳定基准 |

---

### 1. 一元算符 (Unary Operators)

> 输入 1 个序列，输出 1 个序列。因子构建的主力。

#### 1.1 时序统计

从序列中提取统计特征。

| 算符 | 签名 | 输出含义 | 典型窗口 |
|------|------|---------|---------|
| `ts_mean` | `(x, w)` | 滚动均值，平滑噪声 | 30-120 |
| `ts_std` | `(x, w)` | 滚动标准差，刻画波动 | 30-120 |
| `ts_zscore` | `(x, w)` | `(x - mean) / std`，偏离均值的程度 | 60-240 |
| `ts_rank` | `(x, w)` | 历史百分位 [0,1]，当前值在历史中的位置 | 60-240 |
| `ts_skew` | `(x, w)` | 滚动偏度，分布不对称性 | 60-240 |
| `ts_kurt` | `(x, w)` | 滚动峰度，极端值频率 | 60-240 |
| `ts_autocorr` | `(x, lag, w)` | 自相关，序列记忆性 | lag=1-5, w=60-120 |

#### 1.2 时序趋势

从序列中提取方向性信号。

| 算符 | 签名 | 输出含义 | 典型窗口 |
|------|------|---------|---------|
| `ts_delta` | `(x, n)` | `x[t] - x[t-n]`，绝对变化 | 5-60 |
| `ts_pct_change` | `(x, n)` | `x[t]/x[t-n] - 1`，相对变化 | 5-60 |
| `ts_ema` | `(x, span)` | 指数移动均值，近期权重大 | 10-60 |
| `ts_decay` | `(x, w, halflife)` | 衰减加权均值，可控衰减速度 | w=20-60, hl=5-20 |

#### 1.3 时序极值

从序列中提取极端位置信息。

| 算符 | 签名 | 输出含义 | 典型窗口 |
|------|------|---------|---------|
| `ts_max` | `(x, w)` | 滚动最大值 | 60-240 |
| `ts_min` | `(x, w)` | 滚动最小值 | 60-240 |
| `ts_argmax` | `(x, w)` | 最大值距今的分钟数 | 60-240 |
| `ts_argmin` | `(x, w)` | 最小值距今的分钟数 | 60-240 |

#### 1.4 截面变换

在同一时刻，跨品种进行标准化。**无窗口参数。**

| 算符 | 签名 | 输出含义 |
|------|------|---------|
| `cs_rank` | `(x)` | 截面百分位排名 [0,1]，消除所有分布差异 |
| `cs_zscore` | `(x)` | 截面标准化，保留幅度信息 |
| `cs_demean` | `(x)` | 截面去均值，保留方差信息 |
| `cs_winsorize` | `(x, lo, hi)` | 截面缩尾，处理极端值 (lo=0.01, hi=0.99) |

#### 1.5 非线性变换

改变序列的分布形态。**无窗口参数。**

| 算符 | 签名 | 输出含义 |
|------|------|---------|
| `sign` | `(x)` | 只保留方向 (+1/0/-1) |
| `abs` | `(x)` | 绝对值，只保留幅度 |
| `log` | `(x)` | 对数，压缩大值 (需要 x > 0) |
| `power` | `(x, n)` | 幂次，n=2 放大大值，n=0.5 压缩大值 |
| `clip` | `(x, lo, hi)` | 裁剪到 [lo, hi] 范围 |

---

### 2. 二元算符 (Binary Operators)

> 输入 2 个序列，输出 1 个序列。刻画两个粒子之间的关系。

#### 2.1 算术组合

逐元素运算，**无窗口参数。**

| 算符 | 签名 | 输出含义 | 示例 |
|------|------|---------|------|
| `add` | `(x, y)` | x + y | `add(ret, sub_ret)` 两个收益率叠加 |
| `sub` | `(x, y)` | x - y | `sub(ret, sub_ret)` 收益率差 |
| `mul` | `(x, y)` | x * y，交互项 | `mul(ret, volume_norm)` 量价交互 |
| `div` | `(x, y)` | x / y | `div(ret, range_norm)` 收益/振幅 |
| `max` | `(x, y)` | 逐元素取大 | `max(ret, sub_ret)` |
| `min` | `(x, y)` | 逐元素取小 | `min(ret, sub_ret)` |

#### 2.2 统计关系

滚动窗口内两个序列的统计关系。

| 算符 | 签名 | 输出含义 | 典型窗口 |
|------|------|---------|---------|
| `ts_corr` | `(x, y, w)` | 滚动相关系数 [-1,1] | 60-240 |
| `ts_cov` | `(x, y, w)` | 滚动协方差 | 60-240 |
| `ts_beta` | `(x, y, w)` | 滚动回归斜率 `cov(x,y)/var(y)` | 60-240 |
| `ts_residual` | `(x, y, w)` | 滚动回归残差 `x - beta*y` | 60-240 |

---

### 3. 三元算符 (Ternary Operators)

> 输入 3 个序列，输出 1 个序列。条件选择或三方关系。

| 算符 | 签名 | 输出含义 | 示例 |
|------|------|---------|------|
| `if_then_else` | `(cond, x, y)` | cond>0 时取 x，否则取 y | `if_then_else(oi_change, ret, sub_ret)` 持仓增加时看主力，减少时看次主力 |
| `weighted_avg` | `(x, y, w)` | `w*x + (1-w)*y`，w 是 [0,1] 的权重序列 | `weighted_avg(ret, sub_ret, volume_ratio/(1+volume_ratio))` |
| `partial_corr` | `(x, y, z, w)` | 控制 z 后 x 和 y 的偏相关 | `partial_corr(ret, basis_norm, volume_norm, 120)` |
| `clamp_by` | `(x, lo, hi)` | 用序列 lo 和 hi 作为动态上下界裁剪 x | `clamp_by(ret, ts_min(ret,60), ts_max(ret,60))` |

---

### 算符嵌套规则

算符可以多层嵌套。输出序列可以作为任意算符的输入。

```
因子 = 算符( 算符( 粒子 ) )
```

#### 典型嵌套模式

**模式1: 一元 → 一元（信号提取 → 截面标准化）**
```python
cs_rank( ts_zscore(basis_norm, 60) )
```

**模式2: 一元+一元 → 二元（分别变换后组合）**
```python
mul(
    ts_delta(ret, 10),          # 10分钟收益率变化
    ts_delta(volume_norm, 10)   # 10分钟成交量变化
)
```

**模式3: 二元 → 一元（先算关系，再提取趋势）**
```python
ts_delta(
    ts_corr(ret, sub_ret, 60),  # 主次相关性
    30                           # 相关性的30分钟变化
)
```

**模式4: 一元+一元 → 三元（条件选择）**
```python
if_then_else(
    ts_delta(oi_ratio, 60),               # 条件：持仓比率在变化吗
    ts_zscore(basis_norm, 30),            # 是：看基差信号
    ts_zscore(volume_ratio, 30)           # 否：看成交量信号
)
```

#### 嵌套深度建议

| 深度 | 算符数 | 适用场景 | 过拟合风险 |
|------|-------|---------|-----------|
| 1 | 1个算符 | 简单因子，最稳健 | 低 |
| 2 | 2-3个算符 | 主力因子，信号+标准化 | 低 |
| 3 | 4-5个算符 | 复杂因子，多层变换 | 中 |
| 4+ | 6+个算符 | 不建议，容易过拟合 | 高 |

---

## 三、因子 = 粒子 + 算符

### 因子的形式化定义

```
因子 = Op_n( ... Op_2( Op_1( atom_1, atom_2, ... ) ) )

其中:
- atom_i ∈ {14个基本粒子}
- Op_i ∈ {一元算符, 二元算符, 三元算符}
- 嵌套深度 n ≤ 3（建议）
```

### 示例

#### 示例1: 深度1 — 基差动量
```python
factor = ts_delta(basis_norm, 15)
```
基差在过去15分钟的变化。简单直接。

#### 示例2: 深度2 — 量价背离
```python
factor = cs_rank(
    mul(ret, volume_norm)
)
```
收益率 × 成交量归一化值，截面排名。放量上涨排名靠前。

#### 示例3: 深度2 — 基差均值回归
```python
factor = cs_rank(
    ts_zscore(basis_norm, 120)
)
```
基差在过去2小时的Z-score，截面排名。基差极端偏离时产生信号。

#### 示例4: 深度3 — 主次相关性变化下的动量
```python
factor = cs_rank(
    mul(
        ts_delta(ret, 10),
        ts_delta(ts_corr(ret, sub_ret, 60), 30)
    )
)
```
短期动量 × 相关性变化。相关性在变化（结构性变化）且有动量时信号最强。

#### 示例5: 深度2 — 条件因子
```python
factor = if_then_else(
    ts_delta(oi_ratio, 60),       # 持仓比率在增加（远离换月）
    ts_zscore(basis_norm, 60),    # 看基差信号
    ts_zscore(volume_ratio, 60)   # 换月期看成交量迁移信号
)
```

---

## 四、LLM因子搜索策略

> **核心思想**: 不做暴力穷举，而是让LLM基于市场逻辑生成因子，评估后反馈，迭代改进。
> 类比Agent工作流：LLM是Agent，粒子+算符是工具箱，IC/IR是任务反馈。

### 4.1 为什么不暴力搜索

```
14粒子 × 30算符 × 5窗口 × 3嵌套深度 ≈ 数十万种组合

问题：
1. 绝大多数组合无金融含义（如 sign(price_pos) ≈ 常数1）
2. 计算成本高（分钟级数据 × 多品种 × 多因子）
3. 多重检验问题：测试越多，假阳性越多
4. 找到的因子难以解释，不可信
```

### 4.2 搜索框架总览

```
                    ┌──────────────┐
                    │  市场假设库   │ ← 人工 or LLM生成
                    └──────┬───────┘
                           ↓
              ┌────────────────────────┐
         ┌───→│  LLM: 基于假设生成因子  │←──┐
         │    └────────────┬───────────┘    │
         │                 ↓                │
         │    ┌────────────────────────┐    │
         │    │  计算因子值 + 评估指标  │    │
         │    └────────────┬───────────┘    │
         │                 ↓                │
         │    ┌────────────────────────┐    │
         │    │  反馈：IC/IR/分布/相关性│    │
         │    └────────────┬───────────┘    │
         │                 ↓                │
         │          IC > 阈值?              │
         │          ├─ 否 → 反馈给LLM ──────┘
         │          └─ 是 → 入库
         │
         └─── 换一个假设继续
```

### 4.3 第一步：市场假设库

> 搜索不是从算符开始，而是**从假设开始**。

每个因子背后都应该有一个可解释的市场逻辑。LLM的工作是把假设翻译成粒子+算符的组合。

#### 假设的来源

**A. 人工提供的假设**

```markdown
假设1: 基差均值回归
  当基差偏离历史均值过多时，会回归。
  预期粒子: basis_norm
  预期算符: ts_zscore

假设2: 放量突破
  成交量突增伴随价格变动时，趋势更可能延续。
  预期粒子: ret, volume_norm
  预期算符: mul

假设3: 主次流动性迁移
  当成交量从主力向次主力迁移时，预示换月，可能影响价格。
  预期粒子: volume_ratio, oi_ratio
  预期算符: ts_delta

假设4: 盘口不平衡预测短期方向
  买卖盘口深度不平衡反映短期供需。
  预期粒子: depth_imbalance
  预期算符: ts_ema

假设5: 隔夜信息反转
  隔夜跳空后日内存在反转倾向。
  预期粒子: overnight_ret, ret
  预期算符: sign, mul

假设6: 波动率聚集
  高振幅后短期波动率倾向于持续。
  预期粒子: range_norm
  预期算符: ts_mean, ts_delta

假设7: 主次收益背离
  主力与次主力收益率出现背离时，蕴含信息。
  预期粒子: ret, sub_ret
  预期算符: sub, ts_corr
```

**B. LLM自动生成假设**

```
Prompt:
  你是一个期货量化研究员。
  可用数据: 主力和次主力合约的分钟级OHLCV + Level2盘口。
  请提出10个关于"未来60分钟价格方向"的市场假设。
  每个假设需要:
  1. 一句话描述逻辑
  2. 涉及哪些信息维度（价格/流动性/持仓/期限结构/微观结构）
  3. 预期信号方向（正/负/非线性）
```

### 4.4 第二步：假设 → 因子（LLM生成）

给LLM一个假设，让它用粒子+算符写出因子代码。

#### Prompt 模板

```
## 任务
将以下市场假设转化为因子代码。

## 假设
{hypothesis}

## 可用粒子（全部无量纲）
主力: ret, overnight_ret, price_pos, turnover, volume_norm, oi_change, range_norm
交互: basis_norm, volume_ratio, oi_ratio
次主力: sub_ret, sub_volume_norm
Level2: spread_rate, depth_imbalance

## 可用算符
一元时序: ts_mean(x,w), ts_std(x,w), ts_zscore(x,w), ts_rank(x,w),
          ts_delta(x,n), ts_pct_change(x,n), ts_ema(x,span), ts_decay(x,w,hl),
          ts_max(x,w), ts_min(x,w), ts_argmax(x,w), ts_argmin(x,w),
          ts_skew(x,w), ts_kurt(x,w), ts_autocorr(x,lag,w)
一元截面: cs_rank(x), cs_zscore(x), cs_demean(x), cs_winsorize(x,lo,hi)
一元非线性: sign(x), abs(x), log(x), power(x,n), clip(x,lo,hi)
二元算术: add(x,y), sub(x,y), mul(x,y), div(x,y)
二元统计: ts_corr(x,y,w), ts_cov(x,y,w), ts_beta(x,y,w), ts_residual(x,y,w)
三元: if_then_else(cond,x,y), weighted_avg(x,y,w), partial_corr(x,y,z,w)

## 约束
1. 嵌套深度 ≤ 3
2. 窗口参数: 快速5-30, 中速60-120, 慢速240-1200
3. 输出为单个因子表达式

## 输出格式
name: 因子名称
logic: 一句话解释为什么这个因子有效
code: 因子表达式（用上面的粒子和算符）
```

#### 示例：LLM的输出

```yaml
# 输入假设: "基差均值回归"

name: basis_mean_reversion_60
logic: 基差偏离2小时均值越多，回归动力越强，做反向交易
code: cs_rank(ts_zscore(basis_norm, 120))
```

```yaml
# 输入假设: "放量突破"

name: volume_price_momentum_15
logic: 15分钟内成交量放大且价格上涨，趋势延续概率高
code: cs_rank(mul(ts_delta(ret, 15), ts_delta(volume_norm, 15)))
```

### 4.5 第三步：评估 + 反馈

计算因子的IC/IR，把结果反馈给LLM。

#### 评估指标

```python
def evaluate_factor(factor_values, forward_return_60min):
    """评估单个因子"""
    results = {}

    # 截面IC (每分钟一个IC值)
    ic_series = factor_values.corrwith(forward_return_60min, axis=1)
    results['ic_mean'] = ic_series.mean()
    results['ic_std'] = ic_series.std()
    results['ir'] = results['ic_mean'] / results['ic_std']

    # 多空收益
    top = factor_values.apply(lambda x: x.nlargest(n//5).index, axis=1)
    bottom = factor_values.apply(lambda x: x.nsmallest(n//5).index, axis=1)
    results['long_short_ret'] = mean(top_ret - bottom_ret)

    # 因子分布
    results['mean'] = factor_values.stack().mean()
    results['std'] = factor_values.stack().std()
    results['skew'] = factor_values.stack().skew()
    results['nan_ratio'] = factor_values.isna().mean().mean()

    # IC衰减 (因子对不同horizon的预测力)
    for h in [10, 30, 60, 120]:
        ic_h = factor_values.corrwith(forward_return[h], axis=1).mean()
        results[f'ic_{h}min'] = ic_h

    return results
```

#### 反馈Prompt模板

```
## 因子评估结果

因子: {name}
代码: {code}
逻辑: {logic}

评估结果:
- IC均值: {ic_mean:.4f}  (>0.02 可用, >0.05 优秀)
- IR: {ir:.4f}  (>0.1 可用, >0.3 优秀)
- 多空年化: {ls_ret:.2%}
- NaN比例: {nan_ratio:.2%}
- IC_10min: {ic_10}  IC_30min: {ic_30}  IC_60min: {ic_60}  IC_120min: {ic_120}

## 诊断
{如果IC接近0: "信号太弱，考虑换粒子或换算符"}
{如果IR低但IC不低: "信号不稳定，考虑加长窗口或截面标准化"}
{如果NaN多: "计算有问题，检查窗口是否太长导致暖启动期过长"}
{如果IC_10>IC_60: "因子更适合短期预测，考虑缩短预测周期"}

## 请求
基于以上结果，请:
1. 分析因子表现不好的可能原因
2. 提出1-3个改进方向
3. 给出改进后的因子代码
```

### 4.6 第四步：迭代策略

LLM不是随机改，而是有策略地迭代。

#### 策略A: 窗口微调

```
原始因子: ts_zscore(basis_norm, 120)  → IC=0.018

LLM尝试:
  ts_zscore(basis_norm, 60)   → IC=0.025 ↑  (更快的窗口更好)
  ts_zscore(basis_norm, 30)   → IC=0.021     (太快了，有噪声)
  ts_zscore(basis_norm, 240)  → IC=0.010 ↓  (太慢，信号滞后)

结论: 最优窗口在60附近
```

#### 策略B: 算符替换

```
原始因子: ts_zscore(basis_norm, 60)  → IC=0.025

LLM尝试:
  ts_rank(basis_norm, 60)     → IC=0.028 ↑  (rank比zscore更稳健)
  ts_delta(basis_norm, 60)    → IC=0.015 ↓  (delta丢失了标准化信息)
  ts_pct_change(basis_norm, 60) → IC=0.012 ↓

结论: ts_rank效果最好
```

#### 策略C: 粒子替换

```
原始因子: cs_rank(ts_zscore(basis_norm, 60))  → IC=0.028

LLM尝试（同样的算符，换粒子）:
  cs_rank(ts_zscore(volume_ratio, 60))  → IC=0.015
  cs_rank(ts_zscore(oi_ratio, 60))      → IC=0.022
  cs_rank(ts_zscore(ret, 60))           → IC=0.008

结论: basis_norm是这个算符结构下最好的粒子
```

#### 策略D: 增加维度（提升嵌套深度）

```
原始因子（深度2）: cs_rank(ts_zscore(basis_norm, 60))  → IC=0.028

LLM尝试加入第二个粒子:
  cs_rank(mul(ts_zscore(basis_norm,60), sign(ret)))           → IC=0.032 ↑
  cs_rank(mul(ts_zscore(basis_norm,60), volume_norm))         → IC=0.030
  cs_rank(mul(ts_zscore(basis_norm,60), depth_imbalance))     → IC=0.035 ↑↑

结论: 基差偏离 + 盘口方向的组合效果好
```

### 4.7 搜索流程伪代码

```python
class FactorSearch:

    def __init__(self, llm, evaluator, atoms, operators):
        self.llm = llm
        self.evaluator = evaluator
        self.atoms = atoms
        self.operators = operators
        self.factor_library = []  # 已发现的好因子
        self.search_log = []      # 搜索历史（避免重复）

    def search(self, n_hypotheses=10, max_iterations=5):
        """主搜索流程"""

        # Step 1: 生成假设
        hypotheses = self.llm.generate_hypotheses(n_hypotheses)

        for hyp in hypotheses:
            # Step 2: 假设 → 初始因子
            factor = self.llm.hypothesis_to_factor(hyp, self.atoms, self.operators)

            # Step 3: 迭代优化
            for i in range(max_iterations):
                # 计算 + 评估
                values = self.compute(factor)
                metrics = self.evaluator.evaluate(values)

                # 记录历史
                self.search_log.append({
                    'hypothesis': hyp,
                    'iteration': i,
                    'factor': factor,
                    'metrics': metrics
                })

                # 达标 → 入库
                if metrics['ir'] > 0.1 and metrics['ic_mean'] > 0.02:
                    # 检查与已有因子的相关性
                    if not self.is_redundant(values):
                        self.factor_library.append(factor)
                    break

                # 未达标 → 反馈给LLM，生成改进版本
                factor = self.llm.improve_factor(factor, metrics, self.search_log)

        return self.factor_library

    def is_redundant(self, new_values, threshold=0.7):
        """检查新因子是否与已有因子高度相关"""
        for existing in self.factor_library:
            existing_values = self.compute(existing)
            corr = new_values.corrwith(existing_values, axis=1).mean()
            if abs(corr) > threshold:
                return True
        return False
```

### 4.8 防止搜索退化的规则

#### 规则1: 冗余检查
```
每个新因子入库前，检查与已有因子的相关性。
|corr| > 0.7 → 丢弃（信息冗余）
```

#### 规则2: 逻辑检查
```
LLM生成的因子必须附带一句话解释。
如果LLM无法解释为什么有效 → 不信任该因子。
```

#### 规则3: 多时间段验证（防过拟合）

将回测数据按时间切分为多个不重叠的段，分别计算IC，要求大部分段都有效。

```
示例：2年数据切6段（每段4个月）

好因子（通过）:
| 段1    | 段2    | 段3    | 段4     | 段5    | 段6    |
| IC=0.03 | IC=0.01 | IC=0.04 | IC=-0.01 | IC=0.03 | IC=0.02 |
→ 4/6 段 IC>0，方向一致 ✅

坏因子（不通过）:
| 段1    | 段2     | 段3    | 段4     | 段5    | 段6    |
| IC=0.08 | IC=-0.02 | IC=0.01 | IC=-0.01 | IC=0.00 | IC=0.07 |
→ 只有段1和段6有效，可能是特殊行情的巧合 ❌

准入标准:
- 至少 >50% 的时间段 IC 方向一致（符号相同）
- 没有任何一段出现严重反向（如 IC < -0.02）
- 各段 IC 的标准差不应远大于均值（即IR要合理）
```

#### 规则4: 搜索历史去重
```
记录所有测试过的 (粒子组合, 算符组合, 窗口) 三元组。
避免重复测试。
```

#### 规则5: 早停
```
一个假设方向连续3次迭代IC都没有提升 → 换假设。
```

### 4.9 搜索效率对比

| 方法 | 测试因子数 | 有效因子数 | 效率 |
|------|-----------|-----------|------|
| 暴力穷举 | ~100,000 | ~50 (0.05%) | 极低，多重检验严重 |
| 随机搜索 | ~10,000 | ~30 (0.3%) | 低 |
| **LLM假设驱动** | ~200-500 | ~20-50 (10%) | **高** |
| 人工研究 | ~20-50 | ~5-10 (20%) | 最高但最慢 |

LLM搜索的核心优势：**每个候选因子都有金融逻辑，失败了也知道为什么。**

---

## 五、因子去量纲设计原则（附录）

### 4.1 为什么需要无量纲因子

1. **跨品种可比性**: 不同品种价格量级差异大（例如螺纹钢4000元 vs 豆粕3000元）
2. **跨时期稳定性**: 同一品种不同时期价格水平变化（例如2020年vs2024年）
3. **截面排名有效性**: 无量纲因子才能在截面上进行有意义的排名
4. **组合时权重合理**: 避免高价格品种主导因子值

### 4.2 去量纲的核心原则

> **分子**: 反映信号的瞬时变化（短窗口或当前值）
> **分母**: 反映稳定的基准水平（长窗口rolling，保持稳定性）

#### 原则1: 分母用较长窗口 (建议20-60天)
```python
# ❌ 不好的做法：分母不稳定
factor = price_change / price  # 分母随价格波动

# ✅ 好的做法：分母稳定
factor = price_change / ts_mean(price, 60)  # 分母是60天均值
```

#### 原则2: 避免分母接近零
```python
# ❌ 危险：波动率可能接近0
factor = return / realized_vol

# ✅ 安全：加入下界或使用长窗口
factor = return / (ts_mean(realized_vol, 60) + 1e-8)
```

#### 原则3: 优先使用比率而非差值
```python
# ❌ 有量纲：价格差
spread = main_price - sub_price

# ✅ 无量纲：价格比率
spread_ratio = (main_price - sub_price) / ts_mean(main_price, 60)
```

### 4.3 常用去量纲方法

#### 方法1: 除以长期均值 (推荐)
```python
def normalize_by_mean(x, window=60):
    """除以长期均值，保持相对变化"""
    return x / ts_mean(abs(x), window)

# 示例
basis_normalized = basis / ts_mean(abs(basis), 60)
```

#### 方法2: 除以长期标准差
```python
def normalize_by_std(x, window=60):
    """除以长期标准差，类似Z-score但分母更稳定"""
    return x / ts_std(x, window)

# 示例
return_normalized = return_1d / ts_std(return_1d, 60)
```

#### 方法3: 除以价格水平
```python
def normalize_by_price(x, price, window=60):
    """除以价格的长期均值"""
    return x / ts_mean(price, window)

# 示例：成交额归一化
dollar_volume_norm = dollar_volume / ts_mean(close, 60)
```

#### 方法4: 除以ATR (Average True Range)
```python
def normalize_by_atr(x, atr, window=20):
    """除以ATR，适合价格变化类指标"""
    return x / ts_mean(atr, window)

# 示例：价格突破归一化
breakout = (close - ts_max(close, 20)) / ts_mean(atr, 60)
```

### 4.4 基本粒子的去量纲建议

| 粒子类型 | 原始粒子 | 去量纲方法 | 分母窗口建议 |
|---------|---------|-----------|------------|
| 绝对价差 | `basis = main - sub` | `basis / ts_mean(main, 60)` | 60天 |
| 成交量 | `volume` | `volume / ts_mean(volume, 60)` | 60天 |
| 持仓量 | `open_interest` | `oi / ts_mean(oi, 60)` | 60天 |
| 波动率 | `realized_vol` | `vol / ts_mean(vol, 60)` | 60天 |
| 价格位置 | `(close-low)/(high-low)` | 已无量纲 | - |
| 振幅 | `high - low` | `(high-low) / ts_mean(close, 60)` | 60天 |

### 4.5 算符输出的去量纲建议

#### 时序算符
```python
# ts_momentum 输出已经是无量纲（比率-1）
momentum = ts_momentum(price, 20)  # ✅ 已无量纲

# ts_std 输出有量纲，需要归一化
volatility = ts_std(return, 20)
volatility_norm = volatility / ts_mean(volatility, 60)  # ✅ 去量纲
```

#### 截面算符
```python
# cs_rank 输出已经是无量纲 [0, 1]
ranked = cs_rank(factor)  # ✅ 已无量纲

# cs_zscore 输出已经是无量纲（标准差单位）
zscore = cs_zscore(factor)  # ✅ 已无量纲
```

### 4.6 完整因子示例（符合去量纲原则）

#### 示例1: 基差均值回归因子
```python
# Step 1: 计算基本粒子（有量纲）
basis = main_close - sub_close

# Step 2: 去量纲（除以主力价格的60天均值）
basis_norm = basis / ts_mean(main_close, 60)

# Step 3: 时序标准化（20天窗口提取短期信号）
factor = ts_zscore(basis_norm, 20)

# 最终因子：无量纲，可截面比较
```

#### 示例2: 成交量动量因子
```python
# Step 1: 基本粒子
volume_ratio = main_volume / sub_volume

# Step 2: 时序动量（已无量纲）
volume_momentum = ts_momentum(volume_ratio, 5)

# Step 3: 标准化（分母用60天保持稳定）
factor = volume_momentum / ts_std(volume_momentum, 60)

# 最终因子：无量纲
```

#### 示例3: 波动率调整收益因子
```python
# Step 1: 收益率（已无量纲）
return_1d = (close - close.shift(1)) / close.shift(1)

# Step 2: 波动率（有量纲，需归一化）
realized_vol = ts_std(return_1d, 20)

# Step 3: 风险调整（分母用60天均值保持稳定）
factor = return_1d / (ts_mean(realized_vol, 60) + 1e-8)

# 最终因子：无量纲，类似Sharpe ratio
```

#### 示例4: 主次持仓迁移因子
```python
# Step 1: 基本粒子（已无量纲）
oi_concentration = main_oi / (main_oi + sub_oi)

# Step 2: 时序变化（有量纲，单位是比例）
migration = oi_concentration - oi_concentration.shift(5)

# Step 3: 归一化（除以历史标准差，60天窗口）
factor = migration / ts_std(oi_concentration, 60)

# 最终因子：无量纲
```

### 4.7 去量纲检查清单

在生成因子时，确保：

- [ ] **检查1**: 因子值的量级在不同品种间是否可比？
  ```python
  # 应该满足：不同品种的因子值分布相近
  assert factor.std(axis=1).mean() < 10  # 截面标准差不应过大
  ```

- [ ] **检查2**: 因子值的量级在不同时期是否稳定？
  ```python
  # 应该满足：时序标准差相对稳定
  rolling_std = factor.std(axis=1).rolling(60).mean()
  assert rolling_std.std() / rolling_std.mean() < 0.5
  ```

- [ ] **检查3**: 是否使用了长窗口作为稳定分母？
  ```python
  # 分母窗口建议：
  # - 短期信号提取: 10-20天
  # - 稳定分母: 60天
  # - 长期基准: 120-252天
  ```

- [ ] **检查4**: 是否避免了分母接近零？
  ```python
  # 添加小常数防止除零
  factor = numerator / (denominator + 1e-8)

  # 或使用绝对值
  factor = numerator / (abs(denominator).clip(lower=1e-6))
  ```

### 4.8 LLM生成时的提示模板

在让LLM生成因子时，应该明确指定：

```
去量纲要求：
1. 最终因子必须是无量纲的
2. 如果基本粒子有量纲（如basis, volume），必须除以稳定的基准：
   - 价格类：除以 ts_mean(price, 60)
   - 成交量类：除以 ts_mean(volume, 60)
   - 波动率类：除以 ts_mean(vol, 60)
3. 分母窗口建议60天，保持稳定性
4. 避免分母接近零，必要时加小常数 1e-8

示例代码：
```python
# 有量纲粒子
basis = main_close - sub_close

# 去量纲
basis_norm = basis / ts_mean(main_close, 60)

# 信号提取（短窗口）
factor = ts_zscore(basis_norm, 20)
```
```

---

## 六、实现计划

1. **AtomicFeatures 类**: 14个粒子的计算 + base_5D 缓存
2. **Operators 模块**: 一元/二元/三元算符实现
3. **FactorEvaluator**: IC/IR/多空/分布/冗余检查
4. **FactorSearch**: LLM搜索循环（假设→生成→评估→反馈→迭代）
5. **FactorLibrary**: 因子入库 + 去冗余 + 持久化

