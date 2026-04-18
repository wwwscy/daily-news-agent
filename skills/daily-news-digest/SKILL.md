---
name: daily-news-digest
description: 每日时政推送完整工作流。当用户要求"生成日报"、"推送时政新闻"、"抓取RSS新闻"、"分析考试相关度"、"生成本地日报"时使用此skill。包含已验证的项目路径、RSS数据源、代理解决方案(LangGraph/FastAPI/Next.js架构)。
---

# Daily News Digest Skill

## 项目位置
`/Users/sunchengyu/Documents/openclow/workspace/daily-news-agent/`

## 快速使用

### 启动服务
```bash
cd /Users/sunchengyu/Documents/openclow/workspace/daily-news-agent
PYTHONPATH=/Users/sunchengyu/Documents/openclow/workspace/daily-news-agent \
  python3 -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

### 生成日报
```bash
curl "http://127.0.0.1:8000/api/digest/generate?exam_type=%E5%9B%BD%E8%80%83"
```

### 推送日报
```bash
curl -X POST "http://127.0.0.1:8000/api/push" \
  -H "Content-Type: application/json" \
  -d '{"exam_type":"国考","push_channel":"serverchan"}'
```

## 核心逻辑

### Agent 流程 (LangGraph)
```
fetch_news → filter_news → analyze_exam_relevance → generate_digest
```

**关键**: `USE_LLM_ANALYSIS=false`（默认）走规则分析器，0.5s 完成；`=true` 走 LLM，可能 30-60s

### RSS 抓取（curl subprocess 方案）
```python
result = subprocess.run(
    ['curl', '-s', '--max-time', '12', '-L', '-A', 'Mozilla/5.0', url],
    capture_output=True, text=True
)
feed = feedparser.parse(result.stdout)
```
**原因**: httpx/urllib 在此机器上走不了代理，只有 curl 可以

### 考试关键词（规则分析器）
- 高频考点: 习近平/李强/丁薛祥/国常会/中央/全国人大/东部战区
- 政策相关: 政策/意见/通知/规划/纲要/方案
- 考公热词: 习近平/中央/国常会/全国人大（权重 0.8-0.9）

### 推送通道
- **Server酱**: `https://sctapi.ftqq.com/{SCKEY}.send?title=...&desp=...`
- **飞书**: `FEISHU_WEBHOOK_URL` (飞书群机器人)
- **邮件**: SMTP (`EMAIL_SMTP_HOST/PORT/USERNAME/PASSWORD/TO`)

## 环境变量 (.env)
```
SILICONFLOW_API_KEY=sk-cp-xxx    # API key
LLM_PROVIDER=minimax             # minimax / siliconflow
LLM_MODEL=MiniMax-M2.7
USE_LLM_ANALYSIS=false           # 默认规则分析器
PUSH_CHANNEL=serverchan
SERVERCHAN_SCKEY=xxx
HISTORY_FILE=/tmp/daily_digest_history.json
```

## 已知坑（必读）
1. **httpx/urllib 不走代理**: 必须用 `subprocess + curl`
2. **MiniMax-M2.7 是推理模型**: 慢(60s+)，默认关闭；开了会卡死
3. **URL 中文要 encode**: `%E5%9B%BD%E8%80%83` 否则 400
4. **main.py 要 load_dotenv**: 否则 .env 不生效

## 参考文档
详细项目信息、RSS源、错误码、推送API格式见 `references/project-reference.md`
