#!/usr/bin/env python3
"""冒烟测试 — OOE 部署后核心链路快速验证。

用法: python deploy/smoke_test.py [--base-url http://localhost:8070]
exit code 0 = 全部通过，非 0 = 阻断部署
"""

import sys
import json
import urllib.request
import urllib.error
import urllib.parse

BASE_URL = "http://localhost:8070"

SMOKE_CASES = [
    # 1. API 健康检查
    ("健康检查", "GET", "/health", None, None, 200, None),

    # 2. 企业列表查询
    ("企业列表", "GET", "/api/enterprises", None, None, 200, None),

    # 3. 知识检索
    ("知识检索", "GET", "/api/knowledge/search", {"q": "进项税", "top_k": "5"}, None, 200, None),

    # 4. 核心业务 — 决策问询
    ("决策问询", "POST", "/api/ask", {"question": "一般纳税人购买的办公用品专票能抵扣进项税吗"}, None, 200, None),
]


def request(method, path, query_params, body):
    url = f"{BASE_URL}{path}"
    if query_params:
        url = url + "?" + urllib.parse.urlencode(query_params)
    data = None
    if body:
        if method == "POST":
            data = urllib.parse.urlencode(body).encode()
        else:
            data = json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, method=method)
    if body and method == "POST":
        req.add_header("Content-Type", "application/x-www-form-urlencoded")
    else:
        req.add_header("Content-Type", "application/json")
    try:
        resp = urllib.request.urlopen(req, timeout=15)
        return resp.status, resp.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()
    except urllib.error.URLError as e:
        return None, str(e.reason)


def main():
    global BASE_URL
    args = sys.argv[1:]
    if len(args) >= 2 and args[0] == "--base-url":
        BASE_URL = args[1]

    print(f"OOE 冒烟测试 — {BASE_URL}")
    print("=" * 50)

    passed = 0
    failed = 0

    for name, method, path, query_params, body, expected_status, _validator in SMOKE_CASES:
        try:
            status, body_str = request(method, path, query_params, body)
            if status == expected_status:
                print(f"  ✅ {name} — {method} {path} → {status}")
                passed += 1
            else:
                print(f"  ❌ {name} — {method} {path} → {status} (expected {expected_status})")
                if body_str:
                    print(f"     body: {body_str[:200]}")
                failed += 1
        except Exception as e:
            print(f"  ❌ {name} — {method} {path} → ERROR: {e}")
            failed += 1

    print("=" * 50)
    print(f"结果: {passed} passed, {failed} failed")

    if failed > 0:
        print("冒烟测试未通过 — 阻断部署")
        sys.exit(1)
    else:
        print("冒烟测试通过")
        sys.exit(0)


if __name__ == "__main__":
    main()
