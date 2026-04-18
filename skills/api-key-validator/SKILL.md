---
name: api-key-validator
description: 验证 API Key 是否有效、模型是否支持、响应速度是否合适。在用户给出 API key 时、接入新的 LLM API 时、或需要测试 API key 时使用。防止无效 key 或推理模型拖死整个 pipeline。
---

# API Key Validator Skill

## 核心原则

**先小规模测试，再上完整 pipeline**。今天就是因为没先测 MiniMax M2.7 直接上了完整 LangGraph pipeline，导致 3 次卡死重启。

## 标准化验证流程

### Step 1: 小规模探测（5 tokens，5-10s 超时）
用目标模型发一个最小请求，检查：
- HTTP status
- 响应体 error / base_resp.status_code
- choices 是否有内容
- 响应时间

### Step 2: 判断结果
```
✅ 可用: 200 + choices 有内容 + <15s
⚠️ 慢速: 200 + choices 有内容 + >30s (推理模型，不适合API场景)
❌ 失败: 401/403/404 → key 无效
         2061 → plan 不支持该模型
         超时 → 模型不支持/网络问题
```

### Step 3: 告知用户
告诉用户 key 是否可用、速度如何、推荐用法。

## 各平台测试命令

### MiniMax
```python
resp = httpx.post(
    "https://api.minimax.chat/v1/text/chatcompletion_v2",
    headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    json={"model": "abab6.5s-chat", "messages": [{"role": "user", "content": "hi"}], "max_tokens": 5},
    timeout=15,
)
d = resp.json()
base = d.get("base_resp", {})
# status_code=0 → 成功
# status_code=2061 → plan不支持该模型
# status_code=1002 → key无效
```

### SiliconFlow
```python
resp = httpx.post(
    "https://api.siliconflow.cn/v1/chat/completions",
    headers={"Authorization": f"Bearer {key}"},
    json={"model": "deepseek-ai/DeepSeek-V3", "messages": [{"role": "user", "content": "hi"}], "max_tokens": 5},
    timeout=15,
)
# 200 + choices → 成功
# 401 → key无效
```

## 推理模型识别
以下迹象表明是推理模型（**不适合需要快速响应的场景**）：
1. 响应 `content` 为空，要读 `reasoning_content`
2. 单次请求 >30s
3. 模型名含 M2/M3/M4 或 "reasoning"

**策略**：推理模型只用于深度分析任务，不做 pipeline 阻塞节点。

## 参考文档
完整错误码、平台差异、验证脚本模板见 `references/validation-reference.md`
