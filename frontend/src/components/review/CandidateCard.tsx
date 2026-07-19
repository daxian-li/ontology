'use client'

import { Card, CardContent } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { cn } from '@/lib/utils'
import { FileText, Check, X, GitMerge, AlertTriangle, ChevronRight } from 'lucide-react'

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
}

interface CandidateCardProps {
  candidate: Candidate
  selected?: boolean
  onSelect: (id: number) => void
  onApprove: (id: number) => void
  onReject: (id: number) => void
}

const statusBadge = (status: string) => {
  const map: Record<string, { variant: 'default' | 'success' | 'warning' | 'danger' | 'info'; label: string }> = {
    candidate: { variant: 'default', label: '候选' },
    pending_review: { variant: 'warning', label: '待审' },
    approved: { variant: 'success', label: '已通过' },
    rejected: { variant: 'danger', label: '已拒绝' },
    merged: { variant: 'info', label: '已合并' },
  }
  const m = map[status] || { variant: 'default' as const, label: status }
  return <Badge variant={m.variant}>{m.label}</Badge>
}

const consensusBadge = (status: string) => {
  const map: Record<string, { variant: 'success' | 'warning' | 'danger'; label: string }> = {
    match: { variant: 'success', label: '一致' },
    conflict: { variant: 'danger', label: '冲突' },
    partial: { variant: 'warning', label: '部分' },
  }
  const m = map[status] || { variant: 'warning' as const, label: status }
  return <Badge variant={m.variant}>{m.label}</Badge>
}

export function CandidateCard({ candidate, selected, onSelect, onApprove, onReject }: CandidateCardProps) {
  return (
    <Card
      className={cn(
        'cursor-pointer transition-all hover:border-primary/50',
        selected && 'border-primary ring-1 ring-primary/30',
      )}
    >
      <CardContent className="p-3">
        <div className="flex items-start justify-between gap-2" onClick={() => onSelect(candidate.id)}>
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 mb-1">
              {statusBadge(candidate.status)}
              {consensusBadge(candidate.dual_status)}
              <span className="text-xs text-slate-400">
                {(candidate.confidence * 100).toFixed(0)}%
              </span>
            </div>
            <h4 className="text-sm font-medium text-slate-800 truncate">{candidate.name}</h4>
            <p className="text-xs text-slate-500 mt-0.5">{candidate.entity_type}</p>
            {candidate.source_span && (
              <p className="text-xs text-slate-400 mt-1 truncate max-w-[240px]">
                &ldquo;{candidate.source_span}&rdquo;
              </p>
            )}
          </div>
          <ChevronRight className="w-4 h-4 text-slate-300 shrink-0 mt-1" />
        </div>

        {candidate.dual_status === 'conflict' && candidate.status !== 'approved' && candidate.status !== 'rejected' && (
          <div className="flex gap-1.5 mt-2 pt-2 border-t border-slate-100">
            <Button variant="success" size="sm" onClick={(e) => { e.stopPropagation(); onApprove(candidate.id) }}>
              <Check className="w-3 h-3" /> 通过
            </Button>
            <Button variant="danger" size="sm" onClick={(e) => { e.stopPropagation(); onReject(candidate.id) }}>
              <X className="w-3 h-3" /> 拒绝
            </Button>
          </div>
        )}
      </CardContent>
    </Card>
  )
}

interface SourcePanelProps {
  chunkId: number
  text: string
  sourceFile: string
  modelAOutput?: string
  modelBOutput?: string
  className?: string
}

export function SourcePanel({ chunkId, text, sourceFile, modelAOutput, modelBOutput, className }: SourcePanelProps) {
  return (
    <div className={cn('space-y-4', className)}>
      <div>
        <div className="flex items-center gap-2 mb-2">
          <FileText className="w-4 h-4 text-slate-400" />
          <span className="text-xs text-slate-500 font-medium">源文档 #{chunkId}</span>
          <span className="text-xs text-slate-400">{sourceFile}</span>
        </div>
        <div className="bg-slate-50 border border-slate-200 rounded-lg p-3">
          <pre className="text-sm text-slate-700 whitespace-pre-wrap font-sans leading-relaxed">{text}</pre>
        </div>
      </div>

      {(modelAOutput || modelBOutput) && (
        <div className="grid grid-cols-2 gap-3">
          {modelAOutput && (
            <div>
              <div className="text-xs font-medium text-blue-600 mb-1">Kimi 提取</div>
              <div className="bg-blue-50 border border-blue-100 rounded-lg p-3">
                <pre className="text-xs text-slate-700 whitespace-pre-wrap font-sans">{modelAOutput}</pre>
              </div>
            </div>
          )}
          {modelBOutput && (
            <div>
              <div className="text-xs font-medium text-green-600 mb-1">DeepSeek 提取</div>
              <div className="bg-green-50 border border-green-100 rounded-lg p-3">
                <pre className="text-xs text-slate-700 whitespace-pre-wrap font-sans">{modelBOutput}</pre>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}

interface ArbitrationPanelProps {
  candidate: Candidate
  onAcceptA: () => void
  onAcceptB: () => void
  onMerge: () => void
  onCustom: () => void
  className?: string
}

export function ArbitrationPanel({ candidate, onAcceptA, onAcceptB, onMerge, onCustom, className }: ArbitrationPanelProps) {
  return (
    <div className={cn('border border-amber-200 bg-amber-50 rounded-xl p-4', className)}>
      <div className="flex items-center gap-2 mb-3">
        <AlertTriangle className="w-4 h-4 text-amber-600" />
        <h3 className="text-sm font-semibold text-amber-800">需要人工仲裁</h3>
        <Badge variant="warning">双模型冲突</Badge>
      </div>

      {candidate.model_a_output && candidate.model_b_output && (
        <div className="grid grid-cols-2 gap-3 mb-3">
          <div className="bg-white border rounded-lg p-3">
            <div className="text-xs font-medium text-blue-600 mb-1">Kimi 版本</div>
            <p className="text-sm text-slate-700">{candidate.model_a_output}</p>
          </div>
          <div className="bg-white border rounded-lg p-3">
            <div className="text-xs font-medium text-green-600 mb-1">DeepSeek 版本</div>
            <p className="text-sm text-slate-700">{candidate.model_b_output}</p>
          </div>
        </div>
      )}

      <div className="flex gap-2">
        <Button variant="secondary" size="sm" onClick={onAcceptA}>采纳 Kimi</Button>
        <Button variant="secondary" size="sm" onClick={onAcceptB}>采纳 DeepSeek</Button>
        <Button variant="primary" size="sm" onClick={onMerge}>
          <GitMerge className="w-3 h-3" /> 合并两个版本
        </Button>
        <Button variant="ghost" size="sm" onClick={onCustom}>自定义结果</Button>
      </div>
    </div>
  )
}

interface BatchToolbarProps {
  selectedCount: number
  totalCount: number
  batchId: string
  onApproveAll: () => void
  onRejectAll: () => void
  onPublish: () => void
  className?: string
}

export function BatchToolbar({ selectedCount, totalCount, batchId, onApproveAll, onRejectAll, onPublish, className }: BatchToolbarProps) {
  return (
    <div className={cn('flex items-center justify-between px-4 py-2 bg-white border-b border-slate-200', className)}>
      <div className="flex items-center gap-3">
        <span className="text-sm text-slate-600">
          批次 <span className="font-mono font-medium">#{batchId}</span>
        </span>
        <span className="text-xs text-slate-400">
          {selectedCount}/{totalCount} 选中
        </span>
      </div>
      <div className="flex gap-2">
        <Button variant="success" size="sm" onClick={onApproveAll} disabled={selectedCount === 0}>
          <Check className="w-3 h-3" /> 批量通过
        </Button>
        <Button variant="danger" size="sm" onClick={onRejectAll} disabled={selectedCount === 0}>
          <X className="w-3 h-3" /> 批量拒绝
        </Button>
        <Button variant="primary" size="sm" onClick={onPublish}>
          发布到 KG
        </Button>
      </div>
    </div>
  )
}
