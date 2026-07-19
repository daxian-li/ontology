'use client'

import Link from 'next/link'
import { usePathname } from 'next/navigation'
import { cn } from '@/lib/utils'
import { Inbox, Lightbulb, ArrowLeft } from 'lucide-react'

const adminNav = [
  { href: '/admin/inbox', label: '采集收件箱', icon: Inbox },
  { href: '/admin/improvements', label: '改进建议', icon: Lightbulb },
]

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname()

  return (
    <div className="flex h-screen">
      <aside className="w-56 h-screen border-r border-slate-200 bg-white flex flex-col shrink-0">
        <div className="h-14 flex items-center px-4 border-b border-slate-200">
          <span className="text-lg font-bold text-slate-700">内容管理</span>
        </div>

        <nav className="flex-1 p-3 space-y-1">
          {adminNav.map(({ href, label, icon: Icon }) => (
            <Link
              key={href}
              href={href}
              className={cn(
                'flex items-center gap-3 px-3 py-2 rounded-lg text-sm transition-colors',
                pathname.startsWith(href)
                  ? 'bg-primary-light text-primary font-medium'
                  : 'text-slate-600 hover:bg-slate-100',
              )}
            >
              <Icon className="w-4 h-4" />
              {label}
            </Link>
          ))}
        </nav>

        <div className="p-3 border-t border-slate-200">
          <Link
            href="/dashboard"
            className="flex items-center gap-2 text-xs text-slate-400 hover:text-primary transition-colors"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            返回源策 YCA
          </Link>
        </div>
      </aside>

      <main className="flex-1 overflow-auto">{children}</main>
    </div>
  )
}
