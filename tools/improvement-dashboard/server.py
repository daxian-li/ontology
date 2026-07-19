#!/usr/bin/env python3
"""OOE 改进管理面板 — 独立 HTTP 服务 (port 8765)"""

import json
import os
import re
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse, parse_qs, unquote

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"
COLLECT = ROOT.parent.parent / "docs" / "collect"
DATA_FILE = ROOT / "data.json"


def load_data():
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def match_article_for_source(source):
    """根据 source 字段找到 collect 目录下的原文文件名，找不到返回 None"""
    if not source:
        return None
    clean = source.replace(".md", "").strip()
    for f in COLLECT.iterdir():
        if f.suffix == ".md" and f.name != "inbox.md":
            fname = f.name.replace(".md", "")
            if clean == fname or clean in fname or fname in clean:
                return f.name
    return None


def list_collect_articles(with_sug_counts=False):
    """列出 docs/collect/ 下的采集原文"""
    articles = []
    data = load_data() if with_sug_counts else None
    if COLLECT.exists():
        for f in sorted(COLLECT.iterdir(), key=lambda x: x.name):
            if f.suffix == ".md" and f.name != "inbox.md":
                text = f.read_text(encoding="utf-8")
                title = f.name
                for line in text.split("\n"):
                    line = line.strip()
                    if line.startswith("# ") and not line.startswith("## "):
                        title = line.lstrip("# ").strip()
                        break
                entry = {
                    "filename": f.name,
                    "title": title,
                    "size": len(text),
                }
                if with_sug_counts and data:
                    sugs = find_suggestions_for_article(f.name)
                    entry["suggestion_count"] = len(sugs)
                articles.append(entry)
    return articles


def get_collect_article(filename):
    """读取采集原文全文"""
    p = COLLECT / filename
    real = p.resolve()
    if not str(real).startswith(str(COLLECT.resolve())):
        return None
    if not real.exists() or not real.is_file():
        return None
    text = real.read_text(encoding="utf-8")
    title = filename
    for line in text.split("\n"):
        line = line.strip()
        if line.startswith("# ") and not line.startswith("## "):
            title = line.lstrip("# ").strip()
            break
    return {"filename": filename, "title": title, "content": text, "size": len(text)}


def find_suggestions_for_article(filename):
    """找出某篇文章关联的所有建议"""
    data = load_data()
    sugs = data.get("suggestions", [])
    fname_clean = filename.replace(".md", "")
    result = []
    for s in sugs:
        src = (s.get("source") or "").replace(".md", "")
        if fname_clean == src or fname_clean in src or src in fname_clean:
            result.append(s)
    # 也尝试通过 source→collect 文件名映射
    for s in sugs:
        if s in result:
            continue
        matched_file = match_article_for_source(s.get("source", ""))
        if matched_file and matched_file == filename:
            result.append(s)
    return result


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(STATIC), **kwargs)

    def log_message(self, fmt, *args):
        print(f"[8765] {args[0]}")

    def _json(self, data, code=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", len(body))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, PUT, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        p = urlparse(self.path)
        path = unquote(p.path)

        # ── suggestions ──
        if path == "/api/suggestions":
            data = load_data()
            sugs = data.get("suggestions", [])
            level = parse_qs(p.query).get("level", [None])[0]
            status = parse_qs(p.query).get("status", [None])[0]
            if level:
                sugs = [s for s in sugs if s["level"] == level]
            if status:
                sugs = [s for s in sugs if s["status"] == status]
            self._json({"suggestions": sugs, "total": len(sugs)})
            return

        m = re.match(r"/api/suggestions/(\w+-\d+)", path)
        if m:
            data = load_data()
            sug = next((s for s in data.get("suggestions", []) if s["id"] == m.group(1)), None)
            self._json(sug if sug else {"error": "not found"}, 404 if not sug else 200)
            return

        # ── articles (采集原文列表) ──
        if path == "/api/articles":
            articles = list_collect_articles(with_sug_counts=True)
            self._json({"articles": articles})
            return

        # ── article detail (原文 + 建议) ──
        m = re.match(r"/api/articles/(.+)", path)
        if m:
            filename = m.group(1)
            content = get_collect_article(filename)
            if content:
                content["suggestions"] = find_suggestions_for_article(filename)
                self._json(content)
            else:
                self._json({"error": "not found"}, 404)
            return

        # ── stats ──
        if path == "/api/stats":
            data = load_data()
            sugs = data.get("suggestions", [])
            levels, statuses = {}, {}
            for s in sugs:
                levels[s["level"]] = levels.get(s["level"], 0) + 1
                statuses[s["status"]] = statuses.get(s["status"], 0) + 1
            articles = list_collect_articles(with_sug_counts=True)
            self._json({
                "total_suggestions": len(sugs),
                "total_articles": len(articles),
                "total_signals": len(data.get("signals", [])),
                "by_level": levels,
                "by_status": statuses,
                "collection_history": data.get("collection_history", []),
                "taglines": data.get("taglines", {}),
            })
            return

        # ── export ──
        if path == "/api/export":
            self._json(load_data())
            return

        # ── /collect/ 静态文件服务 ──
        if path.startswith("/collect/"):
            filename = path[len("/collect/"):]
            p_file = COLLECT / filename
            real = p_file.resolve()
            if not str(real).startswith(str(COLLECT.resolve())):
                self.send_error(403); return
            if not real.exists():
                self.send_error(404); return
            body = real.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/markdown; charset=utf-8")
            self.send_header("Content-Length", len(body))
            self.end_headers()
            self.wfile.write(body)
            return

        super().do_GET()

    def do_PUT(self):
        p = urlparse(self.path)
        m = re.match(r"/api/suggestions/(\w+-\d+)", unquote(p.path))
        if m:
            sug_id = m.group(1)
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length)) if length else {}
            data = load_data()
            for s in data.get("suggestions", []):
                if s["id"] == sug_id:
                    for key in ("status", "level", "module"):
                        if key in body:
                            s[key] = body[key]
                    data["meta"]["last_updated"] = "2026-07-18"
                    save_data(data)
                    self._json(s)
                    return
            self._json({"error": "not found"}, 404)
            return
        self._json({"error": "bad request"}, 400)


def main():
    port = int(os.environ.get("PORT", 8765))
    server = HTTPServer(("0.0.0.0", port), Handler)
    print(f"OOE 改进管理面板 → http://localhost:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n关闭服务")
        server.shutdown()


if __name__ == "__main__":
    main()
