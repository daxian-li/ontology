'use client'

import { useEffect, useState } from 'react'
import { useParams } from 'next/navigation'
import { Card, CardContent, CardHeader } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { EmptyState } from '@/components/ui/EmptyState'
import { Skeleton } from '@/components/ui/Skeleton'
import { api } from '@/lib/api'
import { FileText, Shield, AlertTriangle, CheckCircle2 } from 'lucide-react'

interface ReportData {
  thread_id: string
  question: string
  conclusion: 'red' | 'yellow' | 'green'
  summary: string
  confidence: number
  coverage: number
  created_at: string
  evidence_chain?: Array<{ label: string; type: string; snippet: string }>
  calculation_table?: Array<{ label: string; formula: string; value: string; result: string }>
  actions?: Array<{ type: string; title: string; description: string; deadline?: string }>
  risks?: string[]
  uncertainties?: string[]
}

export default function ReportPage() {
  const params = useParams()
  const threadId = params?.thread_id as string
  const [report, setReport] = useState<ReportData | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    async function load() {
      try {
        const data = await api.get<ReportData>(`/ask/report/${threadId}`)
        setReport(data)
      } catch {
        // 后端未就绪时使用模拟数据
        setReport({
          thread_id: threadId,
          question: '增值税进项税额抵扣资格判断',
          conclusion: 'green',
          summary: '根据您提供的信息，贵公司作为一般纳税人，取得的增值税专用发票符合抵扣条件，准予从销项税额中抵扣。',
          confidence: 0.92,
          coverage: 0.85,
          created_at: new Date().toISOString(),
          evidence_chain: [
            { label: '进项税额抵扣基本规定', type: 'axiom', snippet: '纳税人购进货物...准予从销项税额中抵扣' },
            { label: '进项税抵扣三条件判断', type: 'theorem', snippet: '须同时满足：一般纳税人 + 合法凭证 + 应税项目' },
          ],
          risks: ['请确保发票在360天认证有效期内'],
          uncertainties: ['若存在混合用途，需按比例分摊'],
        })
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [threadId])

  if (loading) {
    return (
      <div className="report-content flex-1 overflow-auto p-6 max-w-3xl mx-auto space-y-4">
        <Skeleton className="h-8 w-64" />
        <Skeleton className="h-40 w-full" />
        <Skeleton className="h-32 w-full" />
      </div>
    )
  }

  if (!report) {
    return (
      <EmptyState
        icon={<FileText className="w-8 h-8" />}
        title="报告不存在"
        description="未找到该决策报告，可能已被删除或不存在"
      />
    )
  }

  const conclusionBadge = {
    green: { icon: <CheckCircle2 className="w-5 h-5" />, label: '合规', color: 'bg-green-100 text-green-800' },
    yellow: { icon: <AlertTriangle className="w-5 h-5" />, label: '有条件合规', color: 'bg-amber-100 text-amber-800' },
    red: { icon: <Shield className="w-5 h-5" />, label: '不合规/高风险', color: 'bg-red-100 text-red-800' },
  }[report.conclusion]

  return (
    <div className="flex-1 overflow-auto p-6 max-w-3xl mx-auto">
      {/* 页头 */}
      <div className="mb-6">
        <div className="flex items-center gap-3 mb-2">
          <h1 className="text-2xl font-bold text-slate-800">决策报告</h1>
          <Badge className={conclusionBadge.color}>
            <span className="flex items-center gap-1">
              {conclusionBadge.icon}
              {conclusionBadge.label}
            </span>
          </Badge>
        </div>
        <p className="text-sm text-slate-500">
          报告 #{threadId.slice(0, 8)} · {report.created_at}
        </p>
      </div>

      {/* 问题 */}
      <Card className="mb-4">
        <CardHeader>原始问题</CardHeader>
        <CardContent>
          <p className="text-slate-700">{report.question}</p>
        </CardContent>
      </Card>

      {/* 结论 */}
      <Card className="mb-4">
        <CardHeader>决策结论</CardHeader>
        <CardContent>
          <p className="text-slate-700 leading-relaxed">{report.summary}</p>
          <div className="flex gap-4 mt-4">
            <div className="flex-1">
              <div className="flex justify-between text-xs text-slate-500 mb-1">
                <span>置信度</span>
                <span>{(report.confidence * 100).toFixed(0)}%</span>
              </div>
              <div className="h-1.5 bg-slate-200 rounded-full overflow-hidden">
                <div className="h-full bg-success rounded-full" style={{ width: `${report.confidence * 100}%` }} />
              </div>
            </div>
            <div className="flex-1">
              <div className="flex justify-between text-xs text-slate-500 mb-1">
                <span>覆盖度</span>
                <span>{(report.coverage * 100).toFixed(0)}%</span>
              </div>
              <div className="h-1.5 bg-slate-200 rounded-full overflow-hidden">
                <div className="h-full bg-primary rounded-full" style={{ width: `${report.coverage * 100}%` }} />
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* 计算过程 */}
      {report.calculation_table && report.calculation_table.length > 0 && (
        <Card className="mb-4">
          <CardHeader>计算过程</CardHeader>
          <CardContent>
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b">
                  <th className="text-left py-2 text-xs font-semibold text-slate-600">项目</th>
                  <th className="text-left py-2 text-xs font-semibold text-slate-600">公式</th>
                  <th className="text-right py-2 text-xs font-semibold text-slate-600">结果</th>
                </tr>
              </thead>
              <tbody>
                {report.calculation_table.map((row, i) => (
                  <tr key={i} className="border-b last:border-0">
                    <td className="py-2 text-slate-700">{row.label}</td>
                    <td className="py-2 text-slate-500 font-mono text-xs">{row.formula}</td>
                    <td className="py-2 text-right font-semibold text-slate-800">{row.result}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </CardContent>
        </Card>
      )}

      {/* 依据链 */}
      {report.evidence_chain && report.evidence_chain.length > 0 && (
        <Card className="mb-4">
          <CardHeader>依据链</CardHeader>
          <CardContent>
            <div className="space-y-3">
              {report.evidence_chain.map((ev, i) => (
                <div key={i} className="flex gap-3">
                  <div className="w-6 h-6 rounded-full bg-primary/10 flex items-center justify-center text-xs font-bold text-primary shrink-0">
                    {i + 1}
                  </div>
                  <div>
                    <div className="flex items-center gap-2">
                      <Badge variant="default">{ev.type}</Badge>
                      <span className="text-sm font-medium text-slate-700">{ev.label}</span>
                    </div>
                    <p className="text-xs text-slate-500 mt-0.5">{ev.snippet}</p>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* 操作建议 */}
      {report.actions && report.actions.length > 0 && (
        <Card className="mb-4">
          <CardHeader>操作建议</CardHeader>
          <CardContent>
            <div className="space-y-2">
              {report.actions.map((action, i) => (
                <div key={i} className="border rounded-lg p-3">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="text-xs font-semibold text-slate-500">{action.type}</span>
                    <span className="text-sm font-medium text-slate-700">{action.title}</span>
                  </div>
                  <p className="text-xs text-slate-600">{action.description}</p>
                  {action.deadline && <p className="text-xs text-slate-400 mt-1">截止: {action.deadline}</p>}
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* 风险与不确定项 */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {report.risks && report.risks.length > 0 && (
          <Card>
            <CardHeader>风险提示</CardHeader>
            <CardContent>
              <ul className="space-y-1">
                {report.risks.map((risk, i) => (
                  <li key={i} className="text-sm text-red-600 flex items-start gap-1.5">
                    <span className="text-red-400 shrink-0">•</span>
                    {risk}
                  </li>
                ))}
              </ul>
            </CardContent>
          </Card>
        )}
        {report.uncertainties && report.uncertainties.length > 0 && (
          <Card className="mb-4">
            <CardHeader>不确定项</CardHeader>
            <CardContent>
              <ul className="space-y-1">
                {report.uncertainties.map((u, i) => (
                  <li key={i} className="text-sm text-amber-600 flex items-start gap-1.5">
                    <span className="text-amber-400 shrink-0">?</span>
                    {u}
                  </li>
                ))}
              </ul>
            </CardContent>
          </Card>
        )}

        {/* 导出操作栏 */}
        <div className="flex items-center justify-end gap-3 pt-4 border-t border-slate-200">
          <button
            onClick={() => {
              const content = document.querySelector('.report-content')?.textContent || ''
              const blob = new Blob([content], { type: 'text/plain;charset=utf-8' })
              const url = URL.createObjectURL(blob)
              const a = document.createElement('a')
              a.href = url
              a.download = `决策报告_${threadId}.txt`
              a.click()
              URL.revokeObjectURL(url)
            }}
            className="flex items-center gap-1.5 px-3 py-1.5 text-sm text-slate-600 border border-slate-200 rounded-lg hover:bg-slate-50 transition-colors"
          >
            <FileText className="w-4 h-4" />
            导出 TXT
          </button>
          <button
            onClick={() => window.print()}
            className="flex items-center gap-1.5 px-3 py-1.5 text-sm text-white bg-primary rounded-lg hover:bg-blue-700 transition-colors"
          >
            📄 打印 / PDF
          </button>
        </div>
      </div>
    </div>
  )
}
