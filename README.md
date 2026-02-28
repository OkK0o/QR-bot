# 量化研究 Agent

AI 驱动的期货量化研究平台，支持自然语言交互。

## 环境要求

| 依赖 | 版本要求 |
|------|----------|
| Python | >= 3.10 |
| numpy | >= 1.24.0 |
| pandas | >= 2.0.0 |

**操作系统**: Windows / macOS / Linux

## 快速开始

### 方式1: 一键安装（推荐）

**Mac/Linux:**
```bash
./setup.sh
source venv/bin/activate
python run_agent.py
```

**Windows:**
```cmd
setup.bat
venv\Scripts\activate
python run_agent.py
```

### 方式2: Docker

```bash
docker build -t quant-agent .
docker run -it -v $(pwd)/data:/app/data -v $(pwd)/workspace:/app/workspace quant-agent
```

### 方式3: 手动安装

```bash
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
python run_agent.py
```

## API 配置

### 方式1: 环境变量（推荐）

```bash
# Windows PowerShell
$env:DEEPSEEK_API_KEY = "sk-your-key"

# Mac/Linux
export DEEPSEEK_API_KEY="sk-your-key"
```

### 方式2: 修改 run_agent.py

```python
agent = create_quant_agent(
    api_key="sk-your-key",
    model="deepseek-chat",        # 普通模型（快）
    # model="deepseek-reasoner",  # 深度思考模型（强）
    base_url="https://api.deepseek.com",
    verbose=True
)
```

### 使用其他模型

```python
# OpenAI
agent = create_quant_agent(
    api_key="sk-xxx",
    model="gpt-4",
    base_url="https://api.openai.com/v1"
)

# 本地部署 / 其他兼容接口
agent = create_quant_agent(
    api_key="xxx",
    model="qwen-72b",
    base_url="http://localhost:8000/v1"
)
```

## 使用示例

```
> 列出已有的因子

[Agent]
- momentum_20d: 20日动量因子
- volatility_20d: 20日波动率因子

> 用黑色系品种池回测 momentum_20d

[Agent]
回测结果:
- 品种: RB, HC, I, J, JM, SF, SM, SS
- ICIR: 0.32
- Sharpe: 0.41
```

## 功能概览

| 功能 | 命令示例 |
|------|---------|
| 创建因子 | "创建一个20日动量因子" |
| 因子分析 | "分析 momentum_20d 的 IC" |
| 运行回测 | "用黑色系品种池回测 momentum_20d" |
| 策略回测 | "用 rank_long_short 方法回测策略" |
| 生成图表 | "生成因子分析图表" |
| 查看品种池 | "列出所有品种池" |

## 回测系统

### 回测类型

| 类型 | 命令 | 说明 |
|------|------|------|
| 因子分析 | `backtest.run` | IC/ICIR、分组收益、多空组合 |
| 策略回测 | `backtest.strategy` | 因子 → 仓位 → 收益 |
| 时序回测 | `backtest.timeseries` | 单品种时序策略 |

### 因子分析参数 (backtest.run)

| 参数 | 说明 | 默认值 |
|------|------|--------|
| **品种选择** | | |
| `universe` | 品种池名称 | - |
| `symbols` | 直接指定品种列表 | - |
| `min_days` | 品种最少有效天数 | 0 |
| `min_valid_ratio` | 品种最小有效比例 | 0.0 |
| **时间范围** | | |
| `start_date` | 开始日期 | - |
| `end_date` | 结束日期 | - |
| **分组设置** | | |
| `n_groups` | 分组数量 | 5 |
| `long_groups` | 做多的分组 (如 [4,5]) | [n_groups] |
| `short_groups` | 做空的分组 (如 [1,2]) | [1] |
| **仓位控制** | | |
| `leverage` | 总仓位暴露: 1.0=100%, 2.0=200% | 1.0 |
| **成本** | | |
| `cost` | 交易成本 (单边) | 0.0 |
| `slippage` | 滑点 | 0.0001 |
| **分析设置** | | |
| `ic_method` | IC计算方法: spearman/pearson | spearman |
| `rf` | 无风险利率 (年化) | 0.0 |
| `target` | 预测目标 | return_1d_open |

### 策略回测参数 (backtest.strategy)

| 参数 | 说明 | 默认值 |
|------|------|--------|
| **仓位生成** | | |
| `method` | 仓位方法 | rank_long_short |
| `long_pct` | 做多比例 | 0.2 |
| `short_pct` | 做空比例 | 0.2 |
| `weighting` | 加权方式: equal/alpha/rank | equal |
| `normalize` | 归一化: neutral/long_only | neutral |
| `max_weight` | 单品种最大权重 | - |
| **风控** | | |
| `stop_loss` | 止损比例 (如 0.02=2%) | - |
| `take_profit` | 止盈比例 (如 0.05=5%) | - |
| **成本** | | |
| `cost` | 交易成本 (单边) | 0.0002 |
| `slippage` | 滑点 | 0.0001 |

### 仓位生成方法

| 方法 | 说明 |
|------|------|
| `rank_long_short` | 截面排名，做多前N%，做空后N% |
| `quantile` | 截面分组，做多最高组，做空最低组 |
| `zscore` | 截面标准化值作为权重 |
| `threshold` | 阈值法，适用于时序策略 |
| `direct` | 直接使用因子值作为仓位 |

### 预定义 Targets

| 名称 | 说明 |
|------|------|
| `return_1d_open` | 1日开盘价收益率 (默认) |
| `return_5d_open` | 5日开盘价收益率 |
| `return_1d_close` | 1日收盘价收益率 |
| `return_1d_settlement` | 1日结算价收益率 |
| `direction_1d` | 1日涨跌方向 |
| `volatility_5d` | 5日未来波动率 |

## 品种池

| 名称 | 品种 |
|------|------|
| black | RB, HC, I, J, JM, SF, SM, SS |
| energy | SC, FU, LU, BU, PG, EB, EG... |
| agriculture | C, CS, A, M, Y, P, OI... |
| nonferrous | CU, AL, ZN, PB, NI, SN, BC |
| precious | AU, AG |

## 项目结构

```
quant-agent/
├── skills/              # Skills（用户接口）
│   ├── factor_skill.py  # 因子管理
│   ├── backtest_skill.py# 回测分析
│   ├── visual_skill.py  # 可视化
│   └── data_skill.py    # 数据管理
├── tools/               # Tools（功能单元）
│   ├── backtest.py      # 统一回测模块
│   ├── calc_tools.py    # 计算工具 (IC/Sharpe等)
│   ├── data_tools.py    # 数据处理
│   └── universe.py      # 品种池管理
├── core/                # 核心模块
│   ├── data/            # 数据管理
│   └── llm/             # LLM 集成
├── run_agent.py         # 主入口
└── requirements.txt     # 依赖
```

## 架构设计

```
用户输入 → Agent (LLM) → Skills → Tools → 结果
                ↓
           自然语言理解
                ↓
           工具调用决策
                ↓
           执行并返回
```

核心概念：
- **Skills** = 用户接口（命令式，如 backtest.run）
- **Tools** = 功能单元（原子化，如 calc.ic）
- **Agent** = 协调中心（LLM 驱动）

## 数据说明

### 数据下载

Agent 支持自然语言下载数据：
```
> 下载2020年到2024年的日频数据
> 下载黑色系品种从2023年1月到现在的数据
> 更新最新数据
```

可配置参数：
- **品种**: 指定品种列表或品种池
- **时间范围**: 开始日期、结束日期
- **频率**: 1d, 60m, 30m, 15m, 5m, 1m

### 复权方式

| 类型 | 字段 | 说明 |
|------|------|------|
| 88 | open, close, high, low | 不复权，主力合约简单拼接，未做平滑处理 |
| 889 | openw, closew, highw, loww | **后复权平滑**（默认用于计算收益率），T日新旧主力开盘价做差平滑 |
| 888 | - | 前复权平滑，T-1日新旧主力收盘价做差平滑 |
| 99 | volume99, open_interest99 | 指数合约，用于成交量持仓量 |

**重要**: 计算收益率时应使用后复权字段 (openw, closew)，避免主力切换导致的价格跳变。

### 常用字段

| 字段 | 来源 | 说明 |
|------|------|------|
| open, close, high, low | 88 | 原始价格（不复权） |
| openw, closew, highw, loww | 889 | 后复权价格（**推荐用于收益率计算**） |
| settlementw | 889 | 后复权结算价 |
| volume99, open_interest99 | 99 | 主力成交量/持仓量 |

### 数据版本管理

```
> 查看数据版本历史
> 回滚日频数据到版本2
```

## 开发状态

- [x] 数据管理系统
- [x] 因子研发 Skill
- [x] 回测分析 Skill (因子分析 / 策略回测 / 时序回测)
- [x] 可视化 Skill
- [x] 品种池管理
- [x] LangChain Agent 集成
- [ ] Web 界面

## License

MIT
