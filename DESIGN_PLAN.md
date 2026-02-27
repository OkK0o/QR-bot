# 量化回测管理平台 - 设计方案

## 一、项目定位

**核心价值：AI驱动的量化研究全流程管理平台**

解决量化研究员的核心痛点：
1. 📊 **数据管理繁琐** - 自动更新、复权、质量检查
2. 🔬 **因子测试重复** - 自动生成、测试、历史管理
3. 📈 **策略回测分散** - 统一管理、对比、归因分析
4. 📝 **分析报告耗时** - AI自动生成深度分析报告

## 二、系统架构

### 2.1 整体架构图

```
QuantAgent (量化研究Agent)
    │
    ├─ Skills (技能系统)
    │   ├─ /factor     - 因子研发技能
    │   ├─ /backtest   - 策略回测技能
    │   ├─ /data       - 数据管理技能
    │   └─ /analyze    - 智能分析技能
    │
    ├─ Workflows (工作流引擎)
    │   ├─ factor_generate_workflow     - 因子生成工作流
    │   ├─ backtest_analyze_workflow    - 回测分析工作流
    │   ├─ chat_workflow                - 对话式分析工作流
    │   └─ ...                          - 可扩展更多工作流
    │
    ├─ Tools (工具库)
    │   ├─ Data Tools      - 数据加载、更新、复权
    │   ├─ Factor Tools    - 因子计算、IC/IR、分层测试
    │   ├─ Backtest Tools  - 指标计算、归因分析
    │   ├─ AI Tools        - LLM生成、代码验证
    │   └─ Visual Tools    - 可视化图表
    │
    ├─ Core Managers (核心管理器)
    │   ├─ DataManager        - 数据管理
    │   ├─ FactorManager      - 因子管理
    │   └─ StrategyManager    - 策略管理
    │
    └─ Storage (存储层)
        ├─ data/              - 行情数据
        ├─ workspace/         - 工作空间（因子、策略）
        └─ database/          - 元数据（SQLite）
```

### 2.2 目录结构

```
backtest-manager/
├── README.md                    # 项目说明
├── DESIGN_PLAN.md              # 本设计文档
├── requirements.txt            # 依赖
├── config.yaml                 # 配置文件
├── main.py                     # 主入口
│
├── core/                       # 核心模块
│   ├── __init__.py
│   ├── agent.py               # Agent主类
│   ├── workflow_manager.py    # Workflow管理器
│   ├── tool_registry.py       # 工具注册表
│   │
│   ├── data/                  # 数据管理
│   │   ├── data_manager.py   # 数据管理器（核心）
│   │   ├── updater.py         # 数据更新
│   │   ├── adjuster.py        # 复权处理
│   │   └── validator.py       # 数据质量检查
│   │
│   ├── factor/                # 因子管理
│   │   ├── factor_manager.py # 因子管理器（核心）
│   │   ├── generator.py       # 因子生成器
│   │   ├── tester.py          # 因子测试
│   │   └── calculator.py      # IC/IR计算
│   │
│   ├── strategy/              # 策略管理
│   │   ├── strategy_manager.py # 策略管理器（核心）
│   │   ├── backtest_engine.py  # 回测引擎接口
│   │   └── metrics.py          # 指标计算
│   │
│   └── database/              # 数据库
│       ├── models.py          # 数据模型
│       └── queries.py         # 查询接口
│
├── workflows/                  # 工作流定义
│   ├── __init__.py
│   ├── base_workflow.py       # Workflow基类
│   ├── factor_generate_workflow.py    # 因子生成工作流
│   ├── backtest_analyze_workflow.py   # 回测分析工作流
│   ├── chat_workflow.py               # 对话式工作流
│   └── ...                            # 其他工作流
│
├── tools/                      # 工具实现
│   ├── __init__.py
│   ├── base_tool.py           # Tool基类
│   ├── data_tools.py          # 数据工具
│   ├── factor_tools.py        # 因子工具
│   ├── backtest_tools.py      # 回测工具
│   ├── ai_tools.py            # AI工具
│   └── visual_tools.py        # 可视化工具
│
├── skills/                     # Skills定义
│   ├── __init__.py
│   ├── factor_skill.py        # 因子研发技能
│   ├── backtest_skill.py      # 回测分析技能
│   ├── data_skill.py          # 数据管理技能
│   └── analyze_skill.py       # 智能分析技能
│
├── ai/                         # AI模块
│   ├── __init__.py
│   ├── llm_client.py          # LLM统一接口
│   ├── prompts/               # 提示词库
│   │   ├── factor_prompts.py
│   │   ├── analysis_prompts.py
│   │   └── ...
│   └── memory.py              # 对话记忆管理
│
├── ui/                         # 用户界面
│   ├── cli.py                 # 命令行界面
│   └── web_app.py             # Streamlit Web界面
│
├── data/                       # 数据存储
│   ├── raw/                   # 原始数据
│   │   └── futures/           # 期货数据
│   │       ├── RB/
│   │       ├── HC/
│   │       └── ...
│   ├── processed/             # 处理后数据
│   └── metadata.db            # 数据元信息
│
├── workspace/                  # 工作空间
│   ├── factors/               # 因子工作区
│   │   ├── factor_registry.db # 因子注册表
│   │   └── [因子名]/
│   │       ├── meta.json
│   │       ├── code.py
│   │       ├── tests/
│   │       └── results/
│   │
│   └── strategies/            # 策略工作区
│       ├── strategy_registry.db
│       └── [策略名]/
│           ├── meta.json
│           ├── backtests/
│           └── reports/
│
└── tests/                      # 测试代码
    ├── test_data_manager.py
    ├── test_factor_manager.py
    └── ...
```

## 三、核心模块设计

### 3.1 Agent系统

#### QuantAgent - 主Agent类

```python
class QuantAgent:
    """量化研究Agent - 系统核心"""

    # 初始化
    def __init__(self, llm_client, data_manager, factor_manager, strategy_manager)

    # 执行技能
    async def execute_skill(self, skill_name: str, **kwargs) -> dict

    # 调用工具
    async def use_tool(self, tool_name: str, params: dict) -> Any

    # 获取可用工具列表（用于Function Calling）
    def get_available_tools(self) -> List[dict]
```

### 3.2 Skills系统

#### Skill 1: /factor - 因子研发

**子命令：**
- `/factor generate <idea>` - 从自然语言生成因子
- `/factor test <factor_id>` - 测试因子
- `/factor list [--tags] [--favorited]` - 列出因子
- `/factor compare <test_ids>` - 对比测试结果
- `/factor chat` - 对话式因子开发

**工作流：** `factor_generate_workflow`

**流程：**
```
用户输入想法
  → AI解析想法（提取因子名、类型、逻辑）
  → AI生成Python代码
  → 验证代码（语法、逻辑）
  → 保存因子文件
  → 自动加载数据
  → 计算因子值
  → 测试IC/IR
  → 分层回测
  → AI生成分析报告
```

#### Skill 2: /backtest - 策略回测

**子命令：**
- `/backtest add <equity_file>` - 添加回测结果
- `/backtest analyze <backtest_id>` - 分析回测
- `/backtest compare <backtest_ids>` - 对比多个回测
- `/backtest report <backtest_id>` - 生成报告
- `/backtest chat <backtest_id>` - 对话式深度分析

**工作流：** `backtest_analyze_workflow`

**流程：**
```
加载回测数据（权益曲线、交易记录）
  → 计算基础指标（年化收益、夏普、回撤等）
  → 归因分析（收益来源、品种贡献）
  → 风险分析（回撤期、尾部风险）
  → AI生成深度分析报告
```

#### Skill 3: /data - 数据管理

**子命令：**
- `/data update [symbols]` - 更新数据
- `/data status` - 查看数据状态
- `/data clean` - 清理无效数据
- `/data export` - 导出数据

#### Skill 4: /analyze - 智能分析

**子命令：**
- `/analyze factor <test_id>` - 因子深度分析
- `/analyze strategy <backtest_id>` - 策略深度分析
- `/analyze market <date_range>` - 市场环境分析

### 3.3 Workflow系统

#### Workflow定义规范

```python
class BaseWorkflow:
    """Workflow基类"""

    # 属性
    name: str                    # Workflow名称
    description: str             # 描述
    states: Dict[str, Callable]  # 状态字典
    transitions: Dict            # 状态转换规则
    tools: List[str]             # 需要的工具列表

    # 运行方法
    async def run(self, context: dict) -> Any
```

#### 主要Workflows

1. **factor_generate_workflow** - 因子生成工作流
   - 状态：parse_idea → generate_code → validate_code → save_factor → test_factor → analyze_result
   - 支持失败重试

2. **backtest_analyze_workflow** - 回测分析工作流
   - 状态：load_backtest → calc_metrics → attribution → risk_analysis → generate_report

3. **chat_workflow** - 对话式工作流
   - 状态：listen → understand → plan_action → execute → respond（循环）
   - 支持Function Calling

4. **factor_optimize_workflow** - 因子优化工作流（扩展）
   - 状态：analyze_current → generate_variants → batch_test → compare_results → recommend

### 3.4 Tools系统

#### Tool接口规范

```python
class BaseTool:
    """Tool基类"""

    name: str           # 工具名称
    description: str    # 工具描述
    parameters: dict    # 参数schema（OpenAI格式）

    async def execute(self, params: dict) -> Any
```

#### 主要Tools

**数据工具：**
- `data_loader` - 加载数据（支持复权）
- `data_updater` - 更新数据
- `data_adjuster` - 复权处理

**因子工具：**
- `factor_calculator` - 执行因子代码计算因子值
- `ic_calculator` - 计算IC/IR
- `layer_backtester` - 分层回测
- `factor_manager.create` - 创建因子
- `factor_manager.list` - 列出因子

**回测工具：**
- `backtest_loader` - 加载回测数据
- `metrics_calculator` - 计算指标
- `attribution_analyzer` - 归因分析
- `risk_analyzer` - 风险分析

**AI工具：**
- `llm_generate` - LLM生成内容
- `code_validator` - 代码验证
- `code_executor` - 安全执行代码

**可视化工具：**
- `plot_ic_series` - IC时间序列图
- `plot_equity_curve` - 权益曲线图
- `plot_drawdown` - 回撤图

### 3.5 数据管理系统

#### DataManager - 数据管理核心

**核心功能：**

1. **数据更新**
```python
def update_data(self, symbols: List[str], start: str = None, end: str = None, force: bool = False)
```
- 增量更新（自动检测本地最后日期）
- 数据质量检查
- 保存原始数据（不复权）

2. **数据获取**
```python
def get_data(self, symbols: List[str], start: str, end: str, adjust: str = 'pre', fields: List[str] = None) -> pd.DataFrame
```
- 支持复权方式：none、pre、post、ratio
- 字段筛选
- 缓存机制

3. **复权处理**
```python
class DataAdjuster:
    def adjust(self, data: pd.DataFrame, method: str) -> pd.DataFrame
```
- 前复权：保持最新价格
- 后复权：保持最早价格
- 比率复权：用于收益率计算

4. **数据质量检查**
```python
class DataValidator:
    def check(self, data: pd.DataFrame) -> bool
```
- 检查缺失值
- 检查异常涨跌幅
- 检查重复日期
- 检查成交量异常

#### 数据存储结构

```
data/raw/futures/RB/
  ├── continuous.parquet       # 主连数据（不复权）
  ├── dominant_mapping.csv     # 主力映射表 [date, contract, switch]
  └── contracts/               # 各合约原始数据
      ├── RB2501.parquet
      ├── RB2505.parquet
      └── ...
```

### 3.6 因子管理系统

#### FactorManager - 因子管理核心

**核心功能：**

1. **创建因子**
```python
def create_factor(self, name: str, description: str, code: str, tags: List[str]) -> str
```
- 生成factor_id
- 保存代码文件
- 创建目录结构
- 注册到数据库

2. **测试因子**
```python
def test_factor(self, factor_id: str, symbols: List[str], start: str, end: str, params: dict = None) -> str
```
- 加载数据
- 执行因子代码
- 计算IC/IR
- 分层回测
- 保存测试记录

3. **因子查询**
```python
def list_factors(self, tags: List[str] = None, favorited: bool = None, sort_by: str = 'created_at') -> List[dict]
```
- 标签筛选
- 收藏筛选
- 排序（按创建时间、IC、IR等）

4. **测试对比**
```python
def compare_tests(self, test_ids: List[str]) -> pd.DataFrame
```
- 横向对比多个测试结果
- 生成对比表格

#### 因子存储结构

```
workspace/factors/momentum_20d/
  ├── meta.json               # 因子元信息
  ├── code.py                 # 因子代码
  ├── tests/                  # 测试历史
  │   ├── test_001.json
  │   └── test_002.json
  └── results/                # 详细结果
      ├── ic_test_001.parquet
      └── layers_test_001.parquet
```

#### 数据库Schema

```sql
-- factors表
CREATE TABLE factors (
    id TEXT PRIMARY KEY,
    name TEXT UNIQUE NOT NULL,
    description TEXT,
    tags TEXT,                  -- JSON数组
    created_at TEXT,
    test_count INTEGER DEFAULT 0,
    favorited INTEGER DEFAULT 0,
    best_ic REAL,
    best_ic_ir REAL
);

-- factor_tests表
CREATE TABLE factor_tests (
    test_id TEXT PRIMARY KEY,
    factor_id TEXT,
    test_date TEXT,
    symbols TEXT,               -- JSON数组
    start_date TEXT,
    end_date TEXT,
    params TEXT,                -- JSON
    ic_mean REAL,
    ic_ir REAL,
    ic_positive_rate REAL,
    layer_top_return REAL,
    layer_bottom_return REAL,
    FOREIGN KEY (factor_id) REFERENCES factors(id)
);
```

### 3.7 策略管理系统

#### StrategyManager - 策略管理核心

**核心功能：**

1. **创建策略**
```python
def create_strategy(self, name: str, description: str, tags: List[str]) -> str
```

2. **添加回测**
```python
def add_backtest(self, strategy_id: str, equity_file: str, signals_file: str = None, trades_file: str = None) -> str
```
- 读取权益曲线
- 计算指标
- 保存回测记录

3. **策略查询**
```python
def list_strategies(self, tags: List[str] = None, favorited: bool = None) -> List[dict]
```

4. **回测对比**
```python
def compare_backtests(self, backtest_ids: List[str]) -> pd.DataFrame
```

#### 策略存储结构

```
workspace/strategies/trend_following_v1/
  ├── meta.json
  ├── backtests/
  │   ├── bt_001.json
  │   └── bt_002.json
  └── reports/
      └── analysis_bt_001.md
```

## 四、AI集成

### 4.1 LLM Client

支持多种LLM：
- Deepseek（推荐，性价比高）
- GPT-4
- Claude
- 通义千问

统一接口：
```python
class LLMClient:
    def generate(self, prompt: str, temperature: float = 0.5) -> str

    def chat(self, messages: List[dict], tools: List[dict] = None, tool_choice: str = "auto") -> Response
```

### 4.2 提示词设计

**因子生成提示词：**
- 解析想法提示词
- 代码生成提示词
- 代码修复提示词

**分析报告提示词：**
- 因子分析提示词
- 策略分析提示词
- 对比分析提示词

### 4.3 Function Calling

用于对话式分析，Agent自主决定调用什么工具。

工具定义格式（OpenAI格式）：
```json
{
    "type": "function",
    "function": {
        "name": "load_backtest",
        "description": "加载回测数据",
        "parameters": {
            "type": "object",
            "properties": {
                "backtest_id": {"type": "string"}
            },
            "required": ["backtest_id"]
        }
    }
}
```

## 五、使用流程

### 5.1 命令行使用

```bash
# 初始化
python main.py init

# 数据管理
python main.py data update --symbols RB,HC,I

# 因子生成
python main.py factor generate "20日动量因子" --symbols RB,HC,I --start 2020-01-01

# 因子对话
python main.py factor chat

# 策略分析
python main.py backtest analyze bt_001

# 策略对话
python main.py backtest chat bt_001

# 因子列表
python main.py factor list --tags momentum --favorited
```

### 5.2 Web界面使用

```bash
python main.py web
```

启动Streamlit界面，提供可视化操作：
- 📊 数据管理页面
- 🔬 因子生成页面
- 📈 策略分析页面
- 🤖 AI对话页面

## 六、技术栈

### 6.1 核心依赖

```yaml
# LLM
openai>=1.0.0                  # 统一接口

# 数据处理
pandas>=2.0.0
numpy>=1.24.0
rqdatac                        # RiceQuant数据
pyarrow                        # Parquet支持

# 因子分析
alphalens-reloaded             # 因子分析
empyrical                      # 回测指标

# 数据库
sqlalchemy>=2.0.0

# 可视化
matplotlib>=3.7.0
plotly>=5.0.0

# Web界面
streamlit>=1.28.0

# 异步
asyncio
aiohttp
```

### 6.2 可选依赖

```yaml
# 如果使用LangGraph（更强大的Agent框架）
langchain>=0.1.0
langgraph>=0.0.20
```

## 七、实现计划

### Phase 1: 基础设施（第1-2周）

**Week 1:**
- [x] 项目结构搭建
- [ ] 配置系统（config.yaml）
- [ ] 数据管理系统
  - [ ] DataManager实现
  - [ ] 数据更新功能
  - [ ] 复权处理
  - [ ] 数据质量检查
- [ ] 数据库设计与实现

**Week 2:**
- [ ] 因子管理系统
  - [ ] FactorManager实现
  - [ ] 因子创建、保存
  - [ ] 因子测试功能
  - [ ] IC/IR计算
  - [ ] 分层回测
- [ ] 策略管理系统
  - [ ] StrategyManager实现
  - [ ] 回测记录管理
  - [ ] 指标计算

### Phase 2: Agent系统（第3-4周）

**Week 3:**
- [ ] Agent核心框架
  - [ ] QuantAgent类
  - [ ] WorkflowManager
  - [ ] ToolRegistry
- [ ] Tools实现
  - [ ] 数据工具
  - [ ] 因子工具
  - [ ] 回测工具
  - [ ] AI工具

**Week 4:**
- [ ] Workflows实现
  - [ ] factor_generate_workflow
  - [ ] backtest_analyze_workflow
  - [ ] chat_workflow
- [ ] Skills实现
  - [ ] factor_skill
  - [ ] backtest_skill
  - [ ] data_skill

### Phase 3: AI集成（第5周）

**Week 5:**
- [ ] LLM Client实现
- [ ] 提示词设计与优化
- [ ] Function Calling集成
- [ ] 因子自动生成功能
- [ ] AI分析报告生成

### Phase 4: 用户界面（第6周）

**Week 6:**
- [ ] CLI命令行实现
- [ ] Streamlit Web界面
  - [ ] 数据管理页面
  - [ ] 因子生成页面
  - [ ] 策略分析页面
  - [ ] AI对话页面

### Phase 5: 测试与优化（第7周）

**Week 7:**
- [ ] 单元测试
- [ ] 集成测试
- [ ] 性能优化
- [ ] 文档完善

### Phase 6: 高级功能（第8周+）

**可选扩展：**
- [ ] 因子自动优化Agent
- [ ] 多因子组合优化
- [ ] 实盘信号对比分析
- [ ] 文献阅读Agent
- [ ] 策略代码生成

## 八、比赛提交材料准备

### 8.1 作品说明文档

**内容：**
1. 问题描述
   - 量化研究中的数据管理痛点
   - 因子测试重复性工作
   - 策略分析耗时问题

2. 解决方案
   - Agent架构设计
   - Workflow自动化流程
   - AI深度集成

3. 技术实现
   - 核心模块介绍
   - 关键技术点

4. 效果对比
   - 传统方式 vs AI辅助方式
   - 时间节省、效率提升

### 8.2 演示视频/PPT

**演示内容：**
1. 因子自动生成演示（3分钟）
   - 输入想法 → 自动生成代码 → 自动测试 → AI报告
2. 策略回测分析演示（3分钟）
   - 上传回测结果 → AI深度分析 → 对话式追问
3. 工作流展示（2分钟）
   - 展示Workflow如何串联各个步骤
4. 实用价值说明（2分钟）

### 8.3 源代码

- 完整可运行的代码
- README说明文档
- requirements.txt
- 配置示例

### 8.4 亮点总结

**解决实际痛点：**
✅ 数据管理自动化（更新、复权、质量检查）
✅ 因子生成零代码（描述想法即可）
✅ 测试历史完整管理（可追溯、可对比）
✅ AI深度分析（归因、风险、优化建议）

**AI使用深度：**
✅ 不只是生成文本报告，而是参与全流程
✅ 代码生成、验证、优化形成闭环
✅ 对话式分析，像和资深分析师讨论

**技术亮点：**
✅ Agent + Workflow架构清晰、易扩展
✅ Function Calling实现智能工具调用
✅ 支持多种LLM（Deepseek、GPT、Claude）
✅ Web + CLI双界面

**可推广性：**
✅ 其他量化研究员可直接使用
✅ 降低因子研发门槛
✅ 提升团队研发效率

## 九、风险与挑战

### 9.1 技术风险

1. **AI代码生成质量**
   - 缓解：多轮验证、人工review机制
   - 备选：提供代码模板库

2. **数据获取限制**
   - RiceQuant API可能有限制
   - 备选：支持多数据源

3. **性能问题**
   - 大量数据计算可能慢
   - 缓解：缓存机制、并行计算

### 9.2 时间风险

- 8周时间可能紧张
- 应对：先实现核心功能，高级功能可选

## 十、成功标准

### 10.1 功能完整性

- [x] 数据管理系统正常运行
- [ ] 因子自动生成功能可用
- [ ] 策略回测分析功能可用
- [ ] AI分析报告质量良好

### 10.2 实用性

- [ ] 真实解决量化研究痛点
- [ ] 使用门槛低（自然语言交互）
- [ ] 效率提升明显（30分钟 → 3分钟）

### 10.3 展示效果

- [ ] 演示流畅、功能完整
- [ ] PPT清晰、亮点突出
- [ ] 代码规范、可运行

---

**项目定位：不是为了用AI而用AI，而是真正提升量化研究效率的实用工具**

**核心价值：让量化研究员专注于策略思考，而不是重复性工作**
