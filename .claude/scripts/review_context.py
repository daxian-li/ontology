"""构建审查上下文：上游文档发现 + 代码自动发现 + 全文读取。

对标 StableQuant 9 份审核报告 —— 每份都读了实际代码文件。
"""

import re
import subprocess
from pathlib import Path

# ── 源码扫描目录 ──────────────────────────────────────

SOURCE_DIRS = ["app", "frontend", "models", "services", "shared", "common", "lib", "src"]
DEPLOY_DIRS = ["deploy", "scripts", ".github"]

# ── 文件大小上限（超过则截断，防止超 200K 上下文） ──

MAX_FILE_BYTES = 200 * 1024  # 200KB per file


def read_file(full_path: Path) -> str:
    """读取文件全文。超过 MAX_FILE_BYTES 的前后各取一半。"""
    if not full_path.exists():
        return f"[文件不存在: {full_path}]"
    try:
        size = full_path.stat().st_size
        if size <= MAX_FILE_BYTES:
            return full_path.read_text(encoding="utf-8")
        # 截断策略：前 100KB + 后 100KB
        with open(full_path, encoding="utf-8") as f:
            first = f.read(100 * 1024)
            f.seek(max(0, size - 100 * 1024))
            last = f.read()
        return f"{first}\n\n... [中间 {size - 200 * 1024} 字节已截断] ...\n\n{last}"
    except Exception as e:
        return f"[读取失败: {full_path}, 错误: {e}]"


def read_file_head(full_path: Path, max_chars: int = 500) -> str:
    """读文件前 N 字符，用于摘要。"""
    if not full_path.exists():
        return ""
    try:
        with open(full_path, encoding="utf-8") as f:
            return f.read(max_chars)
    except Exception:
        return ""


# ── 上游文档发现 ──────────────────────────────────────

UPSTREAM_MAP = {
    0: None,  # 无上游
    1: [("docs/", "整体方案"), ("docs/", "总体规划")],
    2: [("docs/", "需求文档"), ("docs/", "整体方案")],
    3: [("docs/", "架构设计"), ("", "CLAUDE.md")],
    4: [("docs/", "需求文档"), ("docs/", "架构设计"), ("", "任务看板")],
    5: [("", "任务看板"), ("docs/", "架构设计")],
    6: [("", "任务看板"), ("docs/", "需求文档")],
    7: [("docs/", "整体方案"), ("", "CLAUDE.md")],
}


def discover_upstream_docs(step: int, project_root: Path) -> list[Path]:
    """自动发现上游文档。"""
    if step == 0:
        # Step 0 无上游，但需加载项目定位声明和 CLAUDE.md 作为上下文
        upstream = []
        for name in ["项目定位声明.md", "CLAUDE.md"]:
            p = project_root / name
            if p.exists():
                upstream.append(p)
        return upstream

    hints = UPSTREAM_MAP.get(step, [])
    if not hints:
        return []

    found = []
    for dir_hint, name_hint in hints:
        search_dir = project_root / dir_hint if dir_hint else project_root
        if not search_dir.is_dir():
            continue
        for f in sorted(search_dir.iterdir(), reverse=True):
            if f.is_file() and f.suffix == ".md" and name_hint in f.name:
                if f not in found:
                    found.append(f)
                    break

    # 始终加入 CLAUDE.md 和项目定位声明
    for name in ["CLAUDE.md", "项目定位声明.md"]:
        p = project_root / name
        if p.exists() and p not in found:
            found.append(p)

    return found


# ── 代码自动发现 ──────────────────────────────────────

EXCLUDE_DIRS = {
    "node_modules", ".venv", "venv", "__pycache__", ".git",
    ".next", "dist", "build", ".turbo", ".cache", ".claude",
    "memory", "docs",  # 非代码目录
}

EXCLUDE_SUFFIXES = {".jpg", ".png", ".ico", ".woff", ".woff2", ".ttf",
                    ".svg", ".gif", ".pdf", ".zip", ".gz", ".tar"}

CODE_SUFFIXES = {".py", ".ts", ".tsx", ".js", ".jsx", ".yaml", ".yml",
                 ".json", ".sql", ".sh", ".toml", ".cfg", ".ini"}


def _scan_source_dirs(project_root: Path) -> list[Path]:
    """扫描标准源码目录，排除 node_modules / .venv / __pycache__ 等。"""
    files = []
    for d in SOURCE_DIRS:
        full = project_root / d
        if not full.is_dir():
            continue
        for f in full.rglob("*"):
            if not f.is_file():
                continue
            if f.suffix not in CODE_SUFFIXES:
                continue
            if any(excl in f.parts for excl in EXCLUDE_DIRS):
                continue
            files.append(f)
    return files[:200]  # 上限 200 个文件，防止上下文溢出


def _git_diff_files(project_root: Path) -> list[Path]:
    """获取 git diff 变更文件列表。"""
    try:
        result = subprocess.run(
            ["git", "-C", str(project_root), "diff", "--name-only", "HEAD"],
            capture_output=True, text=True,
        )
        if result.returncode != 0:
            return []
        files = []
        for line in result.stdout.strip().split("\n"):
            if not line:
                continue
            p = project_root / line
            if p.exists() and p.is_file():
                files.append(p)
        return files
    except Exception:
        return []


def _extract_paths_from_deliverables(deliverable_paths: list[Path], project_root: Path) -> list[Path]:
    """从交付物中提取引用的文件路径（如 `app/services/xxx.py:42`）。"""
    pattern = re.compile(r'`?((?:app|frontend|src|models|services|shared|common|deploy|scripts)/[\w/.-]+\.(?:py|ts|tsx|js|jsx|yaml|yml|json|sql|sh))')
    found = set()
    for dp in deliverable_paths:
        if not dp.exists():
            continue
        content = dp.read_text(encoding="utf-8")
        for match in pattern.finditer(content):
            p = project_root / match.group(1)
            if p.exists():
                found.add(p)
    return sorted(found)


def discover_code(
    step: int,
    project_root: Path,
    deliverable_paths: list[Path] | None = None,
    explicit_paths: list[Path] | None = None,
) -> list[Path]:
    """根据 Step 自动发现需要注入的代码文件。

    Step 0-3: 全量源码扫描
    Step 4:   从交付物中提取文件路径 + 任务看板中提到的文件
    Step 5-6: git diff 变更文件 + 交付物中引用的文件
    Step 7:   部署目录 + 配置 + git diff
    """
    if explicit_paths:
        return explicit_paths

    deliverable_paths = deliverable_paths or []
    code_files: list[Path] = []

    if step <= 3:
        # 全量源码扫描（理解项目现状）
        code_files = _scan_source_dirs(project_root)
    elif step == 4:
        # 从交付物提取 + 源码扫描
        code_files = _extract_paths_from_deliverables(deliverable_paths, project_root)
        if not code_files:
            code_files = _scan_source_dirs(project_root)
    elif step in (5, 6):
        # git diff 变更文件
        code_files = _git_diff_files(project_root)
        extracted = _extract_paths_from_deliverables(deliverable_paths, project_root)
        for f in extracted:
            if f not in code_files:
                code_files.append(f)
    elif step == 7:
        # 部署目录
        for d in DEPLOY_DIRS:
            full = project_root / d
            if full.is_dir():
                code_files.extend(
                    f for f in full.rglob("*")
                    if f.is_file() and f.suffix not in (".jpg", ".png", ".ico")
                )
        # 也加入 git diff
        code_files.extend(_git_diff_files(project_root))

    # 去重 + 过滤二进制/图片
    seen = set()
    result = []
    for f in code_files:
        if f not in seen and f.suffix not in (".jpg", ".png", ".ico", ".woff", ".woff2", ".ttf"):
            seen.add(f)
            result.append(f)

    return result


# ── 全文组装 ───────────────────────────────────────────

def build_user_prompt(
    step: int,
    checklist_text: str,
    deliverable_paths: list[Path],
    upstream_paths: list[Path],
    code_paths: list[Path],
    project_root: Path,
) -> str:
    """组装完整的 User Prompt：清单 + 交付物 + 上游 + 代码。"""
    parts = []

    # 1. 审查清单
    parts.append(checklist_text)
    parts.append("\n---\n")

    # 2. 交付物全文
    parts.append("## 交付物全文\n")
    for fp in deliverable_paths:
        content = read_file(project_root / fp if not fp.is_absolute() else fp)
        parts.append(f"### 📄 {fp}\n")
        parts.append("```\n")
        parts.append(content)
        parts.append("\n```\n")

    # 3. 上游文档
    if upstream_paths:
        parts.append("---\n")
        parts.append("## 上游参考文档\n")
        for fp in upstream_paths:
            content = read_file(project_root / fp if not fp.is_absolute() else fp)
            parts.append(f"### 📄 {fp}\n")
            parts.append("```\n")
            parts.append(content)
            parts.append("\n```\n")

    # 4. 代码文件
    if code_paths:
        parts.append("---\n")
        parts.append(f"## 相关代码文件（共 {len(code_paths)} 个）\n")
        parts.append("> 以下代码用于交叉验证。你必须逐文件对照：文档中的声明 vs 代码中的实际。\n")
        for fp in code_paths:
            full = project_root / fp if not fp.is_absolute() else fp
            content = read_file(full)

            # 截断过大的文件
            if len(content) > 30000:
                content = content[:15000] + "\n\n... [中间已截断] ...\n\n" + content[-15000:]

            parts.append(f"### 📄 {fp}\n")
            parts.append("```\n")
            parts.append(content)
            parts.append("\n```\n")

    return "\n".join(parts)


def build_project_summary(project_root: Path) -> str:
    """生成项目摘要（300字内）。"""
    claude_md = project_root / "CLAUDE.md"
    positioning = project_root / "项目定位声明.md"

    parts = []

    if claude_md.exists():
        content = claude_md.read_text(encoding="utf-8")
        for line in content.split("\n"):
            if line.strip().startswith("> TYPE="):
                parts.append(f"项目类型：{line.strip().split('=', 1)[1].strip()}")
                break

    if positioning.exists():
        summary = positioning.read_text(encoding="utf-8")[:300]
        parts.append(f"定位摘要：{summary}")

    return "\n".join(parts) if parts else "项目信息未能自动提取。"
