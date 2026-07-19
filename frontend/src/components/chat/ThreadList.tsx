'use client'

import { cn } from '@/lib/utils'
import { MessageSquare, Trash2 } from 'lucide-react'

interface Thread {
  id: string
  title: string
  lastMessage: string
  updatedAt: string
}

interface ThreadListProps {
  threads: Thread[]
  activeId?: string
  onSelect: (id: string) => void
  onDelete: (id: string) => void
  onNew: () => void
  className?: string
}

export function ThreadList({ threads, activeId, onSelect, onDelete, onNew, className }: ThreadListProps) {
  return (
    <div className={cn('flex flex-col h-full', className)}>
      <div className="p-3 border-b border-slate-200">
        <button
          onClick={onNew}
          className="w-full py-2 text-sm font-medium text-primary border border-primary rounded-lg hover:bg-primary-light transition-colors"
        >
          + 新建对话
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-2 space-y-1">
        {threads.length === 0 ? (
          <div className="text-center py-8">
            <MessageSquare className="w-6 h-6 text-slate-300 mx-auto mb-2" />
            <p className="text-xs text-slate-400">还没有对话记录</p>
          </div>
        ) : (
          threads.map(t => (
            <button
              key={t.id}
              onClick={() => onSelect(t.id)}
              className={cn(
                'w-full text-left p-3 rounded-lg group transition-colors',
                activeId === t.id
                  ? 'bg-primary-light text-primary'
                  : 'text-slate-700 hover:bg-slate-50',
              )}
            >
              <div className="flex items-start justify-between">
                <span className="text-sm font-medium truncate flex-1">{t.title}</span>
                <button
                  onClick={(e) => { e.stopPropagation(); onDelete(t.id) }}
                  className="opacity-0 group-hover:opacity-100 p-0.5 text-slate-400 hover:text-danger transition-all"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
              <p className="text-xs text-slate-500 mt-0.5 truncate">{t.lastMessage}</p>
              <p className="text-xs text-slate-400 mt-0.5">{t.updatedAt}</p>
            </button>
          ))
        )}
      </div>
    </div>
  )
}
