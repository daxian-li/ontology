'use client'

import { Card, CardContent, CardHeader } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { cn } from '@/lib/utils'
import {
  Shield, AlertTriangle, XCircle, CheckCircle2, ChevronDown, ChevronUp,
  FileText, ThumbsUp, ThumbsDown, Copy, ExternalLink, Calculator, ArrowRight,
  ListChecks, Clock, Bot, UserCheck,
} from 'lucide-react'
import { useState } from 'react'

// ── 类型定义 ──

interface EvidenceNode {
  label: string
  type: 'regulation' | 'axiom' | 'theorem' | 'rule' | 'param'
  snippet: string
  legal_ref?: string
}

interface CalculationRow {
  label: string
  formula: string
  value: string
  result: string
}

interface ActionStep {
  step_number: number
  description: string
  auto_or_manual: 'auto' | 'manual'
}

interface ActionPrecondition {
  condition: string
  required: boolean
}

interface ActionEffect {
  entity_type: string
  field: string
  change: string
}

interface ActionEvidence {
  document_type: string
  description: string
}

// 完整 Action（来自 actions 表）
interface RichAction {
  id?: number
  action_type: 'declaration_adjustment' | 'tax_payment' | 'filing' | 'notification' | 'account_adjustment' | 'compliance_fix'
  trigger_rule_id?: number | null
  preconditions?: ActionPrecondition[] | null
  steps?: ActionStep[]
  effects?: ActionEffect[] | null
  deadline?: string | null
  authority?: 'auto' | 'accountant_confirm' | 'admin_approve'
  evidence_required?: ActionEvidence[] | null
  legal_basis_id?: number | null
}

// 降级简单 Action（LLM suggestions 转换）
interface SimpleAction {
  title: string
  action_type?: string
  authority?: string
}

type DecisionCardAction = RichAction | SimpleAction

export interface DecisionCardData {
  conclusion: 'red' | 'yellow' | 'green'
  title: string
  summary: string
  confidence: number
  coverage: number
  evidence_chain?: EvidenceNode[]
  calculation_table?: CalculationRow[]
  actions?: DecisionCardAction[]
  steps?: string[]
  risks?: string[]
  uncertainties?: string[]
  suggestion?: string
  thread_id?: string
}

interface DecisionCardProps {
  data: DecisionCardData
  className?: string
}

// ── 配置 ──

const conclusionConfig = {
  green: {
    icon: <CheckCircle2 className="w-5 h-5" />,
    label: '合规',
    bg: 'border-green-200 bg-green-50',
    headerBg: 'bg-green-100',
    text: 'text-green-800',
  },
  yellow: {
    icon: <AlertTriangle className="w-5 h-5" />,
    label: '有条件合规',
    bg: 'border-amber-200 bg-amber-50',
    headerBg: 'bg-amber-100',
    text: 'text-amber-800',
  },
  red: {
    icon: <XCircle className="w-5 h-5" />,
    label: '不合规/高风险',
    bg: 'border-red-200 bg-red-50',
    headerBg: 'bg-red-100',
    text: 'text-red-800',
  },
}

const evidenceTypeBadge = {
  regulation: 'default' as const,
  axiom: 'danger' as const,
  theorem: 'info' as const,
  rule: 'warning' as const,
  param: 'default' as const,
}

const evidenceTypeLabel = {
  regulation: '法规',
  axiom: '公理',
  theorem: '定理',
  rule: '规则',
  param: '参数',
}

const ACTION_TYPE_LABELS: Record<string, string> = {
  declaration_adjustment: '申报调整',
  tax_payment: '补缴/退税',
  filing: '备案/留档',
  notification: '通知/提醒',
  account_adjustment: '调账处理',
  compliance_fix: '合规整改',
}

const ACTION_TYPE_COLORS: Record<string, { bg: string; text: string; badge: string }> = {
  declaration_adjustment: { bg: 'bg-blue-50 border-blue-200', text: 'text-blue-700', badge: 'bg-blue-100 text-blue-700' },
  tax_payment: { bg: 'bg-green-50 border-green-200', text: 'text-green-700', badge: 'bg-green-100 text-green-700' },
  filing: { bg: 'bg-purple-50 border-purple-200', text: 'text-purple-700', badge: 'bg-purple-100 text-purple-700' },
  notification: { bg: 'bg-amber-50 border-amber-200', text: 'text-amber-700', badge: 'bg-amber-100 text-amber-700' },
  account_adjustment: { bg: 'bg-pink-50 border-pink-200', text: 'text-pink-700', badge: 'bg-pink-100 text-pink-700' },
  compliance_fix: { bg: 'bg-red-50 border-red-200', text: 'text-red-700', badge: 'bg-red-100 text-red-700' },
}

const AUTHORITY_LABELS: Record<string, string> = {
  auto: '自动执行',
  accountant_confirm: '需会计确认',
  admin_approve: '需管理员审批',
}

function isRichAction(action: DecisionCardAction): action is RichAction {
  return 'steps' in action && Array.isArray(action.steps) && action.steps.length > 0
}

// ── 富 Action 卡片子组件 ──

function RichActionCard({ action }: { action: RichAction }) {
  const colors = ACTION_TYPE_COLORS[action.action_type] ?? ACTION_TYPE_COLORS.notification
  const typeLabel = ACTION_TYPE_LABELS[action.action_type] ?? action.action_type
  const authorityLabel = action.authority ? AUTHORITY_LABELS[action.authority] ?? action.authority : null

  return (
    <div className={cn('border rounded-xl p-4 bg-white', colors.bg)}>
      {/* Header: type badge + deadline + authority */}
      <div className="flex items-center gap-2 mb-3 flex-wrap">
        <span className={cn('text-xs font-semibold px-2 py-0.5 rounded-full', colors.badge)}>
          {typeLabel}
        </span>
        {action.deadline && (
          <span className="text-xs text-slate-500 flex items-center gap-1">
            <Clock className="w-3 h-3" />
            {action.deadline}
          </span>
        )}
        {authorityLabel && (
          <span className="text-xs text-slate-400 flex items-center gap-1 ml-auto">
            {action.authority === 'auto' ? (
              <Bot className="w-3 h-3" />
            ) : (
              <UserCheck className="w-3 h-3" />
            )}
            {authorityLabel}
          </span>
        )}
      </div>

      {/* Body: steps + evidence + preconditions */}
      <div className="space-y-3">
        {action.steps && action.steps.length > 0 && (
          <div>
            <div className="text-xs font-semibold text-slate-400 uppercase tracking-wide mb-2">
              操作步骤
            </div>
            <div className="space-y-1.5">
              {action.steps.map((step) => (
                <div key={step.step_number} className="flex items-start gap-2 text-sm">
                  <span className="w-5 h-5 rounded-full bg-primary/10 text-primary text-xs font-bold flex items-center justify-center shrink-0 mt-0.5">
                    {step.step_number}
                  </span>
                  <span className="text-slate-700 flex-1 leading-relaxed">{step.description}</span>
                  <span className={cn(
                    'text-xs font-medium px-1.5 py-0.5 rounded shrink-0',
                    step.auto_or_manual === 'auto'
                      ? 'bg-green-100 text-green-700'
                      : 'bg-amber-100 text-amber-700',
                  )}>
                    {step.auto_or_manual === 'auto' ? '自动' : '人工'}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}

        {action.evidence_required && action.evidence_required.length > 0 && (
          <div>
            <div className="text-xs font-semibold text-slate-400 uppercase tracking-wide mb-2">
              <FileText className="w-3 h-3 inline mr-1" />
              留存材料
            </div>
            <div className="flex gap-1.5 flex-wrap">
              {action.evidence_required.map((ev, i) => (
                <span
                  key={i}
                  className="text-xs px-2 py-0.5 bg-slate-100 text-slate-600 rounded-full"
                  title={ev.description}
                >
                  {ev.document_type}
                </span>
              ))}
            </div>
          </div>
        )}

        {action.preconditions && action.preconditions.length > 0 && (
          <div>
            <div className="text-xs font-semibold text-slate-400 uppercase tracking-wide mb-2">
              <CheckCircle2 className="w-3 h-3 inline mr-1" />
              前置条件
            </div>
            <div className="flex gap-1.5 flex-wrap">
              {action.preconditions.map((pc, i) => (
                <span
                  key={i}
                  className={cn(
                    'text-xs px-2 py-0.5 rounded-full border',
                    pc.required
                      ? 'border-primary text-primary bg-primary/5'
                      : 'border-slate-200 text-slate-500',
                  )}
                >
                  {pc.condition}
                  {pc.required && <span className="text-primary/60 ml-0.5">*</span>}
                </span>
              ))}
            </div>
          </div>
        )}

        {action.effects && action.effects.length > 0 && (
          <div>
            <div className="text-xs font-semibold text-slate-400 uppercase tracking-wide mb-2">
              <ArrowRight className="w-3 h-3 inline mr-1" />
              执行影响
            </div>
            <div className="space-y-1">
              {action.effects.map((ef, i) => (
                <div key={i} className="text-xs text-slate-600 flex items-start gap-1">
                  <span className="text-primary shrink-0">→</span>
                  <span>{ef.entity_type}.{ef.field}: {ef.change}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

function SimpleActionItem({ action }: { action: SimpleAction }) {
  return (
    <div className="border rounded-lg p-3 bg-slate-50 border-slate-200">
      <div className="flex items-center gap-2 mb-1">
        <span className="text-xs font-semibold px-1.5 py-0.5 rounded bg-amber-100 text-amber-700">
          建议
        </span>
        <span className="text-sm font-medium text-slate-700">{action.title}</span>
      </div>
    </div>
  )
}

// ── 组件 ──

export function DecisionCard({ data, className }: DecisionCardProps) {
  const [showEvidence, setShowEvidence] = useState(false)
  const [showCalc, setShowCalc] = useState(false)
  const [feedback, setFeedback] = useState<'up' | 'down' | null>(null)
  const config = conclusionConfig[data.conclusion]

  const handleCopy = () => {
    const text = [
      `【${config.label}】${data.title}`,
      data.summary,
      `置信度: ${(data.confidence * 100).toFixed(0)}% | 覆盖度: ${(data.coverage * 100).toFixed(0)}%`,
      data.suggestion || '',
    ].join('\n\n')
    navigator.clipboard.writeText(text)
  }

  return (
    <Card className={cn('max-w-3xl', config.bg, className)}>
      {/* 结论前置 */}
      <CardHeader className={cn('flex items-center gap-2', config.headerBg)}>
        <div className={cn('flex items-center gap-2', config.text)}>
          {config.icon}
          <span className="text-sm font-semibold">{config.label}</span>
        </div>
      </CardHeader>

      <CardContent className="space-y-4">
        {/* 标题和摘要 */}
        <div>
          <h3 className="text-lg font-semibold text-slate-800 mb-1">{data.title}</h3>
          <p className="text-sm text-slate-600 leading-relaxed">{data.summary}</p>
        </div>

        {/* 置信度和覆盖度 */}
        <div className="flex gap-4">
          <div className="flex-1">
            <div className="flex justify-between text-xs text-slate-500 mb-1">
              <span>置信度</span>
              <span>{(data.confidence * 100).toFixed(0)}%</span>
            </div>
            <div className="h-1.5 bg-slate-200 rounded-full overflow-hidden">
              <div
                className={cn(
                  'h-full rounded-full transition-all',
                  data.confidence > 0.8 ? 'bg-success' : data.confidence > 0.5 ? 'bg-warning' : 'bg-danger',
                )}
                style={{ width: `${data.confidence * 100}%` }}
              />
            </div>
          </div>
          <div className="flex-1">
            <div className="flex justify-between text-xs text-slate-500 mb-1">
              <span>知识覆盖度</span>
              <span>{(data.coverage * 100).toFixed(0)}%</span>
            </div>
            <div className="h-1.5 bg-slate-200 rounded-full overflow-hidden">
              <div
                className="h-full bg-primary rounded-full transition-all"
                style={{ width: `${data.coverage * 100}%` }}
              />
            </div>
          </div>
        </div>

        {/* 五级依据链（可展开） */}
        {data.evidence_chain && data.evidence_chain.length > 0 && (
          <div>
            <button
              onClick={() => setShowEvidence(!showEvidence)}
              className="flex items-center gap-1.5 text-sm text-primary hover:underline"
            >
              <FileText className="w-4 h-4" />
              {showEvidence ? '收起依据链' : '查看依据链'} (5 级 · {data.evidence_chain.length} 节点)
              {showEvidence ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
            </button>
            {showEvidence && (
              <div className="mt-2 space-y-2">
                {data.evidence_chain.map((ev, i) => (
                  <div key={i} className="bg-white border rounded-lg p-3 flex items-start gap-3">
                    <div className="flex flex-col items-center shrink-0">
                      <div className="w-6 h-6 rounded-full bg-primary/10 flex items-center justify-center text-xs font-bold text-primary">
                        {i + 1}
                      </div>
                      {i < data.evidence_chain!.length - 1 && (
                        <ArrowRight className="w-3 h-3 text-slate-300 mt-1 rotate-90" />
                      )}
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 mb-1">
                        <Badge variant={evidenceTypeBadge[ev.type]}>
                          {evidenceTypeLabel[ev.type]}
                        </Badge>
                        <span className="text-sm font-medium text-slate-700">{ev.label}</span>
                      </div>
                      <p className="text-xs text-slate-500">{ev.snippet}</p>
                      {ev.legal_ref && (
                        <p className="text-xs text-slate-400 mt-0.5">法条: {ev.legal_ref}</p>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* 计算过程表格 */}
        {data.calculation_table && data.calculation_table.length > 0 && (
          <div>
            <button
              onClick={() => setShowCalc(!showCalc)}
              className="flex items-center gap-1.5 text-sm text-primary hover:underline"
            >
              <Calculator className="w-4 h-4" />
              {showCalc ? '收起计算过程' : '查看计算过程'}
              {showCalc ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
            </button>
            {showCalc && (
              <div className="mt-2 bg-white border rounded-lg overflow-hidden">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="bg-slate-50 border-b">
                      <th className="text-left px-3 py-2 text-xs font-semibold text-slate-600">项目</th>
                      <th className="text-left px-3 py-2 text-xs font-semibold text-slate-600">公式</th>
                      <th className="text-right px-3 py-2 text-xs font-semibold text-slate-600">数值</th>
                      <th className="text-right px-3 py-2 text-xs font-semibold text-slate-600">结果</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.calculation_table.map((row, i) => (
                      <tr key={i} className={cn(i > 0 && 'border-t')}>
                        <td className="px-3 py-2 text-slate-700">{row.label}</td>
                        <td className="px-3 py-2 text-slate-500 font-mono text-xs">{row.formula}</td>
                        <td className="px-3 py-2 text-right text-slate-600 font-mono text-xs">{row.value}</td>
                        <td className="px-3 py-2 text-right font-semibold text-slate-800">{row.result}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}

        {/* 结构化 Action（V1.1.1 — 连线 actions 表） */}
        {data.actions && data.actions.length > 0 && (
          <div className="space-y-3">
            <h4 className="text-sm font-semibold text-slate-700 flex items-center gap-1.5">
              <ListChecks className="w-4 h-4" />
              操作计划
            </h4>
            {data.actions.map((action, i) =>
              isRichAction(action) ? (
                <RichActionCard key={action.id ?? i} action={action} />
              ) : (
                <SimpleActionItem key={i} action={action as SimpleAction} />
              ),
            )}
          </div>
        )}

        {/* 操作步骤（兼容旧数据） */}
        {data.steps && data.steps.length > 0 && !data.actions && (
          <div>
            <h4 className="text-sm font-semibold text-slate-700 mb-2">操作步骤</h4>
            <ol className="space-y-1.5">
              {data.steps.map((step, i) => (
                <li key={i} className="flex gap-2 text-sm text-slate-600">
                  <span className="w-5 h-5 rounded-full bg-primary text-white text-xs flex items-center justify-center shrink-0 mt-0.5">
                    {i + 1}
                  </span>
                  {step}
                </li>
              ))}
            </ol>
          </div>
        )}

        {/* 风险提示 */}
        {data.risks && data.risks.length > 0 && (
          <div className="bg-white border border-red-200 rounded-lg p-3">
            <div className="flex items-center gap-2 mb-1.5">
              <Shield className="w-4 h-4 text-red-500" />
              <h4 className="text-sm font-semibold text-red-700">风险提示</h4>
            </div>
            <ul className="space-y-1">
              {data.risks.map((risk, i) => (
                <li key={i} className="text-sm text-red-600 flex items-start gap-1.5">
                  <span className="text-red-400 shrink-0">•</span>
                  {risk}
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* 不确定项 */}
        {data.uncertainties && data.uncertainties.length > 0 && (
          <div className="bg-amber-50 border border-amber-200 rounded-lg p-3">
            <div className="flex items-center gap-2 mb-1.5">
              <AlertTriangle className="w-4 h-4 text-amber-500" />
              <h4 className="text-sm font-semibold text-amber-700">不确定项</h4>
            </div>
            <ul className="space-y-1">
              {data.uncertainties.map((u, i) => (
                <li key={i} className="text-sm text-amber-600 flex items-start gap-1.5">
                  <span className="text-amber-400 shrink-0">?</span>
                  {u}
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* 建议 */}
        {data.suggestion && (
          <div className="bg-white border rounded-lg p-3">
            <p className="text-sm text-slate-700">{data.suggestion}</p>
          </div>
        )}

        {/* 操作栏 + 反馈 */}
        <div className="flex items-center justify-between pt-2 border-t border-slate-200">
          <div className="flex items-center gap-1">
            <button
              onClick={() => setFeedback(feedback === 'up' ? null : 'up')}
              className={cn(
                'p-1.5 rounded transition-colors',
                feedback === 'up' ? 'bg-success/10 text-success' : 'text-slate-400 hover:text-slate-600 hover:bg-slate-100',
              )}
              title="有用"
            >
              <ThumbsUp className="w-4 h-4" />
            </button>
            <button
              onClick={() => setFeedback(feedback === 'down' ? null : 'down')}
              className={cn(
                'p-1.5 rounded transition-colors',
                feedback === 'down' ? 'bg-danger/10 text-danger' : 'text-slate-400 hover:text-slate-600 hover:bg-slate-100',
              )}
              title="无用"
            >
              <ThumbsDown className="w-4 h-4" />
            </button>
          </div>
          <div className="flex items-center gap-1">
            <button
              onClick={handleCopy}
              className="p-1.5 rounded text-slate-400 hover:text-slate-600 hover:bg-slate-100 transition-colors"
              title="复制"
            >
              <Copy className="w-4 h-4" />
            </button>
            {data.thread_id && (
              <a
                href={`/report/${data.thread_id}`}
                className="p-1.5 rounded text-slate-400 hover:text-slate-600 hover:bg-slate-100 transition-colors"
                title="查看详细报告"
              >
                <ExternalLink className="w-4 h-4" />
              </a>
            )}
          </div>
        </div>
      </CardContent>
    </Card>
  )
}
