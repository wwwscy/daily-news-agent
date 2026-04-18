# API Key 验证参考

## 通用原则
1. **先小规模测试，再上完整pipeline**：防止 key 无效或模型不适合导致卡死
2. **测3件事**：认证是否通过、模型是否支持、响应格式是否正确
3. **超时设置**：对话模型 15-30s，推理模型 60-180s

## 各平台测试方法

### MiniMax
```python
import httpx

key = "sk-cp-xxx"
# 测试 endpoint
url = "https://api.minimax.chat/v1/text/chatcompletion_v2"
resp = httpx.post(url, headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    json={"model": "abab6.5s-chat", "messages": [{"role": "user", "content": "hi"}], "max_tokens": 5},
    timeout=15)
d = resp.json()
# 检查 base_resp.status_code == 0 表示成功
# status_code == 2061 表示 plan 不支持该模型
# status_code == 1002 表示 key 无效
```

**MiniMax 模型分级**:
- 推理模型（慢，不适合API）: `MiniMax-M2.7`
- 对话模型（快，推荐）: `abab6.5s-chat`, `abab5.5-chat`

**常见错误**:
- 2061: "your current token plan not support model" → 账号套餐不支持该模型
- 1002: "invalid api key" → key 错误

### SiliconFlow
```python
import httpx
resp = httpx.post("https://api.siliconflow.cn/v1/chat/completions",
    headers={"Authorization": f"Bearer {key}"},
    json={"model": "deepseek-ai/DeepSeek-V3", "messages": [{"role": "user", "content": "hi"}], "max_tokens": 5},
    timeout=15)
# 200 OK + choices 有内容 = 成功
# 401 = key 无效
```

### OpenAI
```python
import httpx
resp = httpx.post("https://api.openai.com/v1/chat/completions",
    headers={"Authorization": f"Bearer {key}"},
    json={"model": "gpt-4o-mini", "messages": [{"role": "user", "content": "hi"}], "max_tokens": 5},
    timeout=15)
```

## 推理模型判断
推理模型（Reasoning Model）特征：
- 响应 `content` 经常为空，要读 `reasoning_content`
- 生成长篇内部推理后才出结果，耗时 15-90s
- 适合：复杂推理、深度分析
- 不适合：快速API响应场景

**经验判断**：
- 模型名含 "reasoning"、"think"、"M2" 等 → 大概率推理模型
- 实际测一次，超过 30s 没返回 → 很可能是推理模型

## 快速验证脚本模板
```python
def validate_api_key(key: str, provider: str, model: str) -> dict:
    """返回 {"ok": bool, "reason": str, "speed": str}"""
    # 1. 发一个最小请求 (5-10 tokens)
    # 2. 计时
    # 3. 检查 status_code + choices
    # 4. 超过 30s → 标记为 slow
    pass
```
