"""LangGraph application for Daily News Agent"""

from langgraph.graph import StateGraph, END
from .state import State
from .nodes import (
    node_fetch_news,
    node_filter_news,
    node_analyze_exam_relevance,
    node_generate_digest,
)


def create_graph() -> StateGraph:
    """Create the LangGraph state machine."""

    builder = StateGraph(State)

    # Define nodes
    builder.add_node("fetch", node_fetch_news)
    builder.add_node("filter", node_filter_news)
    builder.add_node("analyze", node_analyze_exam_relevance)
    builder.add_node("generate", node_generate_digest)

    # Define edges
    builder.set_entry_point("fetch")
    builder.add_edge("fetch", "filter")
    builder.add_edge("filter", "analyze")
    builder.add_edge("analyze", "generate")
    builder.add_edge("generate", END)

    return builder


app = create_graph().compile()


def run_daily_digest(exam_type: str = "国考", focus_categories: list[str] = None) -> dict:
    """Run the full daily digest pipeline."""

    if focus_categories is None:
        focus_categories = ["时政", "政策", "经济", "国际"]

    initial_state: State = {
        "exam_type": exam_type,
        "focus_categories": focus_categories,
        "raw_news": [],
        "filtered_news": [],
        "analyzed_news": [],
        "digest": "",
        "digest_date": "",
        "hot_topics": [],
        "error": None,
        "news_count": 0,
    }

    result = app.invoke(initial_state)
    return result
