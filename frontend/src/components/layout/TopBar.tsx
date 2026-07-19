'use client'

import { User, LogOut } from 'lucide-react'
import { useAuth } from '@/hooks/useAuth'

export default function TopBar() {
  const { logout } = useAuth()

  return (
    <header className="h-14 border-b border-slate-200 bg-white flex items-center justify-between px-6 shrink-0">
      <div className="flex items-center gap-2">
        <span className="text-sm text-slate-500">你的财税决策顾问</span>
      </div>

      <div className="flex items-center gap-3">
        <button
          onClick={logout}
          className="flex items-center gap-1.5 text-sm text-slate-500 hover:text-slate-700 transition-colors"
        >
          <User className="w-4 h-4" />
          <span className="hidden sm:inline">演示用户</span>
          <LogOut className="w-3.5 h-3.5" />
        </button>
      </div>
    </header>
  )
}
