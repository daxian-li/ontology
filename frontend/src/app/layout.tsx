import type { Metadata } from 'next'
import './globals.css'

export const metadata: Metadata = {
  title: '{{项目名称}}',
  description: '{{项目描述}}',
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="zh-CN">
      <body className="min-h-screen bg-slate-50 antialiased">
        {children}
      </body>
    </html>
  )
}
