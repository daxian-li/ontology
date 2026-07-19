'use client'

import { useEffect, useState } from 'react'
import { Card, CardContent } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { Skeleton } from '@/components/ui/Skeleton'
import { EmptyState } from '@/components/ui/EmptyState'
import { AlertCircle, Lightbulb, Filter, Check, X, Clock, Eye, ChevronDown, ChevronUp } from 'lucide-react'

interface Suggestion {
  id: string
  title: string
  description: string
  level: string
  source: string
  module: string
  status: string
  date: string
  version: string
}

const LEVEL_CONFIG: Record<string, { label: string; color: string }> = {
  'L0 架构级': { label: 'L0 架构', color: 'border-red-400 bg-red-50' },
  'L1 设计级': { label: 'L1 设计', color: 'border-amber-400 bg-amber-50' },
  'L2 增强级': { label: 'L2 增强', color: 'border-blue-400 bg-blue-50' },
  'L3 参考级': { label: 'L3 参考', color: 'border-slate-400 bg-slate-50' },
}

const STATUS_MAP: Record<string, { variant: 'success' | 'warning' | 'danger' | 'info' | 'default'; label: string; icon: React.ReactNode }> = {
  '✅ 已采纳': { variant: 'success', label: '已采纳', icon: <Check className="w-3 h-3" /> },
  '🔍 评估中': { variant: 'warning', label: '评估中', icon: <Eye className="w-3 h-3" /> },
  '⏳ 观望中': { variant: 'info', label: '观望中', icon: <Clock className="w-3 h-3" /> },
  '❌ 已拒绝': { variant: 'danger', label: '已拒绝', icon: <X className="w-3 h-3" /> },
  '🏁 已实现': { variant: 'success', label: '已实现', icon: <Check className="w-3 h-3" /> },
}

const SKELETON_ITEMS = Array.from({ length: 6 }, (_, i) => i)

export default function AdminImprovementsPage() {
  const [suggestions, setSuggestions] = useState<Suggestion[]>([])
  const [stats, setStats] = useState<Record<string, any>>({})
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [levelFilter, setLevelFilter] = useState<string | null>(null)
  const [statusFilter, setStatusFilter] = useState<string | null>(null)
  const [expandedId, setExpandedId] = useState<string | null>(null)

  const fetchImprovements = async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await fetch('/api/improvements')
      if (!res.ok) throw new Error('加载失败')
      const json = await res.json()
      setSuggestions(json.suggestions || [])
      setStats(json.stats || {})
    } catch (e) {
      setError(e instanceof Error ? e.message : '未知错误')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchImprovements() }, [])

  const levels = Array.from(new Set(suggestions.map(s => s.level)))
  const statuses = Array.from(new Set(suggestions.map(s => s.status)))

  const filtered = suggestions.filter(s => {
    if (levelFilter && s.level !== levelFilter) return false
    if (statusFilter && s.status !== statusFilter) return false
    return true
  })

  if (loading) {
    return (
      <div className="max-w-5xl mx-auto p-6">
        <h1 className="text-xl font-bold text-slate-900 mb-6">改进建议</h1>
        <div className="space-y-3">{SKELETON_ITEMS.map((i) => <Skeleton key={i} className="h-20 w-full" />)}</div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="max-w-5xl mx-auto p-6">
        <h1 className="text-xl font-bold text-slate-900 mb-6">改进建议</h1>
        <EmptyState
          icon={<AlertCircle className="w-8 h-8 text-red-400" />}
          title="加载失败" description={error}
          action={<button onClick={fetchImprovements} className="px-4 py-2 text-sm bg-primary text-white rounded-lg hover:bg-primary/90">重试</button>}
        />
      </div>
    )
  }

  return (
    <div className="max-w-5xl mx-auto p-6">
      <div className="flex items-center justify-between mb-4">
        <div>
          <h1 className="text-xl font-bold text-slate-900 flex items-center gap-2">
            <Lightbulb className="w-5 h-5 text-amber-500" />改进建议
          </h1>
          <p className="text-sm text-slate-500 mt-1">从行业文章中提炼的改进建议，25 条 (L0×8 / L1×10 / L2×5 / L3×1)</p>
        </div>
        <span className="text-sm text-slate-400">{filtered.length}/{suggestions.length} 条</span>
      </div>

      {/* 筛选栏 */}
      <div className="flex items-center gap-4 mb-4 p-3 bg-slate-50 rounded-lg">
        <Filter className="w-4 h-4 text-slate-400" />
        <div className="flex items-center gap-2">
          <span className="text-xs text-slate-500">级别:</span>
          {levels.map(l => (
            <button
              key={l}
              onClick={() => setLevelFilter(levelFilter === l ? null : l)}
              className={`px-2.5 py-1 rounded-full text-xs font-medium transition-colors ${
                levelFilter === l ? 'bg-primary text-white' : 'bg-white text-slate-600 border border-slate-200 hover:border-primary/50'
              }`}
            >
              {LEVEL_CONFIG[l]?.label || l}
            </button>
          ))}
        </div>
        <div className="w-px h-5 bg-slate-200" />
        <div className="flex items-center gap-2">
          <span className="text-xs text-slate-500">状态:</span>
          {statuses.map(s => {
            const cfg = STATUS_MAP[s] || { variant: 'default' as const, label: s, icon: null }
            return (
              <button
                key={s}
                onClick={() => setStatusFilter(statusFilter === s ? null : s)}
                className={`px-2.5 py-1 rounded-full text-xs font-medium transition-colors flex items-center gap-1 ${
                  statusFilter === s ? 'bg-primary text-white' : 'bg-white text-slate-600 border border-slate-200 hover:border-primary/50'
                }`}
              >
                {cfg.icon}{cfg.label}
              </button>
            )
          })}
        </div>
        {(levelFilter || statusFilter) && (
          <button onClick={() => { setLevelFilter(null); setStatusFilter(null) }} className="text-xs text-primary hover:underline ml-auto">清除筛选</button>
        )}
      </div>

      {filtered.length === 0 ? (
        <EmptyState title="无匹配结果" description="尝试调整筛选条件" />
      ) : (
        <div className="space-y-2">
          {filtered.map(sug => {
            const levelCfg = LEVEL_CONFIG[sug.level] || { label: sug.level, color: 'border-slate-300' }
            const statusCfg = STATUS_MAP[sug.status] || { variant: 'default' as const, label: sug.status.replace(/^[^\s]+\s/, ''), icon: null }
            const isExpanded = expandedId === sug.id

            return (
              <Card key={sug.id} className={`border-l-4 ${levelCfg.color} hover:shadow-sm transition-shadow`}>
                <CardContent className="p-4">
                  <div className="flex items-start justify-between gap-3">
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 mb-1.5">
                        <span className="text-xs font-mono text-slate-400">{sug.id}</span>
                        <Badge variant="default" className="text-[10px]">{LEVEL_CONFIG[sug.level]?.label || sug.level}</Badge>
                        <h3
                          className="text-sm font-semibold text-slate-800 cursor-pointer hover:text-primary transition-colors"
                          onClick={() => setExpandedId(isExpanded ? null : sug.id)}
                        >{sug.title}</h3>
                      </div>
                      <div className="flex items-center gap-3 text-xs text-slate-500 mb-1">
                        <span>来源: {sug.source.replace('.md', '')}</span><span>·</span>
                        <span>模块: {sug.module}</span><span>·</span>
                        <span>{sug.date}</span>
                        {sug.version && <><span>·</span><span>版本: {sug.version}</span></>}
                      </div>
                      {isExpanded && (
                        <div className="mt-3 p-3 bg-slate-50 rounded-lg text-sm text-slate-600 leading-relaxed">{sug.description}</div>
                      )}
                    </div>
                    <div className="flex items-center gap-2 shrink-0">
                      <Badge variant={statusCfg.variant} className="flex items-center gap-1">{statusCfg.icon}{statusCfg.label}</Badge>
                      <button
                        onClick={() => setExpandedId(isExpanded ? null : sug.id)}
                        className="p-1 rounded hover:bg-slate-100 text-slate-400 transition-colors"
                      >
                        {isExpanded ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                      </button>
                    </div>
                  </div>
                </CardContent>
              </Card>
            )
          })}
        </div>
      )}
    </div>
  )
}
