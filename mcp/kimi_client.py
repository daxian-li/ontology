"""Kimi API 客户端 — 从 macOS Keychain 读取 API Key，提供审查接口。"""

import subprocess
from openai import AsyncOpenAI

MODEL = "moonshot-v1-32k"
BASE_URL = "https://api.moonshot.cn/v1"


def _get_api_key() -> str:
    result = subprocess.run(
        ["security", "find-generic-password", "-s", "kimi-api-key", "-w"],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(
            "Kimi API Key 不在 Keychain 中，请先存入：\n"
            "security add-generic-password -s 'kimi-api-key' -a 'mcp-review' -w"
        )
    return result.stdout.strip()


_client: AsyncOpenAI | None = None


def get_client() -> AsyncOpenAI:
    global _client
    if _client is None:
        _client = AsyncOpenAI(api_key=_get_api_key(), base_url=BASE_URL)
    return _client


async def review(system_prompt: str, user_prompt: str) -> str:
    client = get_client()
    response = await client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.1,
        max_tokens=8192,
    )
    return response.choices[0].message.content or ""
