'use client'

import { Action, ActionStep } from '@/types/api'
import { Clock, FileText, Gavel, ListChecks, User, AlertTriangle } from 'lucide-react'

const TYPE_LABELS: Record<string, string> = {
  declaration_adjustment: '申报调整',
  tax_payment: '补缴/退税',
  filing: '备案/留档',
  notification: '通知/提醒',
  account_adjustment: '调账处理',
  compliance_fix: '合规整改',
}

const TYPE_COLORS: Record<string, string> = {
  declaration_adjustment: 'bg-blue-100 text-blue-700 border-blue-200',
  tax_payment: 'bg-orange-100 text-orange-700 border-orange-200',
  filing: 'bg-purple-100 text-purple-700 border-purple-200',
  notification: 'bg-cyan-100 text-cyan-700 border-cyan-200',
  account_adjustment: 'bg-emerald-100 text-emerald-700 border-emerald-200',
  compliance_fix: 'bg-red-100 text-red-700 border-red-200',
}

const AUTHORITY_LABELS: Record<string, string> = {
  auto: '自动执行',
  accountant_confirm: '会计确认后执行',
  admin_approve: '管理员审批后执行',
}

interface Props {
  action: Action
}

export default function ActionCard({ action }: Props) {
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-4 hover:shadow-sm transition-shadow">
      {/* Header: type badge + deadline + authority */}
      <div className="flex items-center justify-between mb-3">
        <span
          className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${TYPE_COLORS[action.action_type] || 'bg-slate-100 text-slate-600 border-slate-200'}`}
        >
          {TYPE_LABELS[action.action_type] || action.action_type}
        </span>
        <div className="flex items-center gap-3 text-xs text-slate-500">
          {action.deadline && (
            <span className="flex items-center gap-1">
              <Clock className="w-3 h-3" />
              {action.deadline}
            </span>
          )}
          <span className="flex items-center gap-1">
            <User className="w-3 h-3" />
            {AUTHORITY_LABELS[action.authority] || action.authority}
          </span>
        </div>
      </div>

      {/* Steps */}
      {action.steps && action.steps.length > 0 && (
        <div className="mb-3">
          <h4 className="flex items-center gap-1.5 text-xs font-medium text-slate-500 mb-1.5">
            <ListChecks className="w-3.5 h-3.5" />
            操作步骤
          </h4>
          <ol className="space-y-1">
            {action.steps.map((step: ActionStep) => (
              <li key={step.step_number} className="flex items-start gap-2 text-sm text-slate-700">
                <span className="text-xs font-medium text-slate-400 mt-0.5 min-w-[1.25rem]">
                  {step.step_number}.
                </span>
                <span className="flex-1">{step.description}</span>
                <span className={`text-[10px] px-1.5 py-0.5 rounded ${step.auto_or_manual === 'auto' ? 'bg-green-50 text-green-600' : 'bg-amber-50 text-amber-600'}`}>
                  {step.auto_or_manual === 'auto' ? '自动' : '人工'}
                </span>
              </li>
            ))}
          </ol>
        </div>
      )}

      {/* Evidence Required */}
      {action.evidence_required && action.evidence_required.length > 0 && (
        <div className="mb-2">
          <h4 className="flex items-center gap-1.5 text-xs font-medium text-slate-500 mb-1">
            <FileText className="w-3.5 h-3.5" />
            所需材料
          </h4>
          <ul className="space-y-0.5">
            {action.evidence_required.map((ev, i) => (
              <li key={i} className="text-xs text-slate-600 flex items-start gap-1">
                <span className="text-slate-300 mt-0.5">•</span>
                <span>
                  <span className="font-medium">{ev.document_type}</span>
                  {ev.description && <span className="text-slate-400"> — {ev.description}</span>}
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Preconditions */}
      {action.preconditions && action.preconditions.length > 0 && (
        <div className="text-xs text-slate-500 flex items-start gap-1">
          <AlertTriangle className="w-3 h-3 mt-0.5 shrink-0" />
          <span>
            前置条件：
            {action.preconditions.map((p, i) => (
              <span key={i}>
                {i > 0 && '；'}
                {p.condition}
              </span>
            ))}
          </span>
        </div>
      )}
    </div>
  )
}
