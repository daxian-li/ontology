'use client'

import Link from 'next/link'
import { usePathname } from 'next/navigation'
import { cn } from '@/lib/utils'
import { MessageSquare, CheckSquare, GitGraph, ListChecks, Settings } from 'lucide-react'

const navItems = [
  { href: '/dashboard', label: '对话', icon: MessageSquare },
  { href: '/review', label: '审核', icon: CheckSquare },
  { href: '/knowledge', label: '本体管理', icon: GitGraph },
  { href: '/actions', label: '行动指引', icon: ListChecks },
  { href: '/settings', label: '设置', icon: Settings },
]

export default function Sidebar() {
  const pathname = usePathname()

  return (
    <aside className="w-56 h-screen border-r border-slate-200 bg-white flex flex-col shrink-0">
      <div className="h-14 flex items-center px-4 border-b border-slate-200">
        <span className="text-lg font-bold text-primary">源策 YCA</span>
      </div>

      <nav className="flex-1 p-3 space-y-1">
        {navItems.map(({ href, label, icon: Icon }) => (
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
        <p className="text-xs text-slate-400">V0.1 MVP</p>
      </div>
    </aside>
  )
}
