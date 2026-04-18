"""LLM-based news analyzer for civil service exam relevance"""

import json
from datetime import datetime
from ..models.schemas import NewsItemResponse, DigestItem


SYSTEM_PROMPT = """你是一位专业的公务员考试时政辅导老师，专注于分析每日新闻对考公考编考生的价值。

你的任务：
1. 判断新闻是否与公务员考试相关
2. 标注考试相关度（高频考点/了解背景/可能出题角度）
3. 用考生的视角提炼这条新闻的关键点

考试类型参考：国考(中央机关)、省考(地方公务员)、事业编(事业单位)、文职(军队文职)

输出格式为JSON数组，每条新闻的格式：
{
  "title": "新闻标题",
  "summary": "用考生视角提炼的关键点，50-100字",
  "exam_tag": "高频考点" 或 "了解背景" 或 "可能出题角度",
  "exam_reason": "为什么这个会考，或者为什么只需要了解",
  "exam_score": 0.0-1.0之间的数字，表示考试相关度,
  "category": "时政" 或 "经济" 或 "科技" 或 "国际" 或 "政策",
  "source": "新闻来源",
  "url": "新闻链接"
}

注意事项：
- 只返回真正与考试可能相关的新闻
- 每天的高频考点通常包括：国家领导人活动、重要会议、政策文件发布、外交活动
- 只需要了解背景的新闻，exam_score 设置较低
- summary 要写成人话，让考生能快速理解
"""


def build_analysis_prompt(news_list: list[NewsItemResponse], exam_type: str) -> str:
    """构建发给 LLM 的分析提示词"""

    news_text = "\n".join([
        f"""[{i+1}] 来源：{item.source} | 分类：{item.category} | 时间：{item.published_at}
  标题：{item.title}
  内容：{item.content[:300]}""" if item.content else f"""[{i+1}] 来源：{item.source} | 分类：{item.category} | 时间：{item.published_at}
  标题：{item.title}"""
        for i, item in enumerate(news_list)
    ])

    return f"""考试类型：{exam_type}

以下是今天的待分析新闻（按时间排序）：

{news_text}

请按照要求分析每条新闻，返回JSON数组。只返回与考试相关的新闻，不需要全部返回。
只返回JSON，不要有其他文字。
"""


def parse_llm_response(response: str) -> list[DigestItem]:
    """解析 LLM 返回的 JSON 结果"""
    try:
        # 尝试提取 JSON 部分
        text = response.strip()
        # 去掉可能的 markdown 代码块
        if text.startswith("```"):
            lines = text.split("\n")
            text = "\n".join(lines[1:-1])

        data = json.loads(text)
        if isinstance(data, list):
            return data
        return []
    except json.JSONDecodeError as e:
        print(f"[Analyzer] Failed to parse LLM response: {e}")
        print(f"[Analyzer] Response was: {response[:500]}")
        return []


def format_digest_markdown(items: list[DigestItem], date_str: str) -> str:
    """将分析结果格式化为 Markdown 日报"""

    # 按分类分组
    categories = {}
    for item in items:
        cat = item.get("category", "其他")
        if cat not in categories:
            categories[cat] = []
        categories[cat].append(item)

    # 生成 Markdown
    md = f"""# 📅 每日时政 | {date_str}

> 由 AI 自动整理 | 考公视角提炼 | 专注有用的信息

"""

    # 计算概览
    high_freq = sum(1 for i in items if i.get("exam_tag") == "高频考点")
    md += f"**今日要点：共 {len(items)} 条，其中 {high_freq} 条可能是高频考点**\n\n"

    for cat, cat_items in categories.items():
        cat_emoji = {
            "时政": "🏛️",
            "政策": "📋",
            "经济": "💰",
            "科技": "💡",
            "国际": "🌍",
            "外交": "🤝",
            "综合": "📰",
        }.get(cat, "📌")

        md += f"## {cat_emoji} {cat}（{len(cat_items)}条）\n\n"

        for item in cat_items:
            tag = item.get("exam_tag", "")
            tag_emoji = {
                "高频考点": "🔴",
                "了解背景": "🟡",
                "可能出题角度": "📌",
            }.get(tag, "•")

            md += f"### {tag_emoji} {item['title']}\n"
            md += f"{item.get('summary', '')}\n\n"

            if item.get("exam_reason"):
                md += f"> 💬 **考试说明**：{item['exam_reason']}\n\n"

            if item.get("source"):
                md += f"来源：{item['source']}"
                if item.get("url"):
                    md += f" | [查看原文]({item['url']})"
                md += "\n"

            md += "---\n\n"

    # 尾注
    md += f"""**整理时间**：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
**说明**：红色标签为高频考点，建议重点记忆；黄色为了解背景；标注出题角度的可结合真题复习。
"""

    return md


# 简单规则-based 的备用分析器（LLM 不可用时）
def rule_based_analyze(news: list[NewsItemResponse]) -> list[DigestItem]:
    """基于规则的简单分析，LLM 不可用时的降级方案"""

    # 关键词权重
    high_freq_keywords = [
        "习近平", "李强", "丁薛祥", "国务院", "中共中央",
        "全国人大", "全国政协", "中央军委",
        "国常会", "政治局", "二十大", "二十届三中",
    ]

    medium_freq_keywords = [
        "政策", "改革", "部署", "会议", "发布", "通知",
        "外交部", "商务部", "发改委", "财政部",
    ]

    exam_tags_keywords = [
        "一带一路", "高质量发展", "中国式现代化", "共同富裕",
        "六保六稳", "供给侧", "双循环", "新发展格局",
    ]

    results: list[DigestItem] = []

    for item in news:
        title = item.title + item.content
        score = 0.0
        tag = "了解背景"
        reasons: list[str] = []

        # 检查高频关键词
        for kw in high_freq_keywords:
            if kw in title:
                score = max(score, 0.8)
                tag = "高频考点"
                reasons.append(f"涉及领导人/重要会议：{kw}")

        for kw in medium_freq_keywords:
            if kw in title:
                score = max(score, 0.5)
                if score < 0.8:
                    tag = "可能出题角度"
                reasons.append(f"涉及政策相关：{kw}")

        for kw in exam_tags_keywords:
            if kw in title:
                score = max(score, 0.9)
                tag = "高频考点"
                reasons.append(f"考试热词：{kw}")

        if score > 0:
            # 生成摘要
            content_preview = item.content[:200] if item.content else item.title
            summary = content_preview if content_preview else "重要时政新闻，建议重点关注。"

            results.append(DigestItem(
                title=item.title,
                summary=summary,
                exam_tag=tag,
                exam_reason="；".join(reasons) if reasons else "涉及重要政治经济话题",
                exam_score=score,
                category=item.category,
                source=item.source,
                url=item.url or "",
            ))

    # 按分数排序
    results.sort(key=lambda x: x.exam_score, reverse=True)
    return results[:20]  # 最多返回20条
