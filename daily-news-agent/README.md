# 📅 每日时政推送

> AI 自动整理每日时政，用考公视角提炼要点，每天 7:30 推送到手边。

## 功能特性

- 📡 **实时抓取** — 并行抓取 5+ RSS 源（中新闻、36氪），0.5 秒完成
- 🧠 **智能分析** — 规则 + LLM 双模式判断考试相关度（🔴高频考点/🟡政策解读/📌可能出题角度）
- 🔴 **热点提炼** — 自动标注习近平/国常会/全国人大等高频考点
- 📤 **多通道推送** — Server酱（微信）/ 飞书 / 邮件
- ⏰ **定时推送** — 每天 7:30 自动生成并推送（cron 调度）
- 📊 **流式生成** — 前端实时显示抓取→分析→生成进度
- 📋 **一键复制** — Markdown 格式一键复制到剪贴板

## 快速开始

### 1. 安装依赖

```bash
cd backend
pip install -r requirements.txt
```

### 2. 配置环境变量

```bash
cp backend/.env.example backend/.env
# 编辑 backend/.env 填入你的配置
```

### 3. 启动后端

```bash
cd backend
PYTHONPATH=$(pwd) python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

### 4. 启动前端

```bash
cd frontend
npm install
npm run dev
```

打开 http://localhost:3000

## 配置说明

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `SILICONFLOW_API_KEY` | MiniMax 或 SiliconFlow API Key | — |
| `LLM_PROVIDER` | `minimax` 或 `siliconflow` | `minimax` |
| `LLM_MODEL` | 模型名 | `MiniMax-M2.7` |
| `USE_LLM_ANALYSIS` | 是否启用 LLM 分析（默认关闭） | `false` |
| `PUSH_CHANNEL` | `serverchan` / `feishu` / `email` | `serverchan` |
| `SERVERCHAN_SCKEY` | Server酱 SCKEY | — |
| `FEISHU_WEBHOOK_URL` | 飞书群机器人 Webhook | — |
| `EMAIL_SMTP_*` | 邮件 SMTP 配置 | — |

### Server酱配置（推荐，免费）

1. 打开 [serverchan.fun](https://serverchan.fun) 注册
2. 登录 → 推送管理 → 绑定微信
3. 复制 SCKEY，填入 `SERVERCHAN_SCKEY`

## 定时推送

每天 7:30（Asia/Shanghai）自动生成并推送。可在 OpenClaw 控制台查看/管理 cron 任务。

```bash
# 手动触发推送
curl -X POST http://127.0.0.1:8000/api/push
```

## API 接口

| 接口 | 说明 |
|------|------|
| `GET /api/digest/stream?exam_type=国考` | **流式生成日报**（SSE） |
| `GET /api/digest/generate?exam_type=国考` | 同步生成日报 |
| `GET /api/digest/today` | 获取今日日报 |
| `GET /api/digest/history?limit=7` | 获取历史日报 |
| `GET /api/digest/{date}` | 获取指定日期日报 |
| `POST /api/push` | 生成并推送日报 |
| `GET /api/prefs` | 获取用户设置 |
| `POST /api/prefs` | 更新用户设置 |

## 技术栈

- **Agent**: LangGraph (StateGraph, ReAct)
- **后端**: FastAPI + Python 3.13
- **前端**: Next.js + TailwindCSS + TypeScript
- **LLM**: MiniMax M2.7 / SiliconFlow DeepSeek
- **数据源**: 中新网 RSS + 36氪 RSS
