"""Data models / schemas for Daily News Agent"""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class NewsSource(BaseModel):
    """Configuration for a news source."""
    name: str
    url: str
    category: str  # 时政/经济/科技/国际
    priority: int = 1


class NewsItemResponse(BaseModel):
    """A single news item."""
    title: str
    source: str
    url: str = ""
    published_at: str = ""
    content: str = ""
    category: str = "综合"


class DigestItem(BaseModel):
    """A single item in the daily digest."""
    title: str
    summary: str = ""
    exam_tag: str = "了解背景"  # 高频考点/了解背景/可能出题角度
    exam_reason: str = ""
    exam_score: float = 0.5  # 0.0 - 1.0
    category: str = "综合"
    source: str = ""
    url: str = ""


class DailyDigest(BaseModel):
    """Daily digest response."""
    date: str  # YYYY-MM-DD
    generated_at: str  # ISO timestamp
    news_count: int
    items: list[DigestItem]
    markdown: str  # Full formatted digest
    hot_topics: list[dict] = Field(default_factory=list)


class UserPreferences(BaseModel):
    """User preferences for digest generation."""
    exam_type: str = "国考"  # 国考/省考/事业编/文职
    push_time: str = "07:30"  # HH:MM
    focus_categories: list[str] = Field(
        default_factory=lambda: ["时政", "政策", "经济", "国际"]
    )
    enabled: bool = True
    feishu_webhook: str = ""
    push_channel: str = "pushplus"  # pushplus/serverchan/feishu/email


class PushHistory(BaseModel):
    """Record of a push event."""
    id: str
    date: str
    pushed_at: str
    status: str  # success/failed
    channel: str  # feishu/email/web
    news_count: int
