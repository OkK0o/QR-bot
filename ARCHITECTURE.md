# 系统架构

## 概览

AI 驱动的期货量化研究平台，支持自然语言交互、因子研究、回测分析。

```
┌─────────────────────────────────────────────────────────────────┐
│                      LangChain Agent                            │
│  自然语言交互，自动调用工具完成任务                                 │
├─────────────────────────────────────────────────────────────────┤
│                         Skills 层                                │
│  用户交互接口，提供高层命令                                        │
├─────────────────────────────────────────────────────────────────┤
│                         Tools 层                                 │
│  底层工具函数，无状态，可复用                                       │
├─────────────────────────────────────────────────────────────────┤
│                         Core 层                                  │
│  数据管理、LLM 客户端                                             │
├─────────────────────────────────────────────────────────────────┤
│                        Storage 层                                │
│  data/, workspace/, extensions/                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## 快速开始

```bash
# 安装依赖
pip install -r requirements.txt

# 启动 Agent（自然语言交互）
python run_agent.py

# 示例指令
> 列出已有的因子
> 创建一个20日动量因子
> 用黑色系品种池回测 momentum_20d
> 生成因子分析图表
```

---

## LangChain Agent

基于 LangChain 的智能助手，自动调用 Skills 完成任务。

**使用方式：**
```python
from core.llm.langchain_client import create_quant_agent

agent = create_quant_agent(api_key='sk-xxx')

# 自然语言交互
agent.run("创建一个10日RSI因子并在黑色系上回测")
```

**特点：**
- 自动理解用户意图
- 多步骤任务自动编排
- 错误自动纠正
- 对话记忆

---

## Tools 层

| 模块 | 功能 | 主要方法 |
|------|------|----------|
| `tools.data` | 数据操作 | `get_field()`, `get_returns()`, `align()` |
| `tools.stat` | 统计函数 | `ts_mean()`, `ts_std()`, `ts_momentum()`, `cs_rank()` |
| `tools.calc` | 绩效计算 | `ic()`, `ic_summary()`, `quantile_returns()`, `sharpe()` |
| `tools.workspace` | 工作空间 | `create()`, `get()`, `list()`, `save_values()`, `load_values()` |
| `tools.plot` | 可视化 | `ic_analysis()`, `group_returns()`, `nav_curve()`, `factor_report()` |
| `tools.universe` | 品种池 | `get()`, `create()`, `filter()`, `align_to_universe()` |
| `tools.code` | 代码工具 | `validate()`, `execute()`, `add_tool()` |
| `tools.parse` | 解析工具 | `date()`, `date_range()`, `symbols()` |

### tools.universe 品种池

**预定义品种池：**
| 名称 | 描述 | 品种 |
|------|------|------|
| `black` | 黑色系 | RB, HC, I, J, JM, SF, SM, SS |
| `nonferrous` | 有色金属 | CU, AL, ZN, PB, NI, SN, BC |
| `energy` | 能源化工 | SC, FU, LU, BU, PG, EB, EG, TA, MA, PP, L, V, RU, NR, SP |
| `agriculture` | 农产品 | C, CS, A, M, Y, P, OI, RM, CF, SR, AP, CJ, JD, LH, PK |
| `precious` | 贵金属 | AU, AG |
| `financial` | 金融期货 | IF, IC, IH, IM, T, TF, TS |

**使用示例：**
```python
# 获取品种池
symbols = tools.universe.get("black")

# 创建自定义品种池（持久化保存）
tools.universe.create("my_pool", ["RB", "HC", "CU"], "我的品种池")
```

---

## Skills 层

| Skill | 命令 | 功能 |
|-------|------|------|
| **FactorSkill** | generate, calculate, list, get, delete | 因子管理 |
| **BacktestSkill** | run, list, get, delete, compare, targets, universes | 因子回测 |
| **StrategySkill** | create, combine, backtest, list, get, delete | 策略管理 |
| **PlotSkill** | factor, compare, ic, nav, groups, config, templates | 可视化 |
| **DataSkill** | status, load, info, update | 数据管理 |

### BacktestSkill 详解

**回测参数：**
```python
backtest.run(
    "momentum_20d",           # 因子名称
    target="return_1d_open",  # 预测目标
    universe="black",         # 品种池
    symbols=["RB", "HC"],     # 或直接指定品种
    n_groups=5,               # 分组数
    cost=0.0002,              # 交易成本
    save=True                 # 保存结果
)
```

**预定义 Targets：**
| Target | 描述 |
|--------|------|
| `return_1d_open` | 1日开盘价收益率 (默认) |
| `return_5d_open` | 5日开盘价收益率 |
| `return_1d_close` | 1日收盘价收益率 |
| `volatility_5d` | 5日未来波动率 |
| `direction_1d` | 1日涨跌方向 |

**数据泄露防护：**
```
factor[t] → target[t+1]
自动 shift(1) 对齐，确保用 t 日因子预测 t+1 日收益
```

---

## 数据流

```
1. 创建因子
   FactorSkill.generate("20日动量因子")
   └─→ tools.code.validate()
   └─→ tools.workspace.create('factor', ...)

2. 计算因子值
   FactorSkill.calculate("momentum_20d")
   └─→ DataManager.load_data()
   └─→ tools.code.execute(factor_code)
   └─→ tools.workspace.save_values('factor', ...)

3. 运行回测
   BacktestSkill.run("momentum_20d", universe="black")
   └─→ tools.workspace.load_values('factor', ...)
   └─→ tools.universe.align_to_universe() → 品种筛选
   └─→ factor.shift(1) → 时间对齐
   └─→ tools.calc.ic() / quantile_returns()
   └─→ tools.workspace.save_values('backtest', ...)

4. 生成图表
   PlotSkill.factor(backtest_name="xxx")
   └─→ tools.plot.factor_report()
   └─→ 保存到 ./plots/
```

---

## 存储结构

```
geekunion-competition/
├── run_agent.py              # Agent 入口
├── requirements.txt          # 依赖
├── config.yaml               # 配置
│
├── core/
│   ├── data/                 # 数据管理
│   │   └── data_manager.py
│   └── llm/                  # LLM 客户端
│       ├── client.py         # OpenAI SDK
│       └── langchain_client.py  # LangChain Agent
│
├── skills/                   # 技能层
│   ├── factor_skill.py
│   ├── backtest_skill.py
│   ├── strategy_skill.py
│   └── plot_skill.py
│
├── tools/                    # 工具层
│   ├── data_tools.py
│   ├── calc_tools.py
│   ├── stat_tools.py
│   ├── workspace_tools.py
│   ├── universe_tools.py
│   └── plot_tools.py
│
├── workspace/                # 工作空间（持久化）
│   ├── factors/              # 因子
│   │   └── momentum_20d/
│   │       ├── meta.json
│   │       ├── code.py
│   │       └── values/
│   ├── backtests/            # 回测结果
│   ├── strategys/            # 策略
│   ├── targets.json          # 自定义 target
│   ├── universes.json        # 自定义品种池
│   └── plot_config.json      # 绑图配置
│
├── data/                     # 原始数据
│   └── future_all1ddata_xxx.txt
│
├── plots/                    # 图表输出
│
└── extensions/               # 扩展
    └── metrics/              # 自定义指标
```

---

## 扩展点

| 扩展类型 | 方法 | 示例 |
|---------|------|------|
| 自定义指标 | `tools.add_tool()` | `add_tool('metric', 'omega', code)` |
| 自定义 Target | `backtest.save_target()` | `save_target('my_ret', 'return', {...})` |
| 自定义品种池 | `tools.universe.create()` | `create('my_pool', ['RB', 'HC'])` |
| 绘图模板 | `plot.templates()` | `templates('save', 'dark_theme')` |

---

## 关键指标

| 指标 | 含义 | 参考值 |
|------|------|--------|
| IC | 因子与收益的相关性 | > 0.03 |
| ICIR | IC 均值 / IC 标准差 | > 0.5 有效 |
| IC > 0 比例 | IC 为正的天数占比 | > 55% |
| 多空 Sharpe | 多空组合夏普比率 | > 1.0 |
| 分组单调性 | 分组收益是否单调 | 是 |

---

## 环境要求

```bash
Python >= 3.10

# 核心
pandas, numpy (<2.0), scipy, matplotlib

# LangChain
langchain, langchain-openai, openai

# 存储
pyarrow, pyyaml
```
