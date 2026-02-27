"""
WorkspaceTools - 工作空间管理

统一管理因子、策略、回测结果的存储
"""

import os
import json
import shutil
from datetime import datetime
from typing import Dict, List, Optional, Any

import pandas as pd


class WorkspaceTools:
    """
    工作空间管理器

    目录结构:
        workspace/
        ├── factors/
        │   ├── registry.json
        │   └── {factor_name}/
        │       ├── meta.json
        │       ├── code.py
        │       └── values/
        ├── strategies/
        │   ├── registry.json
        │   └── {strategy_name}/
        └── backtests/
            ├── registry.json
            └── {backtest_id}/
    """

    TYPES = ['factor', 'strategy', 'backtest']

    def __init__(self, workspace_root: str = "./workspace"):
        self.root = workspace_root
        self.workspace_root = workspace_root  # alias for external access
        self._init_workspace()

    def _init_workspace(self):
        """初始化工作空间目录"""
        for item_type in self.TYPES:
            type_dir = os.path.join(self.root, f"{item_type}s")
            os.makedirs(type_dir, exist_ok=True)

            # 初始化 registry
            registry_file = os.path.join(type_dir, "registry.json")
            if not os.path.exists(registry_file):
                self._save_registry(item_type, {
                    "type": f"{item_type}s",
                    "description": f"{item_type}注册表 - Agent通过此文件了解所有可用{item_type}",
                    "updated_at": datetime.now().isoformat(),
                    "items": {}
                })

    # ==================== Registry 操作 ====================

    def _get_registry_path(self, item_type: str) -> str:
        return os.path.join(self.root, f"{item_type}s", "registry.json")

    def _load_registry(self, item_type: str) -> Dict:
        path = self._get_registry_path(item_type)
        if os.path.exists(path):
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {"type": f"{item_type}s", "items": {}}

    def _save_registry(self, item_type: str, registry: Dict):
        registry['updated_at'] = datetime.now().isoformat()
        path = self._get_registry_path(item_type)
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(registry, f, ensure_ascii=False, indent=2)

    # ==================== 通用 CRUD ====================

    def create(
        self,
        item_type: str,
        name: str,
        description: str,
        code: str = None,
        category: str = "default",
        metadata: Dict = None
    ) -> str:
        """
        创建新项目（因子/策略/回测）

        Args:
            item_type: 'factor', 'strategy', 'backtest'
            name: 名称（用作文件夹名）
            description: 描述（用于 Agent 理解）
            code: 代码内容
            category: 分类
            metadata: 额外元信息

        Returns:
            项目路径
        """
        if item_type not in self.TYPES:
            raise ValueError(f"未知类型: {item_type}")

        # 创建目录
        item_dir = os.path.join(self.root, f"{item_type}s", name)
        if os.path.exists(item_dir):
            raise ValueError(f"{item_type} '{name}' 已存在")

        os.makedirs(item_dir, exist_ok=True)
        os.makedirs(os.path.join(item_dir, "values"), exist_ok=True)

        # 创建 meta.json
        meta = {
            "name": name,
            "description": description,
            "category": category,
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
            "status": "created",
            **(metadata or {})
        }
        self._save_meta(item_type, name, meta)

        # 保存代码
        if code:
            code_file = os.path.join(item_dir, "code.py")
            with open(code_file, 'w', encoding='utf-8') as f:
                f.write(code)

        # 更新 registry
        registry = self._load_registry(item_type)
        registry['items'][name] = {
            "name": name,
            "description": description,
            "category": category,
            "status": "created",
            "created_at": meta['created_at'],
            "path": f"./{name}"
        }
        self._save_registry(item_type, registry)

        return item_dir

    def get(self, item_type: str, name: str) -> Optional[Dict]:
        """获取项目信息"""
        registry = self._load_registry(item_type)
        if name not in registry['items']:
            return None

        # 加载完整 meta
        meta = self._load_meta(item_type, name)
        return meta

    def list(self, item_type: str, category: str = None) -> List[Dict]:
        """
        列出所有项目

        返回简要信息，供 Agent 快速浏览
        """
        registry = self._load_registry(item_type)
        items = list(registry['items'].values())

        if category:
            items = [i for i in items if i.get('category') == category]

        return items

    def update(self, item_type: str, name: str, updates: Dict) -> bool:
        """更新项目信息"""
        meta = self._load_meta(item_type, name)
        if meta is None:
            return False

        meta.update(updates)
        meta['updated_at'] = datetime.now().isoformat()
        self._save_meta(item_type, name, meta)

        # 同步更新 registry
        registry = self._load_registry(item_type)
        if name in registry['items']:
            for key in ['description', 'category', 'status']:
                if key in updates:
                    registry['items'][name][key] = updates[key]
            self._save_registry(item_type, registry)

        return True

    def delete(self, item_type: str, name: str) -> bool:
        """删除项目"""
        item_dir = os.path.join(self.root, f"{item_type}s", name)
        if not os.path.exists(item_dir):
            return False

        # 删除目录
        shutil.rmtree(item_dir)

        # 从 registry 移除
        registry = self._load_registry(item_type)
        if name in registry['items']:
            del registry['items'][name]
            self._save_registry(item_type, registry)

        return True

    # ==================== Meta 操作 ====================

    def _get_meta_path(self, item_type: str, name: str) -> str:
        return os.path.join(self.root, f"{item_type}s", name, "meta.json")

    def _load_meta(self, item_type: str, name: str) -> Optional[Dict]:
        path = self._get_meta_path(item_type, name)
        if os.path.exists(path):
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        return None

    def _save_meta(self, item_type: str, name: str, meta: Dict):
        path = self._get_meta_path(item_type, name)
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)

    # ==================== 代码操作 ====================

    def save_code(self, item_type: str, name: str, code: str):
        """保存代码"""
        code_file = os.path.join(self.root, f"{item_type}s", name, "code.py")
        with open(code_file, 'w', encoding='utf-8') as f:
            f.write(code)

    def load_code(self, item_type: str, name: str) -> Optional[str]:
        """加载代码"""
        code_file = os.path.join(self.root, f"{item_type}s", name, "code.py")
        if os.path.exists(code_file):
            with open(code_file, 'r', encoding='utf-8') as f:
                return f.read()
        return None

    # ==================== 值/结果存储 ====================

    def save_values(
        self,
        item_type: str,
        name: str,
        data: pd.DataFrame,
        label: str = None
    ) -> str:
        """
        保存计算结果（因子值/回测结果）

        Args:
            item_type: 类型
            name: 项目名
            data: DataFrame
            label: 标签（如日期范围），默认用当前时间

        Returns:
            保存路径
        """
        if label is None:
            if hasattr(data.index, 'min') and hasattr(data.index, 'max'):
                start = str(data.index.min())[:10].replace('-', '')
                end = str(data.index.max())[:10].replace('-', '')
                label = f"{start}_{end}"
            else:
                label = datetime.now().strftime("%Y%m%d_%H%M%S")

        values_dir = os.path.join(self.root, f"{item_type}s", name, "values")
        os.makedirs(values_dir, exist_ok=True)

        file_path = os.path.join(values_dir, f"{label}.parquet")
        data.to_parquet(file_path)

        # 更新 meta
        meta = self._load_meta(item_type, name)
        if meta:
            if 'values' not in meta:
                meta['values'] = []
            meta['values'].append({
                "label": label,
                "file": f"values/{label}.parquet",
                "shape": list(data.shape),
                "saved_at": datetime.now().isoformat()
            })
            meta['status'] = 'calculated'
            self._save_meta(item_type, name, meta)

            # 同步 registry
            self.update(item_type, name, {'status': 'calculated'})

        return file_path

    def load_values(
        self,
        item_type: str,
        name: str,
        label: str = None
    ) -> Optional[pd.DataFrame]:
        """
        加载计算结果

        Args:
            label: 指定标签，None则加载最新的
        """
        values_dir = os.path.join(self.root, f"{item_type}s", name, "values")
        if not os.path.exists(values_dir):
            return None

        if label:
            file_path = os.path.join(values_dir, f"{label}.parquet")
        else:
            # 找最新的
            files = [f for f in os.listdir(values_dir) if f.endswith('.parquet')]
            if not files:
                return None
            files.sort(reverse=True)
            file_path = os.path.join(values_dir, files[0])

        if os.path.exists(file_path):
            return pd.read_parquet(file_path)
        return None

    def list_values(self, item_type: str, name: str) -> List[Dict]:
        """列出所有已保存的值"""
        meta = self._load_meta(item_type, name)
        if meta and 'values' in meta:
            return meta['values']
        return []

    # ==================== 便捷方法 ====================

    def get_summary(self) -> Dict:
        """获取工作空间摘要（供 Agent 快速了解）"""
        summary = {
            "workspace": self.root,
            "updated_at": datetime.now().isoformat()
        }

        for item_type in self.TYPES:
            items = self.list(item_type)
            summary[f"{item_type}s"] = {
                "count": len(items),
                "items": [{"name": i['name'], "description": i['description']} for i in items]
            }

        return summary

    def search(self, keyword: str) -> List[Dict]:
        """搜索（在名称和描述中查找）"""
        results = []
        keyword = keyword.lower()

        for item_type in self.TYPES:
            for item in self.list(item_type):
                if (keyword in item['name'].lower() or
                    keyword in item.get('description', '').lower()):
                    results.append({**item, "type": item_type})

        return results
