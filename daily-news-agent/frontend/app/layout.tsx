import type { Metadata } from 'next'
import './globals.css'

export const metadata: Metadata = {
  title: '每日时政 | 考公人的新闻过滤器',
  description: 'AI 自动整理每日时政，用考公视角提炼要点，每天推送到手边',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="zh-CN">
      <body className="min-h-screen bg-slate-50">{children}</body>
    </html>
  )
}
