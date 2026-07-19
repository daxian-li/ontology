'use client'

import { useState, useMemo } from 'react'
import { Badge } from '@/components/ui/Badge'
import { cn } from '@/lib/utils'
import { Search, Hash, GitBranch, BookOpen } from 'lucide-react'

interface Concept {
  id: number
  label: string
  node_type: 'axiom' | 'theorem' | 'corollary'
  domain: string
  edge_count?: number
}

interface ConceptListProps {
  concepts: Concept[]
  onSelect: (id: number) => void
  selectedId?: number
  className?: string
}

const typeBadge = (type: string) => {
  const map: Record<string, { variant: 'danger' | 'info' | 'default'; label: string }> = {
    axiom: { variant: 'danger', label: '公理' },
    theorem: { variant: 'info', label: '定理' },
    corollary: { variant: 'default', label: '推论' },
  }
  const m = map[type] || { variant: 'default' as const, label: type }
  return <Badge variant={m.variant}>{m.label}</Badge>
}

export function ConceptList({ concepts, onSelect, selectedId, className }: ConceptListProps) {
  const [query, setQuery] = useState('')
  const [filterType, setFilterType] = useState<string>('all')

  const filtered = useMemo(() => {
    return concepts.filter(c => {
      if (query && !c.label.toLowerCase().includes(query.toLowerCase())) return false
      if (filterType !== 'all' && c.node_type !== filterType) return false
      return true
    })
  }, [concepts, query, filterType])

  return (
    <div className={cn('flex flex-col h-full', className)}>
      <div className="p-3 border-b border-slate-200 space-y-2">
        <div className="relative">
          <Search className="w-3.5 h-3.5 absolute left-2.5 top-1/2 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            placeholder="搜索概念..."
            value={query}
            onChange={e => setQuery(e.target.value)}
            className="w-full pl-8 pr-3 py-1.5 text-sm border rounded-md focus:outline-none focus:border-primary"
          />
        </div>
        <div className="flex gap-1">
          {['all', 'axiom', 'theorem', 'corollary'].map(t => (
            <button
              key={t}
              onClick={() => setFilterType(t)}
              className={cn(
                'px-2 py-0.5 text-xs rounded-full transition-colors',
                filterType === t ? 'bg-primary text-white' : 'text-slate-500 hover:bg-slate-100',
              )}
            >
              {t === 'all' ? '全部' : t === 'axiom' ? '公理' : t === 'theorem' ? '定理' : '推论'}
            </button>
          ))}
        </div>
        <p className="text-xs text-slate-400">{filtered.length} / {concepts.length} 个概念</p>
      </div>

      <div className="flex-1 overflow-y-auto p-2 space-y-1">
        {filtered.map(c => (
          <button
            key={c.id}
            onClick={() => onSelect(c.id)}
            className={cn(
              'w-full text-left p-3 rounded-lg transition-colors',
              selectedId === c.id
                ? 'bg-primary-light border border-primary/30'
                : 'hover:bg-slate-50 border border-transparent',
            )}
          >
            <div className="flex items-center gap-2">
              {typeBadge(c.node_type)}
              <span className="text-sm font-medium text-slate-800 truncate flex-1">{c.label}</span>
            </div>
            <div className="flex items-center gap-3 mt-1.5">
              <span className="text-xs text-slate-400 flex items-center gap-1">
                <BookOpen className="w-3 h-3" /> {c.domain}
              </span>
              {c.edge_count !== undefined && (
                <span className="text-xs text-slate-400 flex items-center gap-1">
                  <GitBranch className="w-3 h-3" /> {c.edge_count} 关系
                </span>
              )}
            </div>
          </button>
        ))}
      </div>
    </div>
  )
}
