"""LLM client - 支持 SiliconFlow / MiniMax"""

import os
import httpx
from .news_analyzer import build_analysis_prompt, SYSTEM_PROMPT


def analyze_news_with_llm(news_items: list, exam_type: str) -> str:
    """使用 LLM 分析新闻的考试相关度。"""

    api_key = os.getenv("SILICONFLOW_API_KEY", "").strip()
    provider = os.getenv("LLM_PROVIDER", "minimax").lower()

    if provider == "siliconflow" and api_key:
        return _call_siliconflow(news_items, exam_type, api_key)
    elif provider == "minimax":
        return _call_minimax(news_items, exam_type)
    else:
        raise ValueError(f"Unknown LLM provider or no API key: {provider}")


def _call_minimax(news_items: list, exam_type: str) -> str:
    """调用 MiniMax API（MiniMax-M2.7 模型）。"""

    api_key = os.getenv("SILICONFLOW_API_KEY", "").strip()
    if not api_key:
        raise ValueError("SILICONFLOW_API_KEY not set")

    model = os.getenv("LLM_MODEL", "MiniMax-M2.7")

    url = "https://api.minimax.chat/v1/text/chatcompletion_v2"

    prompt = build_analysis_prompt(news_items, exam_type)

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "max_tokens": 4000,
        "temperature": 0.3,
    }

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    resp = httpx.post(url, json=payload, headers=headers, timeout=180)
    resp.raise_for_status()
    data = resp.json()

    # 解析 MiniMax 响应格式
    choices = data.get("choices", [])
    if not choices:
        base = data.get("base_resp", {})
        status_msg = base.get("status_msg", "unknown error") if isinstance(base, dict) else "unknown error"
        raise RuntimeError(f"MiniMax API error: {status_msg}")

    msg = choices[0].get("message", {})
    content = msg.get("content", "").strip()

    # MiniMax reasoning 模型有时 content 为空，改用 reasoning_content
    if not content and msg.get("reasoning_content"):
        content = msg["reasoning_content"].strip()

    return content


def _call_siliconflow(news_items: list, exam_type: str, api_key: str) -> str:
    """调用 SiliconFlow API（备选）。"""

    url = "https://api.siliconflow.cn/v1/chat/completions"
    model = os.getenv("LLM_MODEL", "deepseek-ai/DeepSeek-V3")

    prompt = build_analysis_prompt(news_items, exam_type)

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.3,
        "max_tokens": 4000,
    }

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    resp = httpx.post(url, json=payload, headers=headers, timeout=60)
    resp.raise_for_status()
    data = resp.json()

    return data["choices"][0]["message"]["content"]


def generate_digest_with_llm(news_items: list, exam_type: str, date_str: str) -> str:
    """使用 LLM 生成完整 Markdown 日报。"""

    provider = os.getenv("LLM_PROVIDER", "minimax").lower()
    api_key = os.getenv("SILICONFLOW_API_KEY", "").strip()

    user_prompt = f"""请为考{exam_type}考生整理今日时政日报。

要求：
1. 分类清晰（时政/政策/经济/国际等）
2. 每条新闻标注考试相关度（🔴高频考点/🟡了解背景/📌可能出题角度）
3. 提炼考生需要记住的关键点
4. 格式用 Markdown

日期：{date_str}

请返回完整的 Markdown 日报内容。"""

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]

    if provider == "siliconflow" and api_key:
        return _call_siliconflow_raw(messages, api_key)
    else:
        return _call_minimax_raw(messages)


def _call_minimax_raw(messages: list) -> str:
    api_key = os.getenv("SILICONFLOW_API_KEY", "").strip()
    model = os.getenv("LLM_MODEL", "MiniMax-M2.7")

    resp = httpx.post(
        "https://api.minimax.chat/v1/text/chatcompletion_v2",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={"model": model, "messages": messages, "max_tokens": 3000, "temperature": 0.4},
        timeout=60,
    )
    resp.raise_for_status()
    data = resp.json()
    choices = data.get("choices", [])
    if not choices:
        raise RuntimeError(f"MiniMax error: {data.get('base_resp', {}).get('status_msg', 'unknown')}")
    return choices[0]["message"]["content"]


def _call_siliconflow_raw(messages: list, api_key: str) -> str:
    url = "https://api.siliconflow.cn/v1/chat/completions"
    model = os.getenv("LLM_MODEL", "deepseek-ai/DeepSeek-V3")
    resp = httpx.post(
        url,
        json={"model": model, "messages": messages, "temperature": 0.4, "max_tokens": 3000},
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        timeout=60,
    )
    resp.raise_for_status()
    data = resp.json()
    return data["choices"][0]["message"]["content"]
