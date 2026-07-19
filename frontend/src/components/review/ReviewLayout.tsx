'use client'

import { useState, useEffect } from 'react'
import { Button } from '@/components/ui/Button'
import { Badge } from '@/components/ui/Badge'
import { Card } from '@/components/ui/Card'
import { EmptyState } from '@/components/ui/EmptyState'
import { Skeleton } from '@/components/ui/Skeleton'
import { CandidateCard, SourcePanel, ArbitrationPanel, BatchToolbar } from '@/components/review/CandidateCard'
import { api } from '@/lib/api'
import { CheckSquare, Package } from 'lucide-react'

interface Candidate {
  id: number
  name: string
  entity_type: string
  confidence: number
  dual_status: 'match' | 'conflict' | 'partial'
  status: string
  source_span?: string
  model_a_output?: string
  model_b_output?: string
  chunk_id?: number
  source_file?: string
}

interface Batch {
  batch_id: string
  fact_count: number
  risk_tier: string
  status: string
  gates?: { V1: string; V2: string; V3: string; V4: string }
}

export function ReviewLayout() {
  const [batches, setBatches] = useState<Batch[]>([])
  const [candidates, setCandidates] = useState<Candidate[]>([])
  const [selectedId, setSelectedId] = useState<number | null>(null)
  const [selectedIds, setSelectedIds] = useState<Set<number>>(new Set())
  const [loading, setLoading] = useState(true)
  const [activeBatch, setActiveBatch] = useState<string | null>(null)

  useEffect(() => {
    loadBatches()
  }, [])

  useEffect(() => {
    if (activeBatch) loadCandidates(activeBatch)
  }, [activeBatch])

  async function loadBatches() {
    try {
      const data = await api.get<any>('/build/staging/batches')
      setBatches(data.batches || [])
      if (data.batches?.length > 0) setActiveBatch(data.batches[0].batch_id)
    } catch {
      // 后端未就绪时静默处理
    } finally {
      setLoading(false)
    }
  }

  async function loadCandidates(batchId: string) {
    setLoading(true)
    try {
      const data = await api.get<any>(`/build/staging/batch/${batchId}`)
      setCandidates(data.candidates || [])
    } catch {
      setCandidates([])
    } finally {
      setLoading(false)
    }
  }

  function toggleSelect(id: number) {
    const next = new Set(selectedIds)
    if (next.has(id)) next.delete(id)
    else next.add(id)
    setSelectedIds(next)
  }

  async function handleApprove(id: number) {
    try {
      await api.post(`/build/staging/batch/${activeBatch}/approve`, { candidate_id: id })
      setCandidates(prev => prev.map(c => c.id === id ? { ...c, status: 'approved' } : c))
    } catch { /* ignore */ }
  }

  async function handleReject(id: number) {
    try {
      await api.post(`/build/staging/batch/${activeBatch}/reject`, { candidate_id: id })
      setCandidates(prev => prev.map(c => c.id === id ? { ...c, status: 'rejected' } : c))
    } catch { /* ignore */ }
  }

  async function handleBatchApprove() {
    const ids = Array.from(selectedIds)
    for (let i = 0; i < ids.length; i++) {
      await handleApprove(ids[i])
    }
    setSelectedIds(new Set())
  }

  async function handleBatchReject() {
    const ids = Array.from(selectedIds)
    for (let i = 0; i < ids.length; i++) {
      await handleReject(ids[i])
    }
    setSelectedIds(new Set())
  }

  async function handlePublish() {
    try {
      await api.post(`/build/staging/publish/${activeBatch}`)
      loadBatches()
    } catch { /* ignore */ }
  }

  // 键盘快捷键
  useEffect(() => {
    function handleKeyboard(e: KeyboardEvent) {
      if (!selectedId) return
      const idx = candidates.findIndex(c => c.id === selectedId)
      if (idx < 0) return

      if (e.key === 'y' || e.key === 'Y') { handleApprove(selectedId) }
      else if (e.key === 'n' || e.key === 'N') { handleReject(selectedId) }
      else if (e.key === ' ') { e.preventDefault(); if (idx + 1 < candidates.length) setSelectedId(candidates[idx + 1].id) }
      else if (e.key === 'Enter') { if (idx + 1 < candidates.length) setSelectedId(candidates[idx + 1].id) }
    }
    window.addEventListener('keydown', handleKeyboard)
    return () => window.removeEventListener('keydown', handleKeyboard)
  }, [selectedId, candidates])

  const selected = candidates.find(c => c.id === selectedId)

  // 全审完状态判断
  const allReviewed = candidates.length > 0 && candidates.every(c => c.status === 'approved' || c.status === 'rejected')
  const reviewedCount = candidates.filter(c => c.status === 'approved' || c.status === 'rejected').length

  if (loading) {
    return (
      <div className="flex h-full">
        <aside className="w-60 border-r border-slate-200 p-4 space-y-2">
          <Skeleton className="h-8 w-full" />
          <Skeleton className="h-8 w-full" />
          <Skeleton className="h-8 w-full" />
        </aside>
        <main className="flex-1 p-6 space-y-3">
          <Skeleton className="h-40 w-full" />
          <Skeleton className="h-40 w-full" />
        </main>
      </div>
    )
  }

  if (allReviewed && candidates.length > 0) {
    return (
      <div className="flex h-full">
        <aside className="w-60 border-r border-slate-200 bg-white flex flex-col shrink-0">
          <div className="p-3 border-b border-slate-100">
            <h3 className="text-sm font-semibold text-slate-700 flex items-center gap-2">
              <Package className="w-4 h-4" /> 暂存批次
            </h3>
          </div>
          <div className="flex-1 overflow-y-auto p-2 space-y-1">
            {batches.map(b => (
              <button
                key={b.batch_id}
                onClick={() => setActiveBatch(b.batch_id)}
                className={`w-full text-left p-3 rounded-lg transition-colors ${
                  activeBatch === b.batch_id
                    ? 'bg-primary-light text-primary'
                    : 'hover:bg-slate-50 text-slate-700'
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="text-sm font-medium">批次 #{b.batch_id}</span>
                  <Badge variant={b.risk_tier === 'critical' ? 'danger' : b.risk_tier === 'high' ? 'warning' : 'default'}>
                    {b.risk_tier}
                  </Badge>
                </div>
                <div className="text-xs text-slate-500 mt-1">
                  {b.fact_count} 候选 · 风险: {b.risk_tier}
                </div>
              </button>
            ))}
          </div>
        </aside>
        <main className="flex-1 flex items-center justify-center p-6">
          <EmptyState
            icon={<CheckSquare className="w-8 h-8" />}
            title="本批次已全部审核完成"
            description={`${candidates.length} 个候选 · ${candidates.filter(c => c.status === 'approved').length} 通过 · ${candidates.filter(c => c.status === 'rejected').length} 拒绝`}
          />
        </main>
      </div>
    )
  }

  return (
    <div className="flex h-full">
      {/* 批次侧栏 */}
      <aside className="w-60 border-r border-slate-200 bg-white flex flex-col shrink-0">
        <div className="p-3 border-b border-slate-100">
          <h3 className="text-sm font-semibold text-slate-700 flex items-center gap-2">
            <Package className="w-4 h-4" /> 暂存批次
          </h3>
        </div>
        <div className="flex-1 overflow-y-auto p-2 space-y-1">
          {batches.length === 0 ? (
            <EmptyState icon={<Package className="w-6 h-6" />} title="暂无批次" description="上传文档后自动创建" />
          ) : (
            batches.map(b => (
              <button
                key={b.batch_id}
                onClick={() => setActiveBatch(b.batch_id)}
                className={`w-full text-left p-3 rounded-lg transition-colors ${
                  activeBatch === b.batch_id
                    ? 'bg-primary-light text-primary'
                    : 'hover:bg-slate-50 text-slate-700'
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="text-sm font-medium">批次 #{b.batch_id}</span>
                  <Badge variant={b.risk_tier === 'critical' ? 'danger' : b.risk_tier === 'high' ? 'warning' : 'default'}>
                    {b.risk_tier}
                  </Badge>
                </div>
                <div className="text-xs text-slate-500 mt-1">
                  {b.fact_count} 候选 · 风险: {b.risk_tier}
                </div>
              </button>
            ))
          )}
        </div>
      </aside>

      {/* 主区域 */}
      <div className="flex-1 flex flex-col min-w-0">
        {activeBatch && (
          <>
            <BatchToolbar
              selectedCount={selectedIds.size}
              totalCount={candidates.length}
              batchId={activeBatch}
              onApproveAll={handleBatchApprove}
              onRejectAll={handleBatchReject}
              onPublish={handlePublish}
            />
            {/* 审核进度条 */}
            <div className="px-4 py-1.5 bg-white border-b border-slate-100 flex items-center gap-3">
              <span className="text-xs text-slate-500">
                审核进度 {reviewedCount}/{candidates.length}
              </span>
              <div className="flex-1 h-1.5 bg-slate-100 rounded-full overflow-hidden max-w-xs">
                <div
                  className="h-full bg-primary rounded-full transition-all"
                  style={{ width: `${candidates.length > 0 ? (reviewedCount / candidates.length) * 100 : 0}%` }}
                />
              </div>
            </div>
            {/* 键盘快捷键提示 */}
            <div className="px-4 py-1 bg-slate-50 border-b border-slate-100 flex gap-4 text-xs text-slate-400">
              <span><kbd className="px-1 py-0.5 bg-white border rounded text-[10px] font-mono">Y</kbd> 确认</span>
              <span><kbd className="px-1 py-0.5 bg-white border rounded text-[10px] font-mono">N</kbd> 拒绝</span>
              <span><kbd className="px-1 py-0.5 bg-white border rounded text-[10px] font-mono">Space</kbd> 跳过</span>
              <span><kbd className="px-1 py-0.5 bg-white border rounded text-[10px] font-mono">Enter</kbd> 下一个</span>
            </div>
          </>
        )}

        <div className="flex-1 flex min-h-0">
          {/* 候选列表 */}
          <div className="w-72 border-r border-slate-100 overflow-y-auto p-3 space-y-2 bg-slate-50/50">
            {candidates.length === 0 ? (
              <EmptyState icon={<CheckSquare className="w-6 h-6" />} title="暂无候选" description="等待文档提取" />
            ) : (
              candidates.map(c => (
                <div key={c.id} className="flex items-start gap-2">
                  <input
                    type="checkbox"
                    className="mt-1.5"
                    checked={selectedIds.has(c.id)}
                    onChange={() => toggleSelect(c.id)}
                  />
                  <div className="flex-1 min-w-0">
                    <CandidateCard
                      candidate={c}
                      selected={selectedId === c.id}
                      onSelect={setSelectedId}
                      onApprove={handleApprove}
                      onReject={handleReject}
                    />
                  </div>
                </div>
              ))
            )}
          </div>

          {/* 详情面板 */}
          <div className="flex-1 overflow-y-auto p-4">
            {selected ? (
              <div className="space-y-4 max-w-2xl">
                <div>
                  <h2 className="text-lg font-semibold text-slate-800">{selected.name}</h2>
                  <div className="flex items-center gap-2 mt-1">
                    <Badge>{selected.entity_type}</Badge>
                    <span className="text-sm text-slate-500">置信度 {(selected.confidence * 100).toFixed(0)}%</span>
                  </div>
                </div>

                {selected.dual_status === 'conflict' && (
                  <ArbitrationPanel
                    candidate={selected}
                    onAcceptA={() => handleApprove(selected.id)}
                    onAcceptB={() => handleApprove(selected.id)}
                    onMerge={() => handleApprove(selected.id)}
                    onCustom={() => {}}
                  />
                )}

                <SourcePanel
                  chunkId={selected.chunk_id || 0}
                  text={selected.source_span || '无源文本'}
                  sourceFile={selected.source_file || '未知来源'}
                  modelAOutput={selected.model_a_output}
                  modelBOutput={selected.model_b_output}
                />

                <Card className="p-4">
                  <h3 className="text-sm font-semibold text-slate-700 mb-2">操作历史</h3>
                  <div className="space-y-2">
                    <div className="flex items-center gap-2 text-sm">
                      <div className="w-2 h-2 rounded-full bg-blue-400" />
                      <span className="text-slate-500">双模型提取完成</span>
                      <span className="text-xs text-slate-400 ml-auto">刚刚</span>
                    </div>
                    <div className="flex items-center gap-2 text-sm">
                      <div className="w-2 h-2 rounded-full bg-amber-400" />
                      <span className="text-slate-500">等待人工审核</span>
                      <span className="text-xs text-slate-400 ml-auto">刚刚</span>
                    </div>
                  </div>
                </Card>
              </div>
            ) : (
              <EmptyState
                icon={<CheckSquare className="w-8 h-8" />}
                title="选择候选知识"
                description="从左侧列表选择一个候选知识查看详情"
              />
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
