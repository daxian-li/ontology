'use client'

import { useEffect, useState } from 'react'
import ActionsLayout from '@/components/actions/ActionsLayout'
import { Action } from '@/types/api'
import { Skeleton } from '@/components/ui/Skeleton'
import { EmptyState } from '@/components/ui/EmptyState'
import { AlertCircle } from 'lucide-react'

const SKELETON_ITEMS = Array.from({ length: 6 }, (_, i) => i)

export default function ActionsPage() {
  const [actions, setActions] = useState<Action[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  const fetchActions = async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await fetch('/api/actions')
      if (!res.ok) throw new Error('加载失败')
      const json = await res.json()
      setActions(json.data || [])
    } catch (e) {
      setError(e instanceof Error ? e.message : '未知错误')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchActions()
  }, [])

  // Loading state
  if (loading) {
    return (
      <div className="max-w-6xl mx-auto p-6">
        <h1 className="text-xl font-bold text-slate-900 mb-6">行动指引</h1>
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {SKELETON_ITEMS.map((i) => (
            <div key={i} className="space-y-3">
              <Skeleton className="h-6 w-24" />
              <Skeleton className="h-32 w-full" />
            </div>
          ))}
        </div>
      </div>
    )
  }

  // Error state
  if (error) {
    return (
      <div className="max-w-6xl mx-auto p-6">
        <h1 className="text-xl font-bold text-slate-900 mb-6">行动指引</h1>
        <EmptyState
          icon={<AlertCircle className="w-8 h-8 text-red-400" />}
          title="加载失败"
          description={error}
          action={
            <button
              onClick={fetchActions}
              className="px-4 py-2 text-sm bg-primary text-white rounded-lg hover:bg-primary/90"
            >
              重试
            </button>
          }
        />
      </div>
    )
  }

  // Empty state
  if (!actions || actions.length === 0) {
    return (
      <div className="max-w-6xl mx-auto p-6">
        <h1 className="text-xl font-bold text-slate-900 mb-6">行动指引</h1>
        <EmptyState
          title="暂无行动指引数据"
          description="行动指引数据将在本体知识库建设完善后自动生成，为每个业务判断提供操作步骤指引。"
        />
      </div>
    )
  }

  // Data state
  return (
    <div className="max-w-6xl mx-auto p-6">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-xl font-bold text-slate-900">行动指引</h1>
          <p className="text-sm text-slate-500 mt-1">
            基于本体知识库的结构化操作指南，告诉您每项判断后该做什么
          </p>
        </div>
        <span className="text-sm text-slate-400">{actions.length} 条指引</span>
      </div>
      <ActionsLayout actions={actions} />
    </div>
  )
}
