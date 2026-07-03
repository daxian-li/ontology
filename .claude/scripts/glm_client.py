"""审查 API 客户端 — Anthropic 兼容协议，零外部依赖（仅标准库）。

当前配置：千问 3.7 Max（阿里云百炼 Token Plan，Anthropic 兼容端点）
"""

import json
import subprocess
import urllib.request
import urllib.error

MODEL = "qwen3.7-max"
BASE_URL = "https://token-plan.cn-beijing.maas.aliyuncs.com/apps/anthropic/v1/messages"


def _get_api_key() -> str:
    result = subprocess.run(
        ["security", "find-generic-password", "-s", "dashscope-api-key", "-w"],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(
            "DashScope API Key 不在 Keychain 中，请先存入：\n"
            "  security add-generic-password -s 'dashscope-api-key' -a '$USER' -w\n"
            "申请地址：https://bailian.console.aliyun.com/"
        )
    return result.stdout.strip()


def review(system_prompt: str, user_prompt: str, temperature: float = 0.1) -> dict:
    """发送审查请求给审查模型（Anthropic Messages API），返回审查报告全文。"""
    api_key = _get_api_key()

    body = {
        "model": MODEL,
        "max_tokens": 16384,
        "temperature": temperature,
        "system": system_prompt,
        "messages": [
            {"role": "user", "content": user_prompt},
        ],
    }

    req = urllib.request.Request(
        BASE_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        error_body = e.read().decode("utf-8") if e.fp else ""
        raise RuntimeError(
            f"千问 API 返回错误 (HTTP {e.code}): {error_body}"
        ) from e
    except urllib.error.URLError as e:
        raise RuntimeError(f"无法连接到千问 API: {e.reason}") from e

    content_blocks = data.get("content", [])
    text = "".join(
        block.get("text", "") for block in content_blocks if block.get("type") == "text"
    )

    usage = data.get("usage", {})
    return {
        "content": text,
        "model": data.get("model", MODEL),
        "usage": {
            "prompt_tokens": usage.get("input_tokens", 0),
            "completion_tokens": usage.get("output_tokens", 0),
        },
    }


def test_connection() -> dict:
    """测试千问 API 连通性。"""
    api_key = _get_api_key()

    body = {
        "model": MODEL,
        "max_tokens": 10,
        "messages": [
            {"role": "user", "content": "回复 OK"},
        ],
    }

    req = urllib.request.Request(
        BASE_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        error_body = e.read().decode("utf-8") if e.fp else ""
        return {"ok": False, "error": f"HTTP {e.code}: {error_body}"}
    except urllib.error.URLError as e:
        return {"ok": False, "error": f"连接失败: {e.reason}"}

    content = data.get("content", [])
    reply = content[0].get("text", "") if content else ""

    return {
        "ok": True,
        "model": data.get("model", MODEL),
        "reply": reply,
    }
