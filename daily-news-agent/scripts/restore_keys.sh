#!/bin/bash
# 恢复 API 密钥（首次 clone 后运行一次即可）
# 使用方式: bash scripts/restore_keys.sh

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ENV_FILE="$SCRIPT_DIR/backend/.env"

cat > "$ENV_FILE" << 'ENVEOF'
# ==============================
# 每日时政推送 Agent 配置
# ==============================

# --- LLM 分析（MiniMax MiniMax-M2.7）---
LLM_PROVIDER=minimax
LLM_MODEL=MiniMax-M2.7
SILICONFLOW_API_KEY=sk-cp-FJWOJ-fAmPxOrrXQyHLhZvMIDfBR5RIn8n3iHfqB00BpowDzVUNU9ww2ehmHh7on22SiVnYozEnhPIUJpLAXi519YrhD3InseElcc2df-lYIXW1HJS0Yr5I

# 是否启用 LLM 分析（默认关闭）
USE_LLM_ANALYSIS=false

# --- 推送通道配置 ---
PUSH_CHANNEL=pushplus

# PushPlus（微信推送）
PUSHPLUS_TOKEN=3c41447bf1e249e9a94612f2f8518d80

# Server酱（微信推送）
SERVERCHAN_SCKEY=your_sckey_here

# 飞书 Webhook
FEISHU_WEBHOOK_URL=https://open.feishu.cn/open-apis/bot/v2/hook/xxx

# 邮件 SMTP
EMAIL_SMTP_HOST=smtp.qq.com
EMAIL_SMTP_PORT=587
EMAIL_USERNAME=your_email@qq.com
EMAIL_PASSWORD=your_smtp授权码

HISTORY_FILE=/tmp/daily_digest_history.json
PORT=8000
ENVEOF

echo "✅ 密钥已恢复至 $ENV_FILE"
