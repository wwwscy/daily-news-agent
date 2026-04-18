"""Push service - 支持飞书 / Server酱(微信) / 邮件"""

import os
import httpx
from datetime import datetime
from enum import Enum
from typing import Optional
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from ..models.schemas import DailyDigest


class PushChannel(str, Enum):
    FEISHU = "feishu"
    SERVERCHAN = "serverchan"
    EMAIL = "email"
    PUSHPLUS = "pushplus"


# ---------------------------------------------------------------
# PushPlus（微信推送，支持扫码绑定）
# ---------------------------------------------------------------


def push_to_pushplus(digest: DailyDigest, token: str) -> bool:
    """通过 PushPlus 推送日报到微信（需先在 pushplus.plus 扫码绑定）。"""

    if not token:
        return False

    # 构建内容
    high_freq = [i for i in digest.items if i.exam_tag == "高频考点"]
    policy = [i for i in digest.items if i.exam_tag == "政策解读"]
    other = [i for i in digest.items if i.exam_tag not in ("高频考点", "政策解读")]

    lines = [f"📅 {digest.date} 每日时政推送\n"]
    lines.append(f"📊 共 {digest.news_count} 条时政 | AI自动整理\n")

    if high_freq:
        lines.append("🔴 高频考点：")
        for item in high_freq[:5]:
            lines.append(f"• {item.title}")

    if policy:
        lines.append("\n🟡 政策解读：")
        for item in policy[:3]:
            lines.append(f"• {item.title}")

    if other:
        lines.append("\n📌 其他要点：")
        for item in other[:2]:
            lines.append(f"• {item.title}")

    lines.append(f"\n—— AI自动整理 | {datetime.now().strftime('%H:%M')}")

    content = "\n".join(lines)
    title = f"📅 每日时政 {digest.date}"

    try:
        resp = httpx.post(
            "https://www.pushplus.plus/send",
            json={
                "token": token,
                "title": title,
                "content": content,
                "template": "markdown",
            },
            headers={"Content-Type": "application/json"},
            timeout=15,
        )
        resp.raise_for_status()
        result = resp.json()

        # PushPlus 返回: {"code": 200, "msg": "执行成功", "data": "message_id"}
        if result.get("code") == 200:
            print("[Push] PushPlus push succeeded")
            return True
        else:
            print(f"[Push] PushPlus push failed: {result}")
            return False
    except Exception as e:
        print(f"[Push] PushPlus push error: {e}")
        return False


def get_pushplus_qrcode(token: str) -> dict:
    """获取 PushPlus 扫码绑定二维码。"""
    try:
        resp = httpx.get(
            "https://www.pushplus.plus/api/open/clawBot/getBotQrcode",
            params={"token": token},
            timeout=10,
        )
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        return {"code": -1, "message": str(e)}


def check_pushplus_bind_status(token: str) -> dict:
    """查询 PushPlus 扫码绑定状态。"""
    try:
        resp = httpx.get(
            "https://www.pushplus.plus/api/open/clawBot/getQrcodeStatus",
            params={"token": token},
            timeout=10,
        )
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        return {"code": -1, "message": str(e)}


# ---------------------------------------------------------------
# Server酱（微信推送）
# ---------------------------------------------------------------

def push_to_serverchan(digest: DailyDigest, sckey: str) -> bool:
    """通过 Server酱 推送日报到微信。"""

    if not sckey:
        return False

    # 格式化内容
    lines = [f"📅 {digest.date} 每日时政\n"]

    high_freq = [i for i in digest.items if i.exam_tag == "高频考点"]
    if high_freq:
        lines.append("🔴 高频考点：")
        for item in high_freq[:3]:
            lines.append(f"• {item.title}")
        lines.append("")

    other = [i for i in digest.items if i.exam_tag != "高频考点"][:2]
    if other:
        lines.append("📌 其他要点：")
        for item in other:
            lines.append(f"• {item.title}")

    lines.append("")
    lines.append(f"共{digest.news_count}条时政 | AI整理 | {datetime.now().strftime('%H:%M')}")

    content = "\n".join(lines)
    title = f"📅 每日时政 {digest.date}"

    url = f"https://sctapi.ftqq.com/{sckey}.send"

    try:
        resp = httpx.get(
            url,
            params={"title": title, "desp": content},
            timeout=10,
        )
        resp.raise_for_status()
        result = resp.json()

        # Server酱返回格式：{"code": 0, "message": "..."}
        if result.get("code") == 0:
            print("[Push] ServerChan push succeeded")
            return True
        else:
            print(f"[Push] ServerChan push failed: {result}")
            return False

    except Exception as e:
        print(f"[Push] ServerChan push error: {e}")
        return False


# ---------------------------------------------------------------
# 飞书
# ---------------------------------------------------------------

def push_to_feishu(digest: DailyDigest, webhook_url: str) -> bool:
    """通过飞书 Webhook 推送，包含所有新闻标题、摘要和链接。"""

    if not webhook_url:
        return False

    # 按考公相关度分组
    high_freq = [i for i in digest.items if i.exam_tag == "高频考点"]
    policy = [i for i in digest.items if i.exam_tag == "政策解读"]
    other = [i for i in digest.items if i.exam_tag not in ("高频考点", "政策解读")]

    lines = [
        f"📅 **{digest.date}** 每日时政推送",
        f"共收录 **{digest.news_count}** 条时政 | AI自动筛选整理\n",
        "=" * 36,
    ]

    if high_freq:
        lines.append("\n🔴 **高频考点**（出题概率高，需重点掌握）")
        for i, item in enumerate(high_freq, 1):
            lines.append(f"\n{i}. **{item.title}**")
            if item.summary:
                lines.append(f"   📝 {item.summary[:80]}{'...' if len(item.summary) > 80 else ''}")
            if item.url:
                lines.append(f"   🔗 {item.url}")

    if policy:
        lines.append("\n\n🟡 **政策解读**（重要政策文件）")
        for i, item in enumerate(policy, 1):
            lines.append(f"\n{i}. **{item.title}**")
            if item.summary:
                lines.append(f"   📝 {item.summary[:80]}{'...' if len(item.summary) > 80 else ''}")
            if item.url:
                lines.append(f"   🔗 {item.url}")

    if other:
        lines.append("\n\n📌 **其他要点**（可作为背景知识）")
        for i, item in enumerate(other, 1):
            lines.append(f"\n{i}. **{item.title}**")
            if item.summary:
                lines.append(f"   📝 {item.summary[:80]}{'...' if len(item.summary) > 80 else ''}")
            if item.url:
                lines.append(f"   🔗 {item.url}")

    lines.append("\n" + "=" * 36)
    lines.append(f"\n—— AI自动整理 | {datetime.now().strftime('%Y-%m-%d %H:%M')}")

    payload = {
        "msg_type": "text",
        "content": {"text": "\n".join(lines)},
    }

    try:
        resp = httpx.post(webhook_url, json=payload, timeout=10)
        resp.raise_for_status()
        print("[Push] Feishu push succeeded")
        return True
    except Exception as e:
        print(f"[Push] Feishu push error: {e}")
        return False


# ---------------------------------------------------------------
# 邮件
# ---------------------------------------------------------------

def push_to_email(digest: DailyDigest, config: dict) -> bool:
    """通过 SMTP 邮件推送。"""

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = f"📅 每日时政 {digest.date}"
        msg["From"] = config["username"]
        msg["To"] = config["to"]

        # Plain text version
        text = f"{digest.date} 每日时政\n{'='*30}\n\n"
        for item in digest.items:
            text += f"[{item.exam_tag}] {item.title}\n"
            if item.get("summary"):
                text += f"  {item.summary}\n"
            text += "\n"

        msg.attach(MIMEText(text, "plain", "utf-8"))

        # HTML version
        html = f"<html><body><h2>📅 {digest.date} 每日时政</h2>"
        html += f"<p>共 <strong>{digest.news_count}</strong> 条</p><hr/>"

        for item in digest.items:
            tag_color = {"高频考点": "#dc2626", "了解背景": "#d97706", "可能出题角度": "#2563eb"}.get(item.exam_tag, "#6b7280")
            html += f"""
            <div style="margin:12px 0;">
                <span style="background:{tag_color};color:white;padding:2px 8px;border-radius:4px;font-size:12px;">
                    {item.exam_tag}
                </span>
                <strong>{item.title}</strong>
                <p style="color:#555;font-size:13px;">{item.get('summary', '')}</p>
                <p style="color:#888;font-size:12px;">来源：{item.source}</p>
            </div>"""

        html += f"<hr/><p style='color:#999;font-size:12px;'>AI自动整理 | {datetime.now().strftime('%Y-%m-%d %H:%M')}</p></body></html>"
        msg.attach(MIMEText(html, "html", "utf-8"))

        with smtplib.SMTP(config["smtp_host"], config["smtp_port"]) as server:
            server.starttls()
            server.login(config["username"], config["password"])
            server.send_message(msg)

        print("[Push] Email push succeeded")
        return True

    except Exception as e:
        print(f"[Push] Email push error: {e}")
        return False


# ---------------------------------------------------------------
# 统一推送入口
# ---------------------------------------------------------------

def push_digest(digest: DailyDigest, channel: str | None = None, feishu_webhook: str | None = None) -> dict:
    """根据配置推送到对应通道。可通过参数覆盖默认配置。"""

    # 优先用传入参数，否则读环境变量
    channel = (channel or os.getenv("PUSH_CHANNEL", "pushplus")).lower()
    results = {}

    if channel == "serverchan":
        sckey = os.getenv("SERVERCHAN_SCKEY", "").strip()
        if sckey:
            results["serverchan"] = push_to_serverchan(digest, sckey)
        else:
            print("[Push] SERVERCHAN_SCKEY not set, skipping")

    elif channel == "feishu":
        webhook = (feishu_webhook or os.getenv("FEISHU_WEBHOOK_URL", "")).strip()
        if webhook:
            results["feishu"] = push_to_feishu(digest, webhook)
        else:
            print("[Push] FEISHU_WEBHOOK_URL not set, skipping")

    elif channel == "email":
        results["email"] = push_to_email(digest, {
            "smtp_host": os.getenv("EMAIL_SMTP_HOST", "smtp.gmail.com"),
            "smtp_port": int(os.getenv("EMAIL_SMTP_PORT", "587")),
            "username": os.getenv("EMAIL_USERNAME", ""),
            "password": os.getenv("EMAIL_PASSWORD", ""),
            "to": os.getenv("EMAIL_TO", ""),
        })

    elif channel == "pushplus":
        token = os.getenv("PUSHPLUS_TOKEN", "").strip()
        if token:
            results["pushplus"] = push_to_pushplus(digest, token)
        else:
            print("[Push] PUSHPLUS_TOKEN not set, skipping")

    return results


def save_digest_to_file(digest: DailyDigest) -> None:
    """保存日报到本地 JSON 文件（最多保留7天）"""
    import json

    filepath = os.getenv("HISTORY_FILE", "/tmp/daily_digest_history.json")

    try:
        with open(filepath, "r") as f:
            history = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        history = []

    history.insert(0, digest.model_dump())
    history = history[:7]

    with open(filepath, "w") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)

    print(f"[Push] Digest saved to {filepath}")
