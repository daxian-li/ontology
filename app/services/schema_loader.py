"""YAML Schema 加载器 — 加载 TBox 实体类型和关系类型定义

启动时由 lifespan 调用。校验规则见 REQ-B4。
扩展治理规则（整体方案 §4.2.4）：
  1. 命名空间约束 — 实体类型名在 TBox 内唯一
  2. 词汇冲突检测 — 相同标签不同定义 → 告警
  3. 继承链约束 — is_a 无环检测
  4. 元数据完整性 — name/label/definition/domain/range 必填
  5. 先对齐后扩展 — 新增类型须引用已有类型
"""

import logging
from pathlib import Path
import yaml

logger = logging.getLogger(__name__)


class SchemaLoader:
    """TBox Schema 加载与校验"""

    def __init__(self, schema_dir: str):
        self.schema_dir = Path(schema_dir)
        self.entity_types: dict = {}
        self.relation_types: dict = {}
        self._warnings: list[str] = []

    def load(self):
        """加载所有 Schema 文件"""
        self._load_entity_types()
        self._load_relation_types()
        self._validate()
        self._validate_governance()

    # ── 基础加载 ──

    def _load_entity_types(self):
        entity_file = self.schema_dir / "tbox_entity_types.yaml"
        if entity_file.exists():
            with open(entity_file) as f:
                data = yaml.safe_load(f) or {}
            self.entity_types = data.get("entity_types", {})
            logger.info("加载实体类型: %d 种", len(self.entity_types))
        else:
            logger.warning("实体类型 Schema 文件不存在: %s", entity_file)
            self.entity_types = {}

    def _load_relation_types(self):
        relation_file = self.schema_dir / "tbox_relation_types.yaml"
        if relation_file.exists():
            with open(relation_file) as f:
                data = yaml.safe_load(f) or {}
            self.relation_types = data.get("relation_types", {})
            logger.info("加载关系类型: %d 种", len(self.relation_types))
        else:
            logger.warning("关系类型 Schema 文件不存在: %s", relation_file)
            self.relation_types = {}

    def _validate(self):
        """基础启动校验"""
        errors: list[str] = []

        for name, defn in self.entity_types.items():
            if not defn.get("name"):
                errors.append(f"实体类型 {name}: 缺少 name")
            if not defn.get("label"):
                errors.append(f"实体类型 {name}: 缺少 label")
            if not defn.get("definition"):
                errors.append(f"实体类型 {name}: 缺少 definition")

        for name, defn in self.relation_types.items():
            if not defn.get("name"):
                errors.append(f"关系类型 {name}: 缺少 name")

        if errors:
            for e in errors:
                logger.error("Schema 校验失败: %s", e)
            raise ValueError(f"Schema 校验失败 ({len(errors)} 项)")

    # ── 扩展治理规则 §4.2.4 ──

    def _validate_governance(self):
        """执行 5 条扩展治理规则"""
        errors: list[str] = []

        # 规则1: 命名空间约束 — 实体类型名唯一
        names_seen: dict[str, str] = {}
        for name, defn in self.entity_types.items():
            if name in names_seen:
                errors.append(
                    f"[R1 命名空间] 类型名 '{name}' 重复定义 "
                    f"(首次: {names_seen[name]})"
                )
            else:
                names_seen[name] = defn.get("label", name)

        # 规则2: 词汇冲突检测 — 相同 label 指向不同 definition
        labels: dict[str, list[tuple[str, str]]] = {}
        for name, defn in self.entity_types.items():
            label = defn.get("label", name)
            if label not in labels:
                labels[label] = []
            labels[label].append((name, defn.get("definition", "")))

        for label, entries in labels.items():
            if len(entries) > 1:
                definitions = [e[1] for e in entries]
                if len(set(d[:50] for d in definitions)) > 1:  # 定义前50字符不同
                    errors.append(
                        f"[R2 词汇冲突] label '{label}' 有 {len(entries)} 个不同定义: "
                        f"{[e[0] for e in entries]}"
                    )

        # 规则3: 继承链约束 — entity_types 的 parent 字段无环
        edges: list[tuple[str, str]] = []
        for name, defn in self.entity_types.items():
            parent = defn.get("parent")
            if parent and parent != name:
                edges.append((name, parent))
        if self._has_cycle(edges):
            errors.append("[R3 继承链] entity_types 的 parent 引用中检测到循环")

        # 规则4: 元数据完整性 — domain/range/description
        for name, defn in self.relation_types.items():
            for field in ["label", "description", "domain", "range"]:
                if not defn.get(field):
                    errors.append(f"[R4 元数据] 关系类型 '{name}' 缺少 {field}")

        # 规则5: 先对齐后扩展 — relation domain/range 引用检查（仅警告，MVP 阶段不阻断）
        known_types = set(self.entity_types.keys())
        if known_types:  # 有实体类型定义时才检查
            for name, defn in self.relation_types.items():
                domain = defn.get("domain", [])
                range_ = defn.get("range", [])
                for d in domain:
                    if d not in known_types:
                        self._warnings.append(
                            f"[R5 先对齐] 关系 '{name}' 的 domain '{d}' 不是已注册的实体类型（MVP 阶段容忍外部引用）"
                        )
                for r in range_:
                    if r not in known_types:
                        self._warnings.append(
                            f"[R5 先对齐] 关系 '{name}' 的 range '{r}' 不是已注册的实体类型（MVP 阶段容忍外部引用）"
                        )

        # 报告：仅 R1-R4 级别的错误会阻断，R5 仅警告
        if self._warnings:
            for w in self._warnings:
                logger.warning("Schema 治理警告: %s", w)
        logger.info("治理校验完成: %d 错误, %d 警告", len(errors), len(self._warnings))

        if errors:
            for e in errors:
                logger.error("治理规则违反: %s", e)
            raise ValueError(f"Schema 治理规则违反 ({len(errors)} 项)")

    @staticmethod
    def _has_cycle(edges: list[tuple[str, str]]) -> bool:
        """检测有向图中的环（DFS 三色标记）"""
        graph: dict[str, list[str]] = {}
        for src, tgt in edges:
            graph.setdefault(src, []).append(tgt)

        WHITE, GRAY, BLACK = 0, 1, 2
        color: dict[str, int] = {}

        def dfs(node: str) -> bool:
            color[node] = GRAY
            for neighbor in graph.get(node, []):
                if color.get(neighbor, WHITE) == GRAY:
                    return True
                if color.get(neighbor, WHITE) == WHITE and dfs(neighbor):
                    return True
            color[node] = BLACK
            return False

        for node in graph:
            if color.get(node, WHITE) == WHITE:
                if dfs(node):
                    return True
        return False
