#!/usr/bin/env python3
"""
每日定时任务脚本
每天早上 7:30 自动生成日报并推送

用法：
  python scripts/daily_push.py

或者配合 cron：
  30 7 * * * cd /path/to/project && python scripts/daily_push.py >> /tmp/daily_push.log 2>&1
"""

import os
import sys
import json
from datetime import datetime

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from agent.graph import run_daily_digest
from models.schemas import DailyDigest, DigestItem
from services.push_service import push_to_feishu, save_digest_to_file


def main():
    print(f"[{datetime.now().isoformat()}] Starting daily push...")

    # 读取配置
    prefs = {
        "exam_type": os.getenv("EXAM_TYPE", "国考"),
        "push_time": os.getenv("PUSH_TIME", "07:30"),
        "focus_categories": ["时政", "政策", "经济", "国际"],
    }

    # 生成日报
    print(f"[Push] Generating digest for exam_type={prefs['exam_type']}")
    result = run_daily_digest(
        exam_type=prefs["exam_type"],
        focus_categories=prefs["focus_categories"],
    )

    if result.get("error"):
        print(f"[Push] Error: {result['error']}")
        sys.exit(1)

    items = result.get("analyzed_news", [])
    date_str = result.get("digest_date", datetime.now().strftime("%Y-%m-%d"))

    digest_obj = DailyDigest(
        date=date_str,
        generated_at=datetime.now().isoformat(),
        news_count=len(items),
        items=[DigestItem(**item) for item in items],
        markdown=result.get("digest", ""),
        hot_topics=result.get("hot_topics", []),
    )

    # 保存到历史
    history_file = os.getenv("HISTORY_FILE", "/tmp/daily_digest_history.json")
    save_digest_to_file(digest_obj, history_file)

    # 推送到飞书
    feishu_webhook = os.getenv("FEISHU_WEBHOOK_URL", "")
    if feishu_webhook:
        pushed = push_to_feishu(digest_obj, feishu_webhook)
        print(f"[Push] Feishu push: {'SUCCESS' if pushed else 'FAILED'}")
    else:
        print("[Push] No Feishu webhook configured, skipping push")

    print(f"[{datetime.now().isoformat()}] Daily push completed: {len(items)} items")

    return 0


if __name__ == "__main__":
    sys.exit(main())
