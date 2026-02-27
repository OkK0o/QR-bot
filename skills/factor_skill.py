"""
因子管理Skill - 使用 WorkspaceTools 管理因子
"""

import os
from typing import List, Optional, Dict, Any
from datetime import datetime

import pandas as pd

from .base_skill import BaseSkill
from core.data import DataManager
from core.llm import LLMClient
import tools


# 因子代码模板
FACTOR_TEMPLATE = '''"""
因子: {name}
描述: {description}
分类: {category}
创建时间: {created_at}
"""

import pandas as pd
import numpy as np
import tools


def calculate(data: pd.DataFrame) -> pd.DataFrame:
    """
    计算因子值

    Args:
        data: MultiIndex DataFrame, columns=(symbol, field)

    Returns:
        DataFrame: index=日期, columns=品种
    """
{code}
'''


class FactorSkill(BaseSkill):
    """
    因子管理技能

    命令：
    - generate: 根据自然语言生成因子
    - calculate: 计算因子值
    - list: 列出所有因子
    - get: 获取因子详情
    - delete: 删除因子
    """

    def __init__(self, data_manager: DataManager, llm_config: dict = None):
        super().__init__(
            name="factor",
            description="因子管理 - 生成因子代码、计算因子值"
        )
        self.data_manager = data_manager

        # LLM
        self.llm = None
        self.llm_config = llm_config or {}
        self._init_llm()

        self.register_commands()

    def _init_llm(self):
        """初始化LLM"""
        try:
            api_key = self.llm_config.get('api_key') or os.getenv('DEEPSEEK_API_KEY') or os.getenv('OPENAI_API_KEY')
            base_url = self.llm_config.get('base_url') or os.getenv('LLM_BASE_URL', 'https://api.deepseek.com/v1')
            model = self.llm_config.get('model', 'deepseek-chat')

            if api_key:
                self.llm = LLMClient(provider="openai", api_key=api_key, base_url=base_url, model=model)
        except Exception:
            pass

    def register_commands(self):
        """注册子命令"""

        self.add_command(
            name="generate",
            func=self.generate_factor,
            description="根据自然语言描述生成因子代码",
            args_schema={
                "type": "object",
                "properties": {
                    "idea": {"type": "string", "description": "因子想法描述"},
                    "name": {"type": "string", "description": "因子名称（可选）"},
                    "category": {"type": "string", "description": "分类: momentum, volatility, volume, custom"}
                },
                "required": ["idea"]
            }
        )

        self.add_command(
            name="calculate",
            func=self.calculate_factor,
            description="计算因子值",
            args_schema={
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "因子名称"},
                    "start_date": {"type": "string", "description": "开始日期"},
                    "end_date": {"type": "string", "description": "结束日期"},
                    "symbols": {"type": "array", "items": {"type": "string"}, "description": "品种列表"},
                    "save": {"type": "boolean", "description": "是否保存结果"}
                },
                "required": ["name"]
            }
        )

        self.add_command(
            name="list",
            func=self.list_factors,
            description="列出所有因子",
            args_schema={
                "type": "object",
                "properties": {
                    "category": {"type": "string", "description": "按分类过滤"}
                }
            }
        )

        self.add_command(
            name="get",
            func=self.get_factor,
            description="获取因子详情",
            args_schema={
                "type": "object",
                "properties": {"name": {"type": "string", "description": "因子名称"}},
                "required": ["name"]
            }
        )

        self.add_command(
            name="delete",
            func=self.delete_factor,
            description="删除因子",
            args_schema={
                "type": "object",
                "properties": {"name": {"type": "string", "description": "因子名称"}},
                "required": ["name"]
            }
        )

        self.add_command(
            name="analyze",
            func=self.analyze_factor,
            description="分析因子 (IC/ICIR/分组收益)",
            args_schema={
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "因子名称"},
                    "start_date": {"type": "string", "description": "开始日期"},
                    "end_date": {"type": "string", "description": "结束日期"},
                    "symbols": {"type": "array", "items": {"type": "string"}, "description": "品种列表"},
                    "n_groups": {"type": "integer", "description": "分组数量，默认5"}
                },
                "required": ["name"]
            }
        )

    def generate_factor(
        self,
        idea: str,
        name: Optional[str] = None,
        category: str = "custom"
    ) -> Dict[str, Any]:
        """生成因子代码"""

        # 使用 LLM 或规则生成
        if self.llm:
            result = self._generate_with_llm(idea, name, category)
        else:
            result = self._generate_with_rules(idea, name, category)

        if result is None:
            return {"success": False, "message": "因子生成失败"}

        factor_name = result['name']
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # 生成完整代码
        code_content = FACTOR_TEMPLATE.format(
            name=factor_name,
            description=result['description'],
            category=result['category'],
            created_at=created_at,
            code=result['code']
        )

        # 验证完整代码
        validation = tools.code.validate(code_content)
        if not validation['valid']:
            return {"success": False, "message": f"代码验证失败: {validation['error']}"}

        # 检查是否已存在
        if tools.workspace.get('factor', factor_name):
            return {"success": False, "message": f"因子 '{factor_name}' 已存在"}

        # 使用 WorkspaceTools 创建
        try:
            item_dir = tools.workspace.create(
                item_type='factor',
                name=factor_name,
                description=result['description'],
                code=code_content,
                category=result['category'],
                metadata={
                    "idea": idea,
                    "generator": result.get('generator', 'rules')
                }
            )

            return {
                "success": True,
                "name": factor_name,
                "description": result['description'],
                "category": result['category'],
                "path": item_dir,
                "code": code_content
            }

        except Exception as e:
            return {"success": False, "message": str(e)}

    def _generate_with_llm(self, idea: str, name: Optional[str], category: str) -> Optional[Dict]:
        """使用 LLM 生成"""
        prompt = f'''你是量化因子开发专家。根据描述生成因子计算代码。

数据格式:
- data: MultiIndex DataFrame, columns=(symbol, field)
- 字段: closew, openw, highw, loww, volume99, open_interest99

可用工具:
- tools.data.get_field(data, 'closew') → DataFrame (index=日期, columns=品种)
- tools.stat.ts_mean(df, window), ts_std, ts_momentum
- tools.stat.cs_rank(df), cs_zscore

要求:
- 返回 DataFrame: index=日期, columns=品种
- 只输出 calculate 函数体代码 (不要 def 行)
- 使用 tools.data.get_field 获取数据
- 处理 NaN

描述: {idea}

只输出函数体代码:'''

        try:
            response = self.llm.generate(prompt, temperature=0.3)
            code = tools.code.clean(response)

            # 添加缩进
            code_lines = code.split('\n')
            indented = '\n'.join(['    ' + line for line in code_lines])

            # 生成名称
            if name is None:
                name_response = self.llm.generate(
                    f'为因子起英文名(下划线连接，如momentum_20d)，只输出名称:\n{idea}',
                    temperature=0.1
                )
                name = ''.join(c for c in name_response.strip().lower().replace(' ', '_')
                              if c.isalnum() or c == '_')[:30]

            # 推断分类
            if category == "custom":
                for cat, keywords in [
                    ('momentum', ['动量', 'momentum', '涨幅']),
                    ('volatility', ['波动', 'volatility', 'vol', '标准差']),
                    ('volume', ['成交量', 'volume', '换手', '持仓']),
                    ('technical', ['rsi', 'macd', '均线', 'ma', 'boll'])
                ]:
                    if any(k in idea.lower() for k in keywords):
                        category = cat
                        break

            return {
                "name": name or f"factor_{tools.code.generate_id(idea)}",
                "description": idea,
                "category": category,
                "code": indented,
                "generator": "llm"
            }

        except Exception:
            return None

    def _generate_with_rules(self, idea: str, name: Optional[str], category: str) -> Optional[Dict]:
        """规则匹配生成"""
        import re
        idea_lower = idea.lower()

        # 动量因子
        match = re.search(r'(\d+)\s*[日天]?\s*(动量|momentum)', idea_lower)
        if match or '动量' in idea_lower:
            n = int(match.group(1)) if match else 20
            factor_name = name or f"momentum_{n}d"
            code = f'''    close = tools.data.get_field(data, 'closew')
    return tools.stat.ts_momentum(close, {n})'''
            return {
                "name": factor_name,
                "description": f"{n}日动量因子 - 当前价格/N日前价格-1",
                "category": "momentum",
                "code": code,
                "generator": "rules"
            }

        # 波动率
        match = re.search(r'(\d+)\s*[日天]?\s*(波动率|volatility|vol)', idea_lower)
        if match or '波动率' in idea_lower:
            n = int(match.group(1)) if match else 20
            factor_name = name or f"volatility_{n}d"
            code = f'''    close = tools.data.get_field(data, 'closew')
    returns = close.pct_change()
    return tools.stat.ts_std(returns, {n})'''
            return {
                "name": factor_name,
                "description": f"{n}日波动率因子 - 收益率的滚动标准差",
                "category": "volatility",
                "code": code,
                "generator": "rules"
            }

        # 均线偏离
        match = re.search(r'(\d+)\s*[日天]?\s*(均线|ma)', idea_lower)
        if match or '均线' in idea_lower:
            n = int(match.group(1)) if match else 20
            factor_name = name or f"ma_deviation_{n}d"
            code = f'''    close = tools.data.get_field(data, 'closew')
    ma = tools.stat.ts_mean(close, {n})
    return (close - ma) / ma'''
            return {
                "name": factor_name,
                "description": f"{n}日均线偏离因子 - (价格-均线)/均线",
                "category": "technical",
                "code": code,
                "generator": "rules"
            }

        # RSI
        match = re.search(r'(\d+)\s*[日天]?\s*rsi', idea_lower)
        if match or 'rsi' in idea_lower:
            n = int(match.group(1)) if match else 14
            factor_name = name or f"rsi_{n}d"
            code = f'''    close = tools.data.get_field(data, 'closew')
    delta = close.diff()
    gain = delta.where(delta > 0, 0)
    loss = -delta.where(delta < 0, 0)
    avg_gain = tools.stat.ts_mean(gain, {n})
    avg_loss = tools.stat.ts_mean(loss, {n})
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))'''
            return {
                "name": factor_name,
                "description": f"{n}日RSI因子 - 相对强弱指标",
                "category": "technical",
                "code": code,
                "generator": "rules"
            }

        # 成交量比率
        match = re.search(r'(\d+)\s*[日天]?\s*(成交量|volume)', idea_lower)
        if match or '成交量' in idea_lower:
            n = int(match.group(1)) if match else 20
            factor_name = name or f"volume_ratio_{n}d"
            code = f'''    volume = tools.data.get_field(data, 'volume99')
    ma_volume = tools.stat.ts_mean(volume, {n})
    return volume / ma_volume'''
            return {
                "name": factor_name,
                "description": f"{n}日成交量比率因子 - 当前量/均量",
                "category": "volume",
                "code": code,
                "generator": "rules"
            }

        # 截面排名
        if '截面' in idea_lower and ('排名' in idea_lower or 'rank' in idea_lower):
            factor_name = name or "cs_return_rank"
            code = '''    close = tools.data.get_field(data, 'closew')
    returns = close.pct_change()
    return tools.stat.cs_rank(returns)'''
            return {
                "name": factor_name,
                "description": "截面收益排名因子 - 每日收益的截面排名",
                "category": "custom",
                "code": code,
                "generator": "rules"
            }

        # 默认模板
        factor_name = name or f"custom_{tools.code.generate_id(idea)}"
        code = f'''    # {idea}
    # TODO: 实现因子逻辑
    close = tools.data.get_field(data, 'closew')
    return close.pct_change()'''

        return {
            "name": factor_name,
            "description": f"自定义因子: {idea}",
            "category": category,
            "code": code,
            "generator": "template"
        }

    def calculate_factor(
        self,
        name: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        symbols: Optional[List[str]] = None,
        save: bool = True
    ) -> Dict[str, Any]:
        """计算因子值"""
        # 检查因子是否存在
        factor_info = tools.workspace.get('factor', name)
        if factor_info is None:
            return {"success": False, "message": f"因子不存在: {name}"}

        try:
            # 加载数据
            start_date = tools.parse.date(start_date) if start_date else None
            end_date = tools.parse.date(end_date) if end_date else None

            data = self.data_manager.load_data(
                symbols=symbols,
                start_date=start_date,
                end_date=end_date
            )

            # 加载并执行因子代码
            code = tools.workspace.load_code('factor', name)
            exec_globals = tools.code.execute(code)
            calculate_func = exec_globals['calculate']
            factor_values = calculate_func(data)

            # 保存结果
            if save:
                tools.workspace.save_values('factor', name, factor_values)
                tools.workspace.update('factor', name, {'status': 'calculated'})

            return {
                "success": True,
                "name": name,
                "shape": factor_values.shape,
                "date_range": f"{factor_values.index[0]} ~ {factor_values.index[-1]}",
                "data": factor_values
            }

        except Exception as e:
            return {"success": False, "message": f"计算失败: {e}"}

    def list_factors(self, category: str = None) -> Dict[str, Any]:
        """列出所有因子"""
        factors = tools.workspace.list('factor', category=category)
        return {
            "success": True,
            "count": len(factors),
            "factors": factors
        }

    def get_factor(self, name: str) -> Dict[str, Any]:
        """获取因子详情"""
        factor_info = tools.workspace.get('factor', name)
        if factor_info is None:
            return {"success": False, "message": f"因子不存在: {name}"}

        # 加载代码
        code = tools.workspace.load_code('factor', name)

        # 列出已保存的值
        values = tools.workspace.list_values('factor', name)

        return {
            "success": True,
            **factor_info,
            "code": code,
            "saved_values": values
        }

    def delete_factor(self, name: str) -> Dict[str, Any]:
        """删除因子"""
        if tools.workspace.delete('factor', name):
            return {"success": True, "message": f"已删除: {name}"}
        return {"success": False, "message": f"因子不存在: {name}"}

    def analyze_factor(
        self,
        name: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        symbols: Optional[List[str]] = None,
        n_groups: int = 5
    ) -> Dict[str, Any]:
        """
        分析因子

        计算:
        - IC 均值/标准差/ICIR
        - IC 胜率 (IC > 0 的比例)
        - 分组收益
        - 多空组合绩效
        """
        # 检查因子是否存在
        factor_info = tools.workspace.get('factor', name)
        if factor_info is None:
            return {"success": False, "message": f"因子不存在: {name}"}

        try:
            # 尝试加载已计算的因子值
            factor_values = tools.workspace.load_values('factor', name)

            if factor_values is None:
                # 需要先计算因子
                calc_result = self.calculate_factor(name, start_date, end_date, symbols, save=True)
                if not calc_result.get('success'):
                    return calc_result
                factor_values = calc_result['data']

            # 加载价格数据计算收益率
            start_date = tools.parse.date(start_date) if start_date else None
            end_date = tools.parse.date(end_date) if end_date else None

            data = self.data_manager.load_data(
                symbols=symbols,
                start_date=start_date,
                end_date=end_date
            )
            prices = tools.data.get_field(data, 'closew')
            returns = prices.pct_change()

            # 对齐
            common_idx = factor_values.index.intersection(returns.index)
            common_cols = factor_values.columns.intersection(returns.columns)
            factor_values = factor_values.loc[common_idx, common_cols]
            returns = returns.loc[common_idx, common_cols]

            # 因子分析 (使用 calc_tools)
            analysis = tools.calc.factor_summary(factor_values, returns, n_groups)

            return {
                "success": True,
                "name": name,
                "ic": analysis['ic'],
                "group_returns": analysis['group_returns'],
                "long_short_performance": analysis['long_short'],
                "date_range": f"{common_idx[0]} ~ {common_idx[-1]}",
                "n_symbols": len(common_cols),
                "n_days": len(common_idx)
            }

        except Exception as e:
            return {"success": False, "message": f"分析失败: {e}"}
