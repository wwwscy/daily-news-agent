"""News fetching service - 通过 subprocess 调用 curl 走系统代理抓取 RSS"""

import subprocess
import feedparser
from datetime import datetime
import re
from concurrent.futures import ThreadPoolExecutor, as_completed

from ..models.schemas import NewsSource, NewsItemResponse


# --- 已验证可用的真实中文 RSS 源 ---
# 验证方法：python subprocess 调用 curl（走系统代理）-> feedparser 解析
# 覆盖：时政、独家、国际、即时、科技创投
RSS_FEEDS: list[NewsSource] = [
    NewsSource(name="中新网-时政", url="https://www.chinanews.com.cn/rss/china.xml",      category="时政", priority=1),
    NewsSource(name="中新网-即时", url="https://www.chinanews.com.cn/rss/scroll-news.xml", category="时政", priority=1),
    NewsSource(name="中新网-独家", url="https://www.chinanews.com.cn/rss/dxw.xml",         category="时政", priority=1),
    NewsSource(name="中新网-国际", url="https://www.chinanews.com.cn/rss/world.xml",        category="国际", priority=2),
    NewsSource(name="36氪-科技",   url="https://36kr.com/feed",                          category="科技", priority=2),
]


# 中新网 RSS 源说明：
# /rss/china.xml      - 时政新闻
# /rss/scroll-news.xml - 即时新闻（最新）
# /rss/dxw.xml        - 独家报道
# /rss/world.xml      - 国际新闻
# /rss/gangaotai.xml  - 港澳台（返回 HTML，需单独测试）


def fetch_one_source(source: NewsSource) -> list[NewsItemResponse]:
    """用 curl 抓取单个 RSS 源"""
    items = []

    try:
        result = subprocess.run(
            [
                "curl", "-s", "--max-time", "12",
                "-L",           # follow redirects
                "-A", "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                source.url,
            ],
            capture_output=True,
            text=True,
            timeout=18,
        )

        if result.returncode != 0 or not result.stdout.strip():
            print(f"[NewsFetcher] {source.name}: curl failed (code {result.returncode})")
            return []

        text = result.stdout

        feed = feedparser.parse(text)

        if not feed.entries:
            print(f"[NewsFetcher] {source.name}: no entries (status={feed.get('status','?')})")
            return []

        for entry in feed.entries[:20]:
            # 解析时间
            published = ""
            if hasattr(entry, "published_parsed") and entry.published_parsed:
                try:
                    dt = datetime(*entry.published_parsed[:6])
                    published = dt.strftime("%Y-%m-%d %H:%M")
                except Exception:
                    pass

            # 提取内容
            content = ""
            if hasattr(entry, "summary"):
                content = entry.summary
            elif hasattr(entry, "description"):
                content = entry.description
            content = re.sub(r'<[^>]+>', '', content).strip()[:500]

            url = getattr(entry, "link", "")
            title = entry.get("title", "").strip()
            if not title:
                continue

            items.append(NewsItemResponse(
                title=title,
                source=source.name,
                url=url,
                published_at=published,
                content=content,
                category=source.category,
            ))

    except Exception as e:
        print(f"[NewsFetcher] {source.name}: {e}")

    return items


def fetch_all_news(hours: int = 48) -> list[NewsItemResponse]:
    """并行用 curl 抓取所有 RSS 源"""
    all_news: list[NewsItemResponse] = []

    with ThreadPoolExecutor(max_workers=len(RSS_FEEDS)) as pool:
        futures = {pool.submit(fetch_one_source, s): s for s in RSS_FEEDS}
        for future in as_completed(futures, timeout=25):
            try:
                items = future.result()
                all_news.extend(items)
            except Exception as e:
                source = futures[future]
                print(f"[NewsFetcher] {source.name}: exception: {e}")

    # 去重
    unique: list[NewsItemResponse] = []
    seen: set[str] = set()
    for item in all_news:
        norm = re.sub(r'[^\u4e00-\u9fa5a-zA-Z0-9]', '', item.title)[:25]
        if norm not in seen:
            seen.add(norm)
            unique.append(item)

    unique.sort(key=lambda x: x.published_at or "", reverse=True)
    print(f"[NewsFetcher] Got {len(unique)} items from {len(RSS_FEEDS)} sources in {len(RSS_FEEDS)} parallel fetches")
    return unique
