"""收件箱 & 改进建议解析服务 — 从 Markdown 文件读取结构化数据"""

import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


def _parse_md_table(text: str) -> list[dict]:
    """解析 Markdown 表格，返回 dict 列表"""
    lines = [l.strip() for l in text.strip().split("\n") if l.strip() and "|---" not in l]
    if len(lines) < 2:
        return []

    headers = [h.strip() for h in lines[0].strip("|").split("|")]
    rows = []
    for line in lines[1:]:
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) == len(headers):
            rows.append(dict(zip(headers, cells)))
    return rows


def _extract_link(cell: str) -> tuple[str, str]:
    """从 markdown 链接提取 [文本](url) → (文本, url)"""
    m = re.match(r"\[([^\]]+)\]\(([^)]+)\)", cell)
    if m:
        return m.group(1), m.group(2)
    return cell, ""


def get_inbox() -> dict:
    """解析采集收件箱"""
    inbox_path = PROJECT_ROOT / "docs" / "collect" / "inbox.md"
    if not inbox_path.exists():
        return {"articles": [], "stats": {"total": 0, "analyzed": 0}}

    text = inbox_path.read_text(encoding="utf-8")

    # 提取表格
    table_match = re.search(r"\| # \| 标题.*?\n((?:\|.*\n)+)", text)
    articles = []
    if table_match:
        rows = _parse_md_table(table_match.group(0))
        for row in rows:
            title, file_path = _extract_link(row.get("标题", ""))
            articles.append({
                "id": int(row.get("#", 0)),
                "title": title,
                "file": file_path,
                "author": row.get("作者", ""),
                "date": row.get("日期", ""),
                "type": row.get("类型", ""),
                "status": row.get("状态", ""),
            })

    return {
        "articles": articles,
        "stats": {
            "total": len(articles),
            "analyzed": sum(1 for a in articles if "已分析" in a["status"] or "已归档" in a["status"]),
        },
    }


def get_improvements() -> dict:
    """解析改进建议索引"""
    idx_path = PROJECT_ROOT / "docs" / "improvements" / "INDEX.md"
    if not idx_path.exists():
        return {"suggestions": [], "stats": {}}

    text = idx_path.read_text(encoding="utf-8")

    # 按 ## 统计 分割
    stats_section = re.search(r"## 统计\n\n((?:\|.*\n)+)", text)
    stats = {}
    if stats_section:
        for row in _parse_md_table(stats_section.group(0)):
            stats[row.get("级别", row.get("标记", ""))] = row

    # 提取建议列表表格
    table_match = re.search(r"\| ID \| 建议 \| 描述 \| 级别 \| 来源文章.*?\n((?:\|.*\n)+)", text)
    suggestions = []
    if table_match:
        for row in _parse_md_table(table_match.group(0)):
            source_title, _ = _extract_link(row.get("来源文章", ""))
            suggestions.append({
                "id": row.get("ID", ""),
                "title": row.get("建议", ""),
                "description": row.get("描述", ""),
                "level": row.get("级别", ""),
                "source": source_title,
                "source_file": row.get("来源文章", ""),
                "module": row.get("影响模块", ""),
                "status": row.get("状态", ""),
                "date": row.get("提出日期", ""),
                "version": row.get("采纳版本", ""),
            })

    return {"suggestions": suggestions, "stats": stats}


def get_article_content(filename: str) -> dict:
    """读取单篇文章全文（Markdown 渲染为 HTML 或返回原文）"""
    article_path = PROJECT_ROOT / "docs" / "collect" / filename

    # 安全检查：防止路径遍历
    real = article_path.resolve()
    collect_dir = (PROJECT_ROOT / "docs" / "collect").resolve()
    if not str(real).startswith(str(collect_dir)):
        return {"error": "非法文件路径", "content": "", "title": ""}

    if not real.exists() or not real.is_file():
        return {"error": "文件不存在", "content": "", "title": filename}

    text = real.read_text(encoding="utf-8")

    # 提取标题（第一个 # 开头的行）
    title = filename
    for line in text.split("\n"):
        line = line.strip()
        if line.startswith("# ") and not line.startswith("## "):
            title = line.lstrip("# ").strip()
            break

    return {
        "filename": filename,
        "title": title,
        "content": text,
        "size": len(text),
    }


def get_taglines() -> dict:
    """解析营销金句库"""
    tl_path = PROJECT_ROOT / "docs" / "improvements" / "marketing" / "taglines.md"
    if not tl_path.exists():
        return {"taglines": [], "stats": {}}

    text = tl_path.read_text(encoding="utf-8")

    taglines = []
    # 按日期和来源分组
    current_date = ""
    current_source = ""
    in_table = False

    for line in text.split("\n"):
        line = line.strip()

        # 日期标题
        dm = re.match(r"## (\d{4}-\d{2}-\d{2})", line)
        if dm:
            current_date = dm.group(1)
            continue

        # 来源标题
        sm = re.match(r"### 来源：\[(.+)\]", line)
        if sm:
            current_source = sm.group(1).rstrip(")")
            continue

        # 表格行
        if line.startswith("|") and ("|" in line[1:]) and "|---" not in line:
            cells = [c.strip() for c in line.strip("|").split("|")]
            if len(cells) >= 4:
                # 跳过表头
                if cells[0] == "#":
                    continue
                try:
                    num = int(cells[0])
                    taglines.append({
                        "id": num,
                        "quote": cells[1],
                        "type": cells[2],
                        "scene": cells[3],
                        "date": current_date,
                        "source": current_source,
                    })
                except ValueError:
                    pass

    return {"taglines": taglines, "total": len(taglines)}
