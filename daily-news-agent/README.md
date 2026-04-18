# 📅 每日时政推送 — 考公人的 AI 新闻过滤器

> AI 自动整理每日时政，用考公视角提炼要点，每天 7:30 推送到手边。
> 国考 / 省考 / 事业编 / 文职考生必备。

[![GitHub stars](https://img.shields.io/github/stars/wwwscy/daily-news-agent)](https://github.com/wwwscy/daily-news-agent)
[![Python](https://img.shields.io/badge/Python-3.13-blue)](https://www.python.org/)
[![LangGraph](https://img.shields.io/badge/LangGraph-ReAct-gree)](https://langchain.dev/)

---

## 效果截图

**日报生成页面** — 实时流式推送，热点自动标注考公相关度

![日报页面](docs/homepage.png)

**推送配置页面** — 支持 4 种推送通道，配置即持久化

![推送配置](docs/push-config.png)

---

## 功能特性

| 特性 | 说明 |
|------|------|
| 📡 **实时抓取** | 并行抓取 5+ RSS 源（中新闻、36氪），0.5 秒完成 |
| 🧠 **智能分析** | 规则 + LLM 双模式，标注 🔴高频考点 / 🟡政策解读 / 📌了解背景 |
| 🔴 **热点提炼** | 自动识别习近平/国常会/全国人大等高频考点 |
| 📤 **多通道推送** | 飞书机器人 / PushPlus微信 / Server酱 / 邮件 |
| ⏰ **定时推送** | 每天 7:30 自动生成并推送（cron 调度） |
| 📊 **流式生成** | 前端实时显示 抓取→分析→生成 进度条 |
| 📋 **一键复制** | Markdown 格式一键复制到剪贴板 |
| 💾 **配置持久化** | 推送渠道/Webhook 保存到本地，重启不丢失 |

---

## 快速开始

### 环境要求

- Python 3.11+
- Node.js 18+
- Mac / Linux / Windows

### 1. 克隆项目

```bash
git clone https://github.com/wwwscy/daily-news-agent.git
cd daily-news-agent
```

### 2. 恢复 API 密钥（首次运行）

```bash
bash scripts/restore_keys.sh
```

> 或手动配置：`cp backend/.env.example backend/.env`，然后编辑填入真实密钥

### 3. 启动后端

```bash
cd backend
pip install -r requirements.txt
PYTHONPATH=$(pwd) python -m uvicorn main:app --host 0.0.0.0 --port 8000
```

### 4. 启动前端

```bash
cd frontend
npm install
npm run dev
```

打开 http://localhost:3000

---

## 配置说明

### 环境变量（`backend/.env`）

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `SILICONFLOW_API_KEY` | MiniMax / SiliconFlow API Key | — |
| `LLM_PROVIDER` | `minimax` 或 `siliconflow` | `minimax` |
| `LLM_MODEL` | 模型名 | `MiniMax-M2.7` |
| `USE_LLM_ANALYSIS` | 是否启用 LLM 分析（默认关闭，速度更快） | `false` |
| `PUSH_CHANNEL` | `pushplus` / `serverchan` / `feishu` / `email` | `pushplus` |
| `PUSHPLUS_TOKEN` | PushPlus 微信推送 Token | — |
| `SERVERCHAN_SCKEY` | Server酱 SCKEY | — |
| `FEISHU_WEBHOOK_URL` | 飞书群机器人 Webhook | — |
| `EMAIL_SMTP_HOST/PORT/USERNAME/PASSWORD` | 邮件 SMTP 配置 | — |

---

## 推送渠道配置指南

### 方案一：飞书 Webhook（推荐，完全免费）

**适合**：已有飞书群的用户，3 分钟配置完成

1. 打开飞书群 → 点击右上角「...」→「设置」
2. → **智能群助手** → 添加机器人 → **自定义机器人**（Webhook）
3. 复制 Webhook 地址，粘贴到前端「推送配置」页面
4. 选择「💬 飞书 Webhook」→ 保存设置 → 推送测试

**优点**：完全免费，无需注册，无需实名认证，即开即用

---

### 方案二：PushPlus 微信推送（免费，需微信扫码绑定）

**适合**：想推送到微信的用户

1. 打开 [pushplus.plus](https://www.pushplus.plus) 注册账号
2. 微信搜索关注 **「pushplus推送加」** 公众号
3. 登录后进入「**一对一消息**」→ 复制 Token
4. 填入 `PUSHPLUS_TOKEN`，选择「PushPlus 微信推送」

**注意**：PushPlus 代发消息有频率限制，大规模使用可能需付费

---

### 方案三：Server酱（免费，推送到微信）

**适合**：微信 + serverchan.fun 用户

1. 打开 [serverchan.fun](https://serverchan.fun) 注册并绑定微信
2. 登录 → 推送管理 → 复制 **SCKEY**
3. 填入 `SERVERCHAN_SCKEY`，选择「Server酱推送」

---

### 方案四：邮件推送

配置 `EMAIL_SMTP_HOST/PORT/USERNAME/PASSWORD` 即可，支持 QQ 邮箱 / Gmail / 企业邮箱。

---

## 定时推送

每天 7:30（Asia/Shanghai）自动生成并推送。可用 OpenClaw cron 管理：

```bash
# 查看定时任务
openclaw cron list

# 手动触发推送
curl -X POST http://127.0.0.1:8000/api/push
```

---

## API 接口

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/digest/stream` | GET | **流式生成日报**（SSE，实时返回各阶段状态） |
| `/api/digest/generate` | GET | 同步生成日报 |
| `/api/digest/today` | GET | 获取今日日报 |
| `/api/digest/history` | GET | 获取历史日报（默认最近7天） |
| `/api/digest/{date}` | GET | 获取指定日期日报 |
| `/api/push` | POST | 生成并推送日报 |
| `/api/prefs` | GET/POST | 获取/更新用户设置 |

---

## 技术架构

```
                    ┌─────────────────┐
                    │   RSS Feeds     │
                    │ (中新/36氪等)   │
                    └────────┬────────┘
                             │ curl (绕过代理)
                    ┌────────▼────────┐
                    │  News Fetcher   │
                    │ (并行抓取+去重) │
                    └────────┬────────┘
                             │
                    ┌────────▼────────┐
                    │  News Analyzer  │◄─── USE_LLM_ANALYSIS=false
                    │  (规则分析)     │     时→ 规则分析 (0.5s)
                    └────────┬────────┘     否→ MiniMax API (30-60s)
                             │
                    ┌────────▼────────┐
                    │   Digest Gen    │
                    │  (Markdown生成) │
                    └────────┬────────┘
                             │
         ┌────────────────────┼────────────────────┐
         │                    │                    │
    ┌────▼────┐        ┌─────▼─────┐      ┌─────▼─────┐
    │  前端   │        │  PushPlus  │      │   飞书    │
    │(流式UI) │        │  (微信)    │      │ (机器人)  │
    └─────────┘        └───────────┘      └───────────┘
```

---

## 技术栈

- **Agent**: LangGraph (StateGraph, ReAct)
- **后端**: FastAPI + Python 3.13
- **前端**: Next.js 14 + TailwindCSS + TypeScript
- **LLM**: MiniMax M2.7（推理模型）/ SiliconFlow DeepSeek
- **数据源**: 中新网 RSS + 36氪 RSS
- **定时**: OpenClaw Cron

---

## 项目结构

```
daily-news-agent/
├── backend/
│   ├── main.py              # FastAPI 入口
│   ├── agent/
│   │   ├── graph.py         # LangGraph 工作流
│   │   ├── nodes.py         # 4 个 Agent 节点
│   │   └── state.py         # 状态定义
│   ├── services/
│   │   ├── news_fetcher.py  # RSS 抓取（curl 子进程）
│   │   ├── news_analyzer.py # 考公相关度分析
│   │   ├── stream_digest.py # SSE 流式生成
│   │   ├── push_service.py  # 多通道推送
│   │   └── prefs_service.py # 配置持久化
│   └── models/
│       └── schemas.py       # Pydantic 模型
├── frontend/
│   └── app/
│       └── page.tsx         # 主页面（含配置UI）
├── scripts/
│   └── restore_keys.sh     # 密钥恢复脚本
├── docs/
│   ├── homepage.png        # 日报页面截图
│   └── push-config.png     # 推送配置截图
└── README.md
```

---

## License

MIT
