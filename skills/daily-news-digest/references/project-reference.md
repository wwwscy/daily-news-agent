# 每日时政推送 - 项目参考

## 项目位置
`/Users/sunchengyu/Documents/openclow/workspace/daily-news-agent/`

## 技术架构
- **Agent框架**: LangGraph (StateGraph, 4节点: fetch→filter→analyze→generate)
- **后端**: FastAPI + uvicorn (端口 8000)
- **前端**: Next.js + TailwindCSS (端口 3000, 代理到 8000)
- **LLM**: MiniMax M2.7 (推理模型，慢) / 规则分析器 (快,默认)

## 核心文件
```
backend/
├── main.py                    # FastAPI 入口，load_dotenv 加载 .env
├── agent/
│   ├── graph.py              # LangGraph StateGraph 定义
│   ├── nodes.py              # 4个节点实现
│   └── state.py              # State TypedDict
├── services/
│   ├── news_fetcher.py       # RSS抓取（curl subprocess 避免代理问题）
│   ├── news_analyzer.py      # 规则分析器 + LLM 分析
│   ├── llm_client.py        # MiniMax + SiliconFlow 双支持
│   └── push_service.py       # 推送服务(Server酱/飞书/邮件)
└── .env                      # 配置文件
```

## RSS 数据源（亲测可用）
| 源 | URL | 条数/次 |
|----|-----|---------|
| 中新网-时政 | `https://www.chinanews.com.cn/rss/china.xml` | ~20 |
| 中新网-即时 | `https://www.chinanews.com.cn/rss/scroll-news.xml` | ~30 |
| 中新网-独家 | `https://www.chinanews.com.cn/rss/dxw.xml` | ~15 |
| 中新网-国际 | `https://www.chinanews.com.cn/rss/world.xml` | ~10 |
| 36氪 | `https://36kr.com/feed` | ~20 |

**curl subprocess 用法**（避免 httpx/urllib 代理失败）:
```python
result = subprocess.run(
    ['curl', '-s', '--max-time', '12', '-L', '-A', 'Mozilla/5.0', url],
    capture_output=True, text=True
)
import feedparser
feed = feedparser.parse(result.stdout)
```

## 推送通道
| 通道 | 配置key | API |
|------|---------|-----|
| Server酱（微信）| `SERVERCHAN_SCKEY` | `https://sctapi.ftqq.com/{sckey}.send?title=...&desp=...` |
| 飞书 | `FEISHU_WEBHOOK_URL` | 飞书群机器人 webhook |
| 邮件 | `EMAIL_*` (SMTP) | QQ邮箱等 |

## 环境变量
```
SILICONFLOW_API_KEY=sk-xxx       # MiniMax 或 SiliconFlow key
LLM_PROVIDER=minimax             # minimax / siliconflow
LLM_MODEL=MiniMax-M2.7          # 模型名
USE_LLM_ANALYSIS=false           # 默认false（规则分析器）
PUSH_CHANNEL=serverchan          # 推送通道
SERVERCHAN_SCKEY=xxx
HISTORY_FILE=/tmp/daily_digest_history.json
PORT=8000
```

## 考试相关关键词（规则分析器）
```python
HIGH_FREQ_KEYWORDS = [
    "习近平", "李强", "丁薛祥", "国常会", "中央",
    "十四届全国", "全国人大", "全国政协", "中办",
    "国务院", "中央军委", "东部战区", "南部战区",
]
POLICY_KEYWORDS = [
    "政策", "意见", "通知", "规划", "纲要", "方案",
    "推进", "部署", "召开", "主持", "出席", "签署",
]
EXAM_TAGS = {
    "高频考点": ["习近平", "中央", "国常会", "全国人大"],
    "政策解读": ["政策", "意见", "通知"],
    "可能出题角度": ["国际", "会议", "访问"],
}
```

## 已知坑
1. **httpx/urllib 出不去**: 必须用 `subprocess.run(['curl', ...])` 调用 curl
2. **MiniMax M2.7 是推理模型**: content 经常为空，要读 `reasoning_content`；速度慢(60-90s)，默认不启用
3. **推理模型不要做 API 场景**: 只做需要深度思考的任务
4. **URL编码**: 中文参数要 URL encode，否则 400 Bad Request
5. **dotenv**: main.py 顶部 `load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))`
