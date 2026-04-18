"""流式生成日报 - Server-Sent Events"""
import json
import subprocess
from datetime import datetime
from typing import AsyncGenerator, Any

import feedparser
from fastapi import APIRouter
from fastapi.responses import StreamingResponse

router = APIRouter()


RSS_FEEDS = [
    ("中新网-时政", "https://www.chinanews.com.cn/rss/china.xml"),
    ("中新网-即时", "https://www.chinanews.com.cn/rss/scroll-news.xml"),
    ("中新网-独家", "https://www.chinanews.com.cn/rss/dxw.xml"),
    ("中新网-国际", "https://www.chinanews.com.cn/rss/world.xml"),
    ("36氪", "https://36kr.com/feed"),
]

HIGH_FREQ_KEYWORDS = [
    "习近平", "李强", "丁薛祥", "刘鹤", "中央", "国常会", "十四届全国",
    "全国人大", "全国政协", "中办", "国务院", "中央军委",
    "东部战区", "南部战区", "北部战区", "中部战区",
    "政治局", "中央纪委",
]
POLICY_KEYWORDS = [
    "政策", "意见", "通知", "规划", "纲要", "方案",
    "推进", "部署", "召开", "主持", "出席", "签署",
]


def guess_category(title: str, summary: str = "") -> str:
    text = title + summary
    if any(k in text for k in ["国际", "外事", "外交", "联合国"]): return "国际"
    if any(k in text for k in ["经济", "GDP", "财政", "货币", "贸易", "股市"]): return "经济"
    if any(k in text for k in ["科技", "数字", "互联网", "AI", "人工智能"]): return "科技"
    if any(k in text for k in ["社会", "民生", "就业", "医疗", "教育"]): return "社会"
    return "时政"


def analyze_item(item: dict) -> dict:
    title = item.get("title", "")
    text = title + item.get("summary", "")

    high = sum(1 for k in HIGH_FREQ_KEYWORDS if k in text)
    policy = sum(1 for k in POLICY_KEYWORDS if k in text)

    if high >= 2:
        exam_score, exam_tag = 0.85, "高频考点"
    elif high == 1:
        exam_score, exam_tag = 0.65, "政策解读"
    elif policy >= 2:
        exam_score, exam_tag = 0.50, "可能出题角度"
    elif any(k in text for k in ["会议", "访问", "出访", "会见"]):
        exam_score, exam_tag = 0.35, "可能出题角度"
    else:
        exam_score, exam_tag = 0.15, "了解背景"

    return {**item, "exam_score": exam_score, "exam_tag": exam_tag}


def fetch_one_feed(name: str, url: str) -> list[dict]:
    """同步抓取单个 RSS 源（供流式流水线调用）。"""
    try:
        result = subprocess.run(
            ["curl", "-s", "--max-time", "12", "-L", "-A", "Mozilla/5.0", url],
            capture_output=True, text=True, timeout=15,
        )
        feed = feedparser.parse(result.stdout)
        return [
            {
                "title": e.get("title", "").strip(),
                "link": e.get("link", ""),
                "summary": e.get("summary", "").strip()[:200],
                "published": e.get("published", ""),
                "source": name,
                "category": guess_category(e.get("title", ""), e.get("summary", "")),
            }
            for e in feed.entries[:30]
        ]
    except Exception:
        return []


def build_markdown(items: list[dict], date_str: str, exam_type: str) -> str:
    by_tag = {}
    for item in items:
        by_tag.setdefault(item["exam_tag"], []).append(item)

    tag_emoji = {"高频考点": "🔴", "政策解读": "🟡", "可能出题角度": "📌", "了解背景": "🔵"}
    lines = [
        f"# 📰 每日时政推送",
        f"**日期**: {date_str} | **考试类型**: {exam_type} | **更新**: {len(items)} 条",
        "",
    ]
    for tag in ["高频考点", "政策解读", "可能出题角度", "了解背景"]:
        if tag not in by_tag:
            continue
        lines.append(f"## {tag_emoji.get(tag, '📌')} {tag}")
        for item in by_tag[tag]:
            lines.append(f"- **{item['title']}**  ")
            lines.append(f"  来源：{item['source']} | 分类：{item.get('category', '时政')}")
        lines.append("")
    return "\n".join(lines)


async def stream_digest(exam_type: str = "国考") -> AsyncGenerator[str, None]:
    """流式生成完整日报，逐步 yield 各阶段 SSE 事件。"""

    # Stage 1: Fetch
    yield json.dumps({"stage": "fetch", "status": "start", "sources": len(RSS_FEEDS)}, ensure_ascii=False) + "\n"

    all_items = []
    for i, (name, url) in enumerate(RSS_FEEDS):
        yield json.dumps({"stage": "fetch", "source": name, "status": "fetching"}, ensure_ascii=False) + "\n"
        items = fetch_one_feed(name, url)
        all_items.extend(items)
        yield json.dumps({"stage": "fetch", "source": name, "status": "done", "count": len(items)}, ensure_ascii=False) + "\n"

    yield json.dumps({"stage": "fetch", "status": "done", "total_raw": len(all_items)}, ensure_ascii=False) + "\n"

    # Stage 2: Deduplicate
    seen, unique = set(), []
    for item in all_items:
        key = item["title"].lower().replace(" ", "")
        if key not in seen and len(item["title"]) > 10:
            seen.add(key)
            unique.append(item)

    # Stage 3: Analyze
    yield json.dumps({"stage": "analyze", "status": "start", "total": len(unique)}, ensure_ascii=False) + "\n"
    analyzed = [analyze_item(item) for item in unique]
    filtered = [it for it in analyzed if it["exam_score"] >= 0.35]
    yield json.dumps({"stage": "analyze", "status": "done", "unique": len(unique), "filtered": len(filtered)}, ensure_ascii=False) + "\n"

    # Stage 4: Generate
    yield json.dumps({"stage": "generate", "status": "start"}, ensure_ascii=False) + "\n"
    date_str = datetime.now().strftime("%Y-%m-%d")
    markdown = build_markdown(filtered, date_str, exam_type)
    hot = [it["title"] for it in filtered[:3]]
    yield json.dumps({"stage": "generate", "status": "done"}, ensure_ascii=False) + "\n"

    # Stage 5: Done
    result = {
        "date": date_str,
        "generated_at": datetime.now().isoformat(),
        "news_count": len(filtered),
        "items": filtered,
        "markdown": markdown,
        "hot_topics": hot,
    }
    yield json.dumps({"stage": "done", "data": result}, ensure_ascii=False) + "\n"


def sse_response(exam_type: str = "国考"):
    """创建 SSE StreamingResponse。"""
    return StreamingResponse(
        stream_digest(exam_type),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
