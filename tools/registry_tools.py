"""
RegistryTools - 注册表管理工具
"""

import json
import os
from datetime import datetime
from typing import Any, Dict, List, Optional


class RegistryTools:
    """
    通用注册表管理

    注册表结构:
    {
        "metadata": {
            "created_at": "...",
            "updated_at": "...",
            "version": "1.0"
        },
        "items": {
            "item_id": {
                "id": "item_id",
                "name": "...",
                "description": "...",
                ...
            }
        }
    }
    """

    def load(
        self,
        file_path: str,
        default: dict = None
    ) -> dict:
        """
        加载注册表

        Args:
            file_path: JSON 文件路径
            default: 文件不存在时的默认值

        Returns:
            注册表字典
        """
        if os.path.exists(file_path):
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                pass

        return default or self._create_empty()

    def save(
        self,
        registry: dict,
        file_path: str
    ) -> None:
        """
        保存注册表

        Args:
            registry: 注册表字典
            file_path: JSON 文件路径
        """
        # 确保目录存在
        os.makedirs(os.path.dirname(file_path), exist_ok=True)

        # 更新时间戳
        if 'metadata' not in registry:
            registry['metadata'] = {}
        registry['metadata']['updated_at'] = datetime.now().isoformat()

        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(registry, f, ensure_ascii=False, indent=2)

    def _create_empty(self) -> dict:
        """创建空注册表"""
        return {
            "metadata": {
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat(),
                "version": "1.0"
            },
            "items": {}
        }

    def get_items(self, registry: dict, items_key: str = 'items') -> dict:
        """获取所有项目"""
        return registry.get(items_key, {})

    def find(
        self,
        registry: dict,
        id_or_name: str,
        items_key: str = 'items',
        name_field: str = 'name'
    ) -> Optional[dict]:
        """
        按 ID 或名称查找项目

        Args:
            registry: 注册表
            id_or_name: ID 或名称
            items_key: 项目字典的键名
            name_field: 名称字段名

        Returns:
            找到的项目或 None
        """
        items = registry.get(items_key, {})

        # 按 ID 精确匹配
        if id_or_name in items:
            return items[id_or_name]

        # 按名称匹配
        for item_id, item in items.items():
            if item.get(name_field) == id_or_name:
                return item

        # 模糊匹配 (名称包含)
        id_or_name_lower = id_or_name.lower()
        for item_id, item in items.items():
            name = item.get(name_field, '')
            if name and id_or_name_lower in name.lower():
                return item

        return None

    def exists(
        self,
        registry: dict,
        id_or_name: str,
        items_key: str = 'items',
        name_field: str = 'name'
    ) -> bool:
        """检查项目是否存在"""
        return self.find(registry, id_or_name, items_key, name_field) is not None

    def register(
        self,
        registry: dict,
        item_id: str,
        item_data: dict,
        items_key: str = 'items'
    ) -> None:
        """
        注册新项目

        Args:
            registry: 注册表
            item_id: 项目 ID
            item_data: 项目数据
            items_key: 项目字典的键名
        """
        if items_key not in registry:
            registry[items_key] = {}

        # 确保 ID 在数据中
        item_data['id'] = item_id

        # 添加时间戳
        if 'created_at' not in item_data:
            item_data['created_at'] = datetime.now().isoformat()

        registry[items_key][item_id] = item_data

    def update(
        self,
        registry: dict,
        item_id: str,
        updates: dict,
        items_key: str = 'items'
    ) -> bool:
        """
        更新项目

        Args:
            registry: 注册表
            item_id: 项目 ID
            updates: 要更新的字段
            items_key: 项目字典的键名

        Returns:
            是否更新成功
        """
        items = registry.get(items_key, {})

        if item_id not in items:
            return False

        items[item_id].update(updates)
        items[item_id]['updated_at'] = datetime.now().isoformat()

        return True

    def delete(
        self,
        registry: dict,
        item_id: str,
        items_key: str = 'items'
    ) -> bool:
        """
        删除项目

        Args:
            registry: 注册表
            item_id: 项目 ID
            items_key: 项目字典的键名

        Returns:
            是否删除成功
        """
        items = registry.get(items_key, {})

        if item_id in items:
            del items[item_id]
            return True

        return False

    def list_items(
        self,
        registry: dict,
        items_key: str = 'items',
        filter_fn: callable = None,
        sort_by: str = None,
        reverse: bool = False
    ) -> List[dict]:
        """
        列出项目

        Args:
            registry: 注册表
            items_key: 项目字典的键名
            filter_fn: 过滤函数 (item) -> bool
            sort_by: 排序字段
            reverse: 是否逆序

        Returns:
            项目列表
        """
        items = list(registry.get(items_key, {}).values())

        # 过滤
        if filter_fn:
            items = [item for item in items if filter_fn(item)]

        # 排序
        if sort_by:
            items = sorted(
                items,
                key=lambda x: x.get(sort_by, ''),
                reverse=reverse
            )

        return items

    def count(
        self,
        registry: dict,
        items_key: str = 'items'
    ) -> int:
        """统计项目数量"""
        return len(registry.get(items_key, {}))

    def search(
        self,
        registry: dict,
        query: str,
        fields: List[str] = None,
        items_key: str = 'items'
    ) -> List[dict]:
        """
        搜索项目

        Args:
            registry: 注册表
            query: 搜索词
            fields: 要搜索的字段，默认 ['name', 'description']
            items_key: 项目字典的键名

        Returns:
            匹配的项目列表
        """
        fields = fields or ['name', 'description']
        query_lower = query.lower()

        results = []
        for item in registry.get(items_key, {}).values():
            for field in fields:
                value = item.get(field, '')
                if value and query_lower in str(value).lower():
                    results.append(item)
                    break

        return results

    def get_by_status(
        self,
        registry: dict,
        status: str,
        items_key: str = 'items',
        status_field: str = 'status'
    ) -> List[dict]:
        """按状态筛选项目"""
        return self.list_items(
            registry,
            items_key,
            filter_fn=lambda x: x.get(status_field) == status
        )

    def set_status(
        self,
        registry: dict,
        item_id: str,
        status: str,
        items_key: str = 'items',
        status_field: str = 'status'
    ) -> bool:
        """设置项目状态"""
        return self.update(registry, item_id, {status_field: status}, items_key)

    def add_tag(
        self,
        registry: dict,
        item_id: str,
        tag: str,
        items_key: str = 'items',
        tags_field: str = 'tags'
    ) -> bool:
        """添加标签"""
        items = registry.get(items_key, {})

        if item_id not in items:
            return False

        if tags_field not in items[item_id]:
            items[item_id][tags_field] = []

        if tag not in items[item_id][tags_field]:
            items[item_id][tags_field].append(tag)

        return True

    def remove_tag(
        self,
        registry: dict,
        item_id: str,
        tag: str,
        items_key: str = 'items',
        tags_field: str = 'tags'
    ) -> bool:
        """移除标签"""
        items = registry.get(items_key, {})

        if item_id not in items:
            return False

        tags = items[item_id].get(tags_field, [])
        if tag in tags:
            tags.remove(tag)
            return True

        return False

    def get_by_tag(
        self,
        registry: dict,
        tag: str,
        items_key: str = 'items',
        tags_field: str = 'tags'
    ) -> List[dict]:
        """按标签筛选项目"""
        return self.list_items(
            registry,
            items_key,
            filter_fn=lambda x: tag in x.get(tags_field, [])
        )

    def export(
        self,
        registry: dict,
        file_path: str,
        format: str = 'json'
    ) -> None:
        """
        导出注册表

        Args:
            registry: 注册表
            file_path: 输出文件路径
            format: 'json' 或 'csv'
        """
        if format == 'json':
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(registry, f, ensure_ascii=False, indent=2)

        elif format == 'csv':
            import csv
            items = self.list_items(registry)
            if items:
                keys = items[0].keys()
                with open(file_path, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.DictWriter(f, fieldnames=keys)
                    writer.writeheader()
                    writer.writerows(items)

    def merge(
        self,
        registry1: dict,
        registry2: dict,
        items_key: str = 'items',
        conflict: str = 'keep_first'
    ) -> dict:
        """
        合并两个注册表

        Args:
            registry1: 第一个注册表
            registry2: 第二个注册表
            items_key: 项目字典的键名
            conflict: 冲突处理方式 ('keep_first', 'keep_second', 'error')

        Returns:
            合并后的注册表
        """
        result = self._create_empty()
        result[items_key] = {}

        # 添加第一个注册表的项目
        for item_id, item in registry1.get(items_key, {}).items():
            result[items_key][item_id] = item.copy()

        # 添加第二个注册表的项目
        for item_id, item in registry2.get(items_key, {}).items():
            if item_id in result[items_key]:
                if conflict == 'keep_first':
                    continue
                elif conflict == 'keep_second':
                    result[items_key][item_id] = item.copy()
                elif conflict == 'error':
                    raise ValueError(f"冲突: {item_id} 在两个注册表中都存在")
            else:
                result[items_key][item_id] = item.copy()

        return result
