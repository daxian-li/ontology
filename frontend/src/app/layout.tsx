import type { Metadata } from 'next'
import './globals.css'

export const metadata: Metadata = {
  title: '源策 YCA — 你的财税决策顾问',
  description: '本体驱动的企业决策Agent，帮每家企业从自己的原料中提炼和建设自己的本体层',
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="zh-CN">
      <body className="min-h-screen bg-slate-50 antialiased font-sans">
        {children}
      </body>
    </html>
  )
}
