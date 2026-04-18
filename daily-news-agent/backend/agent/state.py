"""State definitions for Daily News Agent"""

from typing import TypedDict, Annotated, Optional
from datetime import date
from enum import Enum


class ExamType(str, Enum):
    GUOKAO = "国考"
    SHENGKAO = "省考"
    SHIYEBIAN = "事业编"
    WENZHI = "文职"


class NewsItem(TypedDict):
    """A single news item."""
    title: str
    source: str
    url: str
    published_at: str
    content: str
    category: str  # 时政/经济/科技/国际


class ExamTag(TypedDict):
    """Tag for exam relevance."""
    tag: str  # 高频考点/了解背景/可能出题角度
    reason: str
    score: float  # 0.0 - 1.0


class DigestItem(TypedDict):
    """A single item in the daily digest."""
    title: str
    summary: str
    exam_tag: str
    exam_reason: str
    exam_score: float
    category: str
    source: str
    url: str


class HotTopic(TypedDict):
    """A trending topic across multiple days."""
    topic: str
    mention_count: int
    trend: str  # rising/falling/stable
    description: str


class State(TypedDict):
    """Main state for the daily digest agent."""

    # Configuration
    exam_type: str  # 国考/省考/事业编/文职
    focus_categories: list[str]  # 时政/经济/科技/国际

    # News collection
    raw_news: list[NewsItem]

    # After filtering
    filtered_news: list[NewsItem]

    # After analysis
    analyzed_news: list[DigestItem]

    # Final output
    digest: str  # Markdown formatted digest
    digest_date: str  # YYYY-MM-DD
    hot_topics: list[HotTopic]

    # Metadata
    error: Optional[str]
    news_count: int
