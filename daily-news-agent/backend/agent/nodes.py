"""LangGraph nodes for Daily News Agent"""

import json
import os
from datetime import datetime
from .state import State
from ..services.news_fetcher import fetch_all_news
from ..services.news_analyzer import (
    build_analysis_prompt,
    parse_llm_response,
    format_digest_markdown,
    rule_based_analyze,
)


def node_fetch_news(state: State) -> State:
    """Fetch news from all configured sources."""
    print("[Agent] Fetching news...")

    try:
        news_items = fetch_all_news(hours=24)
        print(f"[Agent] Fetched {len(news_items)} raw news items")
        state["raw_news"] = [
            {
                "title": n.title,
                "source": n.source,
                "url": n.url,
                "published_at": n.published_at,
                "content": n.content,
                "category": n.category,
            }
            for n in news_items
        ]
        state["error"] = None
    except Exception as e:
        print(f"[Agent] Error fetching news: {e}")
        state["raw_news"] = []
        state["error"] = f"获取新闻失败: {str(e)}"

    return state


def node_filter_news(state: State) -> State:
    """Filter news by user preferences (category, exam type focus)."""
    print("[Agent] Filtering news...")

    focus_categories = state.get("focus_categories", [])
    if not focus_categories:
        state["filtered_news"] = state.get("raw_news", [])
        return state

    # Category mapping
    category_aliases = {
        "时政": ["时政", "政治", "综合"],
        "经济": ["经济", "财经"],
        "科技": ["科技", "技术"],
        "国际": ["国际", "外交", "世界"],
        "政策": ["政策", "政府"],
    }

    target_categories = set()
    for fc in focus_categories:
        target_categories.add(fc)
        if fc in category_aliases:
            target_categories.update(category_aliases[fc])

    filtered = [
        n for n in state.get("raw_news", [])
        if n.get("category", "") in target_categories
    ]

    state["filtered_news"] = filtered
    print(f"[Agent] Filtered to {len(filtered)} items by category")

    return state


def node_analyze_exam_relevance(state: State) -> State:
    """Analyze news items for civil service exam relevance using LLM."""
    print("[Agent] Analyzing exam relevance...")

    from ..services.llm_client import analyze_news_with_llm
    from ..services.news_analyzer import rule_based_analyze
    from ..models.schemas import NewsItemResponse

    filtered = state.get("filtered_news", [])
    exam_type = state.get("exam_type", "国考")

    if not filtered:
        state["analyzed_news"] = []
        return state

    # Convert to Pydantic objects (both LLM and rule-based need this)
    news_objs = [NewsItemResponse(**n) for n in filtered]

    use_llm = os.getenv("USE_LLM_ANALYSIS", "false").lower() == "true"

    if use_llm:
        try:
            # Limit to 20 most recent items to avoid LLM timeout
            news_for_llm = news_objs[:20]
            llm_result = analyze_news_with_llm(news_for_llm, exam_type)
            if llm_result:
                analyzed = parse_llm_response(llm_result)
                state["analyzed_news"] = analyzed
                print(f"[Agent] LLM analyzed {len(analyzed)} items from {len(news_for_llm)} filtered")
                return state
        except Exception as e:
            print(f"[Agent] LLM analysis failed: {e}, falling back to rule-based")

    # Default: fast rule-based analysis (no external API call, no hanging)
    rule_results = rule_based_analyze(news_objs)
    state["analyzed_news"] = [dict(r) for r in rule_results]
    print(f"[Agent] Rule-based analyzed {len(rule_results)} items")

    return state


def node_generate_digest(state: State) -> State:
    """Generate the final markdown digest."""
    print("[Agent] Generating digest...")

    analyzed = state.get("analyzed_news", [])
    date_str = datetime.now().strftime("%Y-%m-%d")

    if analyzed:
        markdown = format_digest_markdown(analyzed, date_str)
    else:
        markdown = f"""# 📅 每日时政 | {date_str}

> 今日暂无符合条件的时政新闻
> 可能是数据源暂无更新，请稍后再试
"""

    state["digest"] = markdown
    state["digest_date"] = date_str
    state["news_count"] = len(analyzed)

    # Detect hot topics (simplified: items with exam_score > 0.7)
    hot = [
        {
            "topic": item.get("title", ""),
            "score": item.get("exam_score", 0),
            "category": item.get("category", ""),
        }
        for item in analyzed
        if item.get("exam_score", 0) >= 0.7
    ]
    state["hot_topics"] = hot[:5]

    print(f"[Agent] Digest generated with {len(analyzed)} items")

    return state
