'use client'

import { useState, useEffect } from 'react'

interface DigestItem {
  title: string
  summary: string
  exam_tag: string
  exam_reason: string
  exam_score: number
  category: string
  source: string
  url?: string
  link?: string
}

interface DigestData {
  date: string
  generated_at: string
  news_count: number
  items: DigestItem[]
  markdown: string
  hot_topics: string[]
  message?: string
}

type Stage = { stage: string; status: string; [k: string]: unknown }

const API = ''

export default function Home() {
  const [digest, setDigest] = useState<DigestData | null>(null)
  const [history, setHistory] = useState<{ date: string; news_count: number; generated_at: string }[]>([])
  const [loading, setLoading] = useState(false)
  const [tab, setTab] = useState<'today' | 'history' | 'settings'>('today')
  const [pushMsg, setPushMsg] = useState('')
  const [examType, setExamType] = useState('国考')
  const [feishuWebhook, setFeishuWebhook] = useState('')
  const [pushChannel, setPushChannel] = useState('pushplus')
  const [streamStage, setStreamStage] = useState<Stage | null>(null)
  const [progress, setProgress] = useState(0)

  const fetchDigest = async () => {
    setLoading(true)
    try {
      const r = await fetch(`${API}/api/digest/today`)
      const d = await r.json()
      setDigest(d)
    } catch { /* ignore */ }
    setLoading(false)
  }

  const fetchHistory = async () => {
    try {
      const r = await fetch(`${API}/api/digest/history`)
      const d = await r.json()
      setHistory(Array.isArray(d) ? d : [])
    } catch { /* ignore */ }
  }

  const generate = async () => {
    setLoading(true)
    setPushMsg('')
    setStreamStage(null)
    setProgress(0)
    try {
      const r = await fetch(`${API}/api/digest/stream?exam_type=${encodeURIComponent(examType)}`)
      const reader = r.body!.getReader()
      const decoder = new TextDecoder()

      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        const text = decoder.decode(value)
        for (const line of text.split('\n').filter(Boolean)) {
          try {
            const event = JSON.parse(line) as { stage: string; status: string } & Record<string, unknown>
            setStreamStage(event)

            // 进度条估算
            if (event.stage === 'fetch' && event.status === 'start') setProgress(10)
            if (event.stage === 'fetch' && event.status === 'done') setProgress(40)
            if (event.stage === 'analyze') setProgress(65)
            if (event.stage === 'generate') setProgress(85)
            if (event.stage === 'done') {
              setDigest(event.data as DigestData)
              setProgress(100)
              fetchHistory()
            }
          } catch { /* ignore parse errors */ }
        }
      }
    } catch { /* ignore */ }
    setLoading(false)
    setStreamStage(null)
  }

  const doPush = async () => {
    setLoading(true)
    setPushMsg('')
    try {
      // 直接用当前 state（已保存的值）
      const channel = pushChannel
      // 飞书 webhook 也从 state 取（已保存的）
      const webhook = feishuWebhook

      const params = new URLSearchParams()
      params.set('push_channel', channel)
      if (channel === 'feishu' && webhook) {
        params.set('feishu_webhook', webhook)
      }

      const r = await fetch(`${API}/api/push?${params}`, { method: 'POST' })
      const d = await r.json()
      setPushMsg(d.message || (d.pushed ? '✅ 推送成功' : '⚠️ 推送失败'))
    } catch {
      setPushMsg('❌ 推送失败')
    }
    setLoading(false)
  }

  useEffect(() => { fetchDigest(); fetchHistory() }, [])

  // 加载持久化的设置
  useEffect(() => {
    fetch(`${API}/api/prefs`)
      .then(r => r.json())
      .then(d => {
        if (d.feishu_webhook) setFeishuWebhook(d.feishu_webhook)
        if (d.exam_type) setExamType(d.exam_type)
        if (d.push_channel) setPushChannel(d.push_channel)
      })
      .catch(() => {})
  }, [])

  const tagColor = (tag: string) => {
    if (tag === '高频考点') return 'bg-red-100 text-red-700'
    if (tag === '可能出题角度') return 'bg-blue-100 text-blue-700'
    return 'bg-yellow-100 text-yellow-700'
  }

  const catEmoji = (cat: string) => {
    const m: Record<string, string> = {
      '时政': '🏛️', '政策': '📋', '经济': '💰',
      '科技': '💡', '国际': '🌍', '外交': '🤝', '综合': '📰',
    }
    return m[cat] || '📌'
  }

  const categories = ['时政', '政策', '经济', '国际', '外交', '科技', '综合']

  return (
    <div className="min-h-screen">
      {/* Header */}
      <header className="bg-white border-b border-gray-200 sticky top-0 z-10">
        <div className="max-w-4xl mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-xl font-bold text-gray-900">📅 每日时政</h1>
              <p className="text-xs text-gray-500 mt-0.5">考公人的新闻过滤器</p>
            </div>
            <div className="flex gap-2">
              <button onClick={generate} disabled={loading}
                className="px-4 py-2 bg-blue-600 text-white text-sm rounded-lg hover:bg-blue-700 disabled:opacity-50">
                {loading ? '🔄 生成中…' : '🔄 重新生成'}
              </button>
            </div>
          </div>
          <div className="flex gap-4 mt-4 border-t border-gray-100 pt-4">
            {[
              { key: 'today', label: '今日日报' },
              { key: 'history', label: '历史日报' },
              { key: 'settings', label: '推送配置' },
            ].map(t => (
              <button key={t.key} onClick={() => setTab(t.key as typeof tab)}
                className={`text-sm font-medium pb-1 border-b-2 ${
                  tab === t.key ? 'border-blue-600 text-blue-600' : 'border-transparent text-gray-500'
                }`}>
                {t.label}
              </button>
            ))}
          </div>

          {/* 流式进度条 */}
          {loading && streamStage && (
            <div className="mt-3 bg-blue-50 rounded-lg p-3 text-sm">
              <div className="flex items-center gap-2 mb-2">
                <span className="text-blue-600 font-medium">
                  {streamStage.stage === 'fetch' && '📡 抓取新闻中…'}
                  {streamStage.stage === 'analyze' && '🧠 分析考试相关度…'}
                  {streamStage.stage === 'generate' && '✍️ 生成日报中…'}
                  {streamStage.stage === 'done' && '✅ 生成完成'}
                </span>
                <span className="text-gray-400 text-xs ml-auto">
                  {streamStage.stage === 'fetch' && streamStage.source ? `${streamStage.source}…` : ''}
                </span>
              </div>
              <div className="w-full bg-blue-100 rounded-full h-1.5">
                <div className="bg-blue-600 h-1.5 rounded-full transition-all duration-500"
                  style={{ width: `${progress}%` }} />
              </div>
            </div>
          )}
        </div>
      </header>

      <main className="max-w-4xl mx-auto px-4 py-6">

        {/* ===== 今日日报 ===== */}
        {tab === 'today' && (
          <>
            {!digest?.date ? (
              <div className="text-center py-24 text-gray-400">
                {loading ? '正在生成…' : '暂无日报，请点击「重新生成」'}
              </div>
            ) : (
              <>
                {/* 概览栏 */}
                <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-4 mb-4">
                  <div className="flex items-center justify-between flex-wrap gap-3">
                    <div className="flex items-center gap-6">
                      <div className="text-center">
                        <div className="text-2xl font-bold text-blue-600">{digest.news_count}</div>
                        <div className="text-xs text-gray-500">条时政</div>
                      </div>
                      <div className="h-10 w-px bg-gray-200 hidden sm:block" />
                      <div className="text-center hidden sm:block">
                        <div className="text-2xl font-bold text-red-600">
                          {digest.items.filter((i: DigestItem) => i.exam_tag === '高频考点').length}
                        </div>
                        <div className="text-xs text-gray-500">高频考点</div>
                      </div>
                      <div className="h-10 w-px bg-gray-200 hidden sm:block" />
                      <div className="text-center">
                        <div className="text-sm font-medium text-gray-700">{digest.date}</div>
                        <div className="text-xs text-gray-400">
                          {new Date(digest.generated_at).toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })} 生成
                        </div>
                      </div>
                      {digest.hot_topics?.length > 0 && (
                        <>
                          <div className="h-10 w-px bg-gray-200 hidden sm:block" />
                          <div className="hidden sm:block">
                            <div className="text-xs text-gray-400 mb-1">🔥 热点</div>
                            <div className="flex gap-1 flex-wrap">
                              {digest.hot_topics.slice(0, 2).map((t, i) => (
                                <span key={i} className="text-xs bg-red-50 text-red-600 px-2 py-0.5 rounded-full font-medium truncate max-w-[140px]">
                                  {String(t).slice(0, 12)}
                                </span>
                              ))}
                            </div>
                          </div>
                        </>
                      )}
                    </div>
                    <div className="flex items-center gap-2">
                      {pushMsg && <span className="text-sm text-gray-600">{pushMsg}</span>}
                      {digest?.markdown && (
                        <button
                          onClick={() => {
                            navigator.clipboard.writeText(digest.markdown)
                            setPushMsg('📋 Markdown 已复制')
                            setTimeout(() => setPushMsg(''), 2500)
                          }}
                          className="px-4 py-2 bg-gray-100 text-gray-700 text-sm rounded-lg hover:bg-gray-200">
                          📋 复制
                        </button>
                      )}
                      <button onClick={doPush} disabled={loading}
                        className="px-4 py-2 bg-green-600 text-white text-sm rounded-lg hover:bg-green-700 disabled:opacity-50">
                        📤 推送微信
                      </button>
                    </div>
                  </div>
                </div>

                {/* 分类列表 */}
                <div className="space-y-4">
                  {categories.map(cat => {
                    const items = digest.items.filter((i: DigestItem) => i.category === cat)
                    if (!items.length) return null
                    return (
                      <div key={cat} className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
                        <div className="px-4 py-3 bg-gray-50 border-b border-gray-100 flex items-center gap-2">
                          <span className="text-lg">{catEmoji(cat)}</span>
                          <span className="font-semibold text-gray-800">{cat}</span>
                          <span className="text-xs text-gray-400 ml-auto">{items.length}条</span>
                        </div>
                        <div className="divide-y divide-gray-50">
                          {items.map((item: DigestItem, idx: number) => (
                            <div key={idx} className="px-4 py-3">
                              <div className="flex items-start gap-2 mb-1 flex-wrap">
                                <span className={`mt-0.5 px-2 py-0.5 rounded text-xs font-medium ${tagColor(item.exam_tag)}`}>
                                  {item.exam_tag}
                                </span>
                                <h3 className="font-medium text-gray-900 text-sm leading-snug flex-1">{item.title}</h3>
                              </div>
                              {item.summary && <p className="text-sm text-gray-600 mt-1">{item.summary}</p>}
                              {item.exam_reason && (
                                <div className="mt-2 text-xs text-blue-700 bg-blue-50 rounded-lg px-3 py-2">
                                  💬 {item.exam_reason}
                                </div>
                              )}
                              <div className="flex items-center gap-2 mt-2 text-xs text-gray-400 flex-wrap">
                                <span>{item.source}</span>
                                {(item.url || item.link) && (
                                  <a href={item.url || item.link} target="_blank" rel="noopener noreferrer"
                                    className="text-blue-500 hover:underline">查看原文 →</a>
                                )}
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    )
                  })}
                </div>
              </>
            )}
          </>
        )}

        {/* ===== 历史日报 ===== */}
        {tab === 'history' && (
          <>
            <h2 className="text-lg font-semibold text-gray-800 mb-4">历史日报</h2>
            {history.length > 0 ? (
              <div className="space-y-3">
                {history.map((h: { date: string; news_count: number; generated_at: string }) => (
                  <button key={h.date} onClick={async () => {
                    const r = await fetch(`${API}/api/digest/${h.date}`)
                    const d = await r.json()
                    if (d.date) { setDigest(d); setTab('today') }
                  }}
                    className="w-full text-left bg-white rounded-xl shadow-sm border border-gray-100 px-4 py-3 hover:shadow-md transition cursor-pointer">
                    <div className="flex items-center justify-between">
                      <div>
                        <div className="font-medium text-gray-900">{h.date}</div>
                        <div className="text-xs text-gray-400 mt-0.5">{h.news_count} 条时政</div>
                      </div>
                      <div className="text-xs text-gray-400">
                        {new Date(h.generated_at).toLocaleDateString('zh-CN')}
                      </div>
                    </div>
                  </button>
                ))}
              </div>
            ) : (
              <div className="text-center py-20 text-gray-400">暂无历史数据</div>
            )}
          </>
        )}

        {/* ===== 推送配置 ===== */}
        {tab === 'settings' && (
          <div className="max-w-lg space-y-6">

            {/* 考试类型 */}
            <div>
              <h2 className="text-lg font-semibold text-gray-800 mb-3">考试类型</h2>
              <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-4">
                <select value={examType} onChange={e => setExamType(e.target.value)}
                  className="w-full border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500">
                  <option value="国考">国考（中央机关）</option>
                  <option value="省考">省考（地方公务员）</option>
                  <option value="事业编">事业编（事业单位）</option>
                  <option value="文职">军队文职</option>
                </select>
              </div>
            </div>

            {/* 推送通道 */}
            <div>
              <h2 className="text-lg font-semibold text-gray-800 mb-3">推送通道</h2>
              <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-4 space-y-3">

                {/* PushPlus */}
                <div className={`rounded-lg p-4 ${pushChannel === 'pushplus' ? 'border-2 border-blue-400 bg-blue-50' : 'border border-gray-100 hover:bg-gray-50'}`}>
                  <div className="flex items-start gap-3">
                    <input type="radio" name="push_channel" value="pushplus"
                      checked={pushChannel === 'pushplus'}
                      onChange={e => setPushChannel(e.target.value)}
                      className="mt-1" />
                    <div className="flex-1">
                      <div className={`font-medium ${pushChannel === 'pushplus' ? 'text-blue-800' : 'text-gray-800'}`}>✅ PushPlus 微信推送（推荐）</div>
                      <div className={`text-xs mt-0.5 ${pushChannel === 'pushplus' ? 'text-blue-600' : 'text-gray-500'}`}>免费、扫码绑定微信、5分钟配置完成</div>
                    </div>
                  </div>
                  {pushChannel === 'pushplus' && (
                    <div className="mt-3 ml-7">
                      <label className="block text-xs font-medium text-blue-700 mb-1">PushPlus Token</label>
                      <input type="text" placeholder="登录 pushplus.plus → 复制你的 Token"
                        className="w-full border border-blue-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500" />
                      <div className="mt-2 text-xs text-blue-600 space-y-1">
                        <div><strong>配置步骤（3分钟）：</strong></div>
                        <div>1. 打开 <a href="https://www.pushplus.plus" target="_blank"
                          className="text-blue-700 underline font-medium">pushplus.plus</a> 注册账号（免费）</div>
                        <div>2. 微信搜索关注 <strong>「pushplus推送加」</strong> 公众号</div>
                        <div>3. 登录后进入「<strong>一对一消息</strong>」→ 复制 Token</div>
                        <div>4. 把 Token 填入配置，保存后即可推送</div>
                      </div>
                    </div>
                  )}
                </div>

                {/* Server酱 */}
                <div className={`rounded-lg p-4 ${pushChannel === 'serverchan' ? 'border-2 border-blue-400 bg-blue-50' : 'border border-gray-100 hover:bg-gray-50'}`}>
                  <div className="flex items-start gap-3">
                    <input type="radio" name="push_channel" value="serverchan"
                      checked={pushChannel === 'serverchan'}
                      onChange={e => setPushChannel(e.target.value)}
                      className="mt-1" />
                    <div className="flex-1">
                      <div className={`font-medium ${pushChannel === 'serverchan' ? 'text-blue-800' : 'text-gray-800'}`}>📱 Server酱推送</div>
                      <div className={`text-xs mt-0.5 ${pushChannel === 'serverchan' ? 'text-blue-600' : 'text-gray-500'}`}>免费、推送至微信（serverchan.fun）</div>
                    </div>
                  </div>
                  {pushChannel === 'serverchan' && (
                    <div className="mt-3 ml-7">
                      <label className="block text-xs font-medium text-blue-700 mb-1">SendKey</label>
                      <input type="text" placeholder="登录 serverchan.fun → 推送管理 → 获取 SCKEY"
                        className="w-full border border-blue-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500" />
                    </div>
                  )}
                </div>

                {/* 飞书 */}
                <div className={`rounded-lg p-4 ${pushChannel === 'feishu' ? 'border-2 border-blue-400 bg-blue-50' : 'border border-gray-100 hover:bg-gray-50'}`}>
                  <div className="flex items-start gap-3">
                    <input type="radio" name="push_channel" value="feishu"
                      checked={pushChannel === 'feishu'}
                      onChange={e => setPushChannel(e.target.value)}
                      className="mt-1" />
                    <div className="flex-1">
                      <div className={`font-medium ${pushChannel === 'feishu' ? 'text-blue-800' : 'text-gray-800'}`}>💬 飞书 Webhook</div>
                      <div className={`text-xs mt-0.5 ${pushChannel === 'feishu' ? 'text-blue-600' : 'text-gray-500'}`}>在飞书群添加自定义机器人，配置 Webhook 地址推送</div>
                    </div>
                  </div>
                  {pushChannel === 'feishu' && (
                    <div className="mt-3 ml-7">
                      <label className="block text-xs font-medium text-blue-700 mb-1">飞书 Webhook 地址</label>
                      <input
                        id="feishu_webhook_input"
                        type="text"
                        value={feishuWebhook}
                        onChange={e => setFeishuWebhook(e.target.value)}
                        placeholder="https://open.feishu.cn/open-apis/bot/v2/hook/xxx"
                        className="w-full border border-blue-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                      />
                      <div className="mt-2 text-xs text-blue-600 space-y-1">
                        <div><strong>配置步骤：</strong></div>
                        <div>1. 打开飞书群 → 点击群设置（右上角「...」）</div>
                        <div>2. → <strong>智能群助手</strong> → 添加机器人</div>
                        <div>3. → <strong>自定义机器人</strong>（Webhook）→ 复制地址</div>
                      </div>
                    </div>
                  )}
                </div>

                {/* 邮件 */}
                <div className={`rounded-lg p-4 ${pushChannel === 'email' ? 'border-2 border-blue-400 bg-blue-50' : 'border border-gray-100 hover:bg-gray-50'}`}>
                  <div className="flex items-start gap-3">
                    <input type="radio" name="push_channel" value="email"
                      checked={pushChannel === 'email'}
                      onChange={e => setPushChannel(e.target.value)}
                      className="mt-1" />
                    <div className="flex-1">
                      <div className={`font-medium ${pushChannel === 'email' ? 'text-blue-800' : 'text-gray-800'}`}>📧 邮件推送</div>
                      <div className={`text-xs mt-0.5 ${pushChannel === 'email' ? 'text-blue-600' : 'text-gray-500'}`}>配置 SMTP 邮箱服务器（QQ邮箱 / Gmail 等）</div>
                    </div>
                  </div>
                </div>

              </div>
            </div>

            {/* 环境变量配置说明 */}
            <div className="bg-gray-900 rounded-xl p-4 text-sm font-mono text-gray-100 space-y-1">
              <div className="text-gray-400 text-xs mb-2">// backend/.env 配置</div>
              <div><span className="text-green-400">PUSH_CHANNEL</span>=pushplus</div>
              <div><span className="text-green-400">PUSHPLUS_TOKEN</span>=你的Token</div>
              <div><span className="text-gray-500 text-xs">// 备选：serverchan / feishu / email</span></div>
              <div className="text-gray-500 text-xs mt-2">// LLM分析（可选，默认关闭）</div>
              <div><span className="text-green-400">SILICONFLOW_API_KEY</span>=sk-xxx</div>
            </div>

            {/* 操作按钮 */}
            <div className="flex gap-3">
              <button onClick={generate} disabled={loading}
                className="flex-1 py-3 bg-blue-600 text-white rounded-xl font-medium hover:bg-blue-700 disabled:opacity-50">
                生成日报
              </button>
              <button onClick={async () => {
                await fetch(`${API}/api/prefs`, {
                  method: 'POST',
                  headers: {'Content-Type': 'application/json'},
                  body: JSON.stringify({
                    exam_type: examType,
                    feishu_webhook: feishuWebhook,
                    push_channel: pushChannel,
                  }),
                })
                setPushMsg('✅ 设置已保存')
                setTimeout(() => setPushMsg(''), 2000)
              }} disabled={loading}
                className="flex-1 py-3 bg-gray-200 text-gray-700 rounded-xl font-medium hover:bg-gray-300 disabled:opacity-50">
                💾 保存设置
              </button>
              <button onClick={doPush} disabled={loading}
                className="flex-1 py-3 bg-green-600 text-white rounded-xl font-medium hover:bg-green-700 disabled:opacity-50">
                推送测试
              </button>
            </div>

            {pushMsg && (
              <div className="text-center text-sm text-gray-600 bg-blue-50 rounded-xl py-3">
                {pushMsg}
              </div>
            )}
          </div>
        )}

      </main>
    </div>
  )
}
