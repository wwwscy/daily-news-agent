"""
Daily News Agent - 每日时政推送 API
"""

import os
from dotenv import load_dotenv

# Load .env file
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

import json
from datetime import datetime
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .agent.graph import run_daily_digest
from .models.schemas import DailyDigest, DigestItem, UserPreferences
from .services.push_service import push_digest, save_digest_to_file
from .services.stream_digest import sse_response


app = FastAPI(title="每日时政推送 Agent", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

HISTORY_FILE = os.getenv("HISTORY_FILE", "/tmp/daily_digest_history.json")

# In-memory user preferences
current_prefs = UserPreferences()


# --- Request Models ---
class PrefsUpdateRequest(BaseModel):
    exam_type: Optional[str] = None
    push_time: Optional[str] = None
    focus_categories: Optional[list[str]] = None
    enabled: Optional[bool] = None


class DigestResponse(BaseModel):
    date: str
    generated_at: str
    news_count: int
    items: list
    markdown: str
    hot_topics: list


# --- Health ---
@app.get("/health")
def health():
    return {"status": "ok", "timestamp": datetime.now().isoformat()}


# --- Digest ---
@app.get("/api/digest/today")
def get_today_digest():
    """获取今日日报，没有则返回提示"""
    try:
        with open(HISTORY_FILE, "r") as f:
            history = json.load(f)
        if history and history[0]["date"] == datetime.now().strftime("%Y-%m-%d"):
            return history[0]
    except (FileNotFoundError, json.JSONDecodeError, KeyError):
        pass
    return {"date": "", "items": [], "news_count": 0, "message": "请点击「重新生成」获取今日日报"}


@app.get("/api/digest/generate")
def generate_digest(exam_type: str = "国考"):
    """手動触发日报生成。"""
    focus = current_prefs.focus_categories or ["时政", "政策", "经济", "国际"]

    result = run_daily_digest(exam_type=exam_type, focus_categories=focus)

    if result.get("error"):
        raise HTTPException(status_code=500, detail=result["error"])

    items = result.get("analyzed_news", [])

    digest_obj = DailyDigest(
        date=result.get("digest_date", datetime.now().strftime("%Y-%m-%d")),
        generated_at=datetime.now().isoformat(),
        news_count=len(items),
        items=[DigestItem(**item) for item in items],
        markdown=result.get("digest", ""),
        hot_topics=result.get("hot_topics", []),
    )

    save_digest_to_file(digest_obj)

    return DigestResponse(
        date=digest_obj.date,
        generated_at=digest_obj.generated_at,
        news_count=digest_obj.news_count,
        items=[item.model_dump() for item in digest_obj.items],
        markdown=digest_obj.markdown,
        hot_topics=digest_obj.hot_topics,
    )


@app.get("/api/digest/history")
def get_history(limit: int = 7):
    """获取历史日报列表"""
    try:
        with open(HISTORY_FILE, "r") as f:
            return json.load(f)[:limit]
    except (FileNotFoundError, json.JSONDecodeError):
        return []


# --- Stream ---
@app.get("/api/digest/stream")
def stream(exam_type: str = "国考"):
    """流式生成日报，实时推送各阶段状态（SSE）。"""
    return sse_response(exam_type)

@app.get("/api/digest/{date_str}")
def get_digest_by_date(date_str: str):
    """获取指定日期日报"""
    try:
        with open(HISTORY_FILE, "r") as f:
            history = json.load(f)
        for item in history:
            if item["date"] == date_str:
                return item
        raise HTTPException(status_code=404, detail="日期不存在")
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="暂无历史数据")


# --- Preferences ---
@app.get("/api/prefs")
def get_prefs():
    return {
        "exam_type": current_prefs.exam_type,
        "push_time": current_prefs.push_time,
        "focus_categories": current_prefs.focus_categories,
        "enabled": current_prefs.enabled,
        "push_channel": os.getenv("PUSH_CHANNEL", "serverchan"),
    }


@app.post("/api/prefs")
def update_prefs(req: PrefsUpdateRequest):
    global current_prefs
    if req.exam_type is not None:
        current_prefs.exam_type = req.exam_type
    if req.push_time is not None:
        current_prefs.push_time = req.push_time
    if req.focus_categories is not None:
        current_prefs.focus_categories = req.focus_categories
    if req.enabled is not None:
        current_prefs.enabled = req.enabled
    return {"message": "设置已保存"}



# --- Push ---
@app.post("/api/push")
def trigger_push():
    """生成日报并推送到配置的通道。"""

    focus = current_prefs.focus_categories or ["时政", "政策", "经济", "国际"]

    result = run_daily_digest(exam_type=current_prefs.exam_type, focus_categories=focus)
    items = result.get("analyzed_news", [])

    digest_obj = DailyDigest(
        date=result.get("digest_date", datetime.now().strftime("%Y-%m-%d")),
        generated_at=datetime.now().isoformat(),
        news_count=len(items),
        items=[DigestItem(**item) for item in items],
        markdown=result.get("digest", ""),
        hot_topics=result.get("hot_topics", []),
    )

    push_results = push_digest(digest_obj)
    save_digest_to_file(digest_obj)

    return {
        "pushed": any(push_results.values()) if push_results else False,
        "channels": push_results,
        "message": "推送成功" if any(push_results.values()) else "推送失败，请检查配置",
    }


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run(app, host="0.0.0.0", port=port)
