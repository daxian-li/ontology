'use client'

import { Action } from '@/types/api'
import ActionCard from './ActionCard'

const TYPE_GROUPS: { type: string; label: string; description: string; icon: string }[] = [
  { type: 'declaration_adjustment', label: '申报调整', description: '修改已申报/待申报数据，如纳税调增、进项转出', icon: '📋' },
  { type: 'tax_payment', label: '补缴/退税', description: '触发资金流入/流出，如补缴差额、申请退税', icon: '💰' },
  { type: 'filing', label: '备案/留档', description: '生成或保存文件，如留存备查、资料归档', icon: '📁' },
  { type: 'notification', label: '通知/提醒', description: '触达相关人员，如提醒认证、通知补税', icon: '🔔' },
  { type: 'account_adjustment', label: '调账处理', description: '修改会计分录，如进项转出、费用重分类', icon: '📝' },
  { type: 'compliance_fix', label: '合规整改', description: '修改业务操作流程，如补签合同、调整基数', icon: '🔧' },
]

interface Props {
  actions: Action[]
}

export default function ActionsLayout({ actions }: Props) {
  const grouped = new Map<string, Action[]>()
  for (const a of actions) {
    const arr = grouped.get(a.action_type) || []
    arr.push(a)
    grouped.set(a.action_type, arr)
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      {TYPE_GROUPS.map((group) => {
        const items = grouped.get(group.type) || []
        return (
          <section key={group.type} className="space-y-3">
            <div className="flex items-center gap-2 pb-2 border-b border-slate-200">
              <span className="text-lg">{group.icon}</span>
              <div>
                <h2 className="text-sm font-semibold text-slate-800">{group.label}</h2>
                <p className="text-xs text-slate-500">{group.description}</p>
              </div>
              <span className="ml-auto text-xs text-slate-400 bg-slate-100 px-2 py-0.5 rounded-full">
                {items.length}
              </span>
            </div>
            {items.length === 0 ? (
              <p className="text-xs text-slate-400 italic pl-1">暂无此类行动指引</p>
            ) : (
              <div className="space-y-2">
                {items.map((action) => (
                  <ActionCard key={action.id} action={action} />
                ))}
              </div>
            )}
          </section>
        )
      })}
    </div>
  )
}
