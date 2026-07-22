"""LLM 客户端 — 统一封装 Kimi + DeepSeek + Qwen3 调用

三种 LLM 均兼容 OpenAI SDK，通过 base_url 切换。
"""

import json
import logging
from openai import OpenAI
from app.config import settings
from app.common.error_codes import llm_timeout, llm_parse_error, llm_unavailable

logger = logging.getLogger(__name__)

ProviderConfig = tuple[str, str, str]  # (name, api_key, base_url, model)


def _get_providers() -> list[tuple[str, OpenAI, str]]:
    """获取所有可用 LLM 提供方"""
    providers: list[tuple[str, OpenAI, str]] = []

    configs: list[tuple[str, str, str, str]] = [
        ("kimi", settings.KIMI_API_KEY, settings.KIMI_BASE_URL, settings.KIMI_MODEL),
        ("deepseek", settings.DEEPSEEK_API_KEY, settings.DEEPSEEK_BASE_URL, settings.DEEPSEEK_MODEL),
        ("qwen", settings.QWEN_API_KEY, settings.QWEN_BASE_URL, settings.QWEN_MODEL),
    ]

    for name, key, url, model in configs:
        if key:
            client = OpenAI(api_key=key, base_url=url, timeout=settings.LLM_TIMEOUT)
            providers.append((name, client, model))

    return providers


def _format_schema_hint(schema: dict) -> str:
    """将 JSON Schema 转为 LLM 友好的格式约束提示"""
    lines = ["\n\n【输出格式要求 — 必须严格遵守】"]

    if "properties" in schema:
        for key, prop in schema["properties"].items():
            ptype = prop.get("type", "any")
            required = key in schema.get("required", [])
            req_mark = "（必填）" if required else ""
            lines.append(f"\n## {key}{req_mark}")
            lines.append(f"类型: {ptype}")

            if ptype == "array" and "items" in prop:
                item_props = prop["items"].get("properties", {})
                item_required = prop["items"].get("required", [])
                if item_props:
                    lines.append("每个元素必须包含以下字段:")
                    for fname, fprop in item_props.items():
                        ftype = fprop.get("type", "any")
                        enum_hint = ""
                        if "enum" in fprop:
                            enum_hint = f"，可选值: {', '.join(fprop['enum'])}"
                        f_req = "（必填）" if fname in item_required else ""
                        lines.append(f"  - {fname}: {ftype}{f_req}{enum_hint}")
                    # 添加具体示例
                    lines.append("示例元素:")
                    example = {}
                    for fname in item_required:
                        fprop = item_props[fname]
                        if "enum" in fprop and fprop["enum"]:
                            example[fname] = fprop["enum"][0]
                        else:
                            example[fname] = f"..."
                    lines.append(f"  {json.dumps(example, ensure_ascii=False)}")

    lines.append("\n请直接输出合法的JSON对象，不要包裹在```json代码块中。")
    return "\n".join(lines)


def _build_messages(
    system_prompt: str, user_prompt: str, few_shots: list[dict] | None = None
) -> list[dict]:
    messages = [{"role": "system", "content": system_prompt}]
    if few_shots:
        for shot in few_shots:
            messages.append({"role": "user", "content": shot.get("input", "")})
            messages.append({"role": "assistant", "content": json.dumps(shot.get("output", {}), ensure_ascii=False)})
    messages.append({"role": "user", "content": user_prompt})
    return messages


def call_llm(
    system_prompt: str,
    user_prompt: str,
    response_format: dict | None = None,
    few_shots: list[dict] | None = None,
    model: str | None = None,
    provider: str | None = None,  # "kimi" | "deepseek" | "qwen" | None(primary)
) -> dict | str:
    """调用单个 LLM

    Args:
        system_prompt: 系统提示
        user_prompt: 用户提示
        response_format: JSON Schema（可选，传入则要求结构化输出）
        few_shots: few-shot 示例列表 [{"input": "...", "output": {...}}]
        model: 覆盖默认模型
        provider: 指定提供方，None 则使用主模型 (kimi)

    Returns:
        dict: 如果传了 response_format，返回解析后的 JSON
        str: 否则返回原始文本
    """
    providers = _get_providers()
    if not providers:
        raise llm_unavailable()

    # 选择提供方
    if provider:
        matches = [(n, c, m) for n, c, m in providers if n == provider]
        if not matches:
            raise llm_unavailable()
        name, client, model_name = matches[0]
    else:
        name, client, model_name = providers[0]  # 主模型

    model_name = model or model_name
    messages = _build_messages(system_prompt, user_prompt, few_shots)

    try:
        if response_format:
            # Kimi/DeepSeek 不支持 json_schema，用 json_object + 显式格式约束注入 prompt
            schema_desc = _format_schema_hint(response_format)
            messages = [dict(m) for m in messages]
            messages[-1]["content"] += schema_desc
            response = client.chat.completions.create(
                model=model_name,
                messages=messages,
                temperature=settings.LLM_TEMPERATURE,
                response_format={"type": "json_object"},
                timeout=settings.LLM_TIMEOUT,
            )
        else:
            response = client.chat.completions.create(
                model=model_name,
                messages=messages,
                temperature=settings.LLM_TEMPERATURE,
                timeout=settings.LLM_TIMEOUT,
            )

        content = response.choices[0].message.content or ""
        logger.info("LLM call success: provider=%s model=%s tokens=%s", name, model_name, response.usage)

        if response_format:
            try:
                return json.loads(content)
            except json.JSONDecodeError:
                logger.warning("LLM JSON parse failed: provider=%s content=%s", name, content[:200])
                raise llm_parse_error(name)
        return content

    except Exception as e:
        if "timeout" in str(e).lower() or "timed out" in str(e).lower():
            raise llm_timeout(name)
        # 尝试下一个提供方
        remaining = [(n, c, m) for n, c, m in providers if n != name]
        if remaining:
            name, client, model_name = remaining[0]
            logger.warning("LLM fallback: from=%s to=%s", provider or "primary", name)
            try:
                if response_format:
                    response = client.chat.completions.create(
                        model=model_name,
                        messages=messages,
                        temperature=settings.LLM_TEMPERATURE,
                        response_format={"type": "json_object"},
                        timeout=settings.LLM_TIMEOUT,
                    )
                else:
                    response = client.chat.completions.create(
                        model=model_name,
                        messages=messages,
                        temperature=settings.LLM_TEMPERATURE,
                        timeout=settings.LLM_TIMEOUT,
                    )
                content = response.choices[0].message.content or ""
                if response_format:
                    try:
                        return json.loads(content)
                    except json.JSONDecodeError:
                        logger.warning("LLM fallback JSON parse failed: provider=%s", name)
                return content
            except Exception:
                pass
        raise


def call_dual_model(
    system_prompt: str,
    user_prompt: str,
    response_format: dict,
    few_shots: list[dict] | None = None,
) -> dict:
    """双模型调用 (REQ-C2a)

    同时调用 Kimi + DeepSeek，返回两个模型的原始结果供仲裁。

    Returns:
        {
            "kimi": { ... },
            "deepseek": { ... },
        }
    """
    results: dict = {}

    for provider in ["kimi", "deepseek"]:
        try:
            results[provider] = call_llm(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                response_format=response_format,
                few_shots=few_shots,
                provider=provider,
            )
        except Exception as e:
            logger.error("Dual model call failed: provider=%s error=%s", provider, str(e))
            results[provider] = {"_error": str(e)}

    return results
