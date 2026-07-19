'use client'

import { useState, useRef, useEffect } from 'react'
import { ThreadList } from '@/components/chat/ThreadList'
import { DecisionCard, type DecisionCardData } from '@/components/chat/DecisionCard'
import { Skeleton } from '@/components/ui/Skeleton'
import { api } from '@/lib/api'
import { MessageSquare, Send, User } from 'lucide-react'

interface Message {
  role: 'user' | 'assistant'
  content: string
  decisionCard?: DecisionCardData
}

interface Thread {
  id: string
  title: string
  lastMessage: string
  updatedAt: string
}

export function ChatInterface() {
  const [threads, setThreads] = useState<Thread[]>([])
  const [activeThread, setActiveThread] = useState<string | null>(null)
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const messagesEndRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  async function handleSend(questionOverride?: string) {
    const q = (questionOverride ?? input).trim()
    if (!q || loading) return
    if (!questionOverride) setInput('')

    const userMsg: Message = { role: 'user', content: q }
    setMessages(prev => [...prev, userMsg])
    setLoading(true)

    try {
      const data: any = await api.post('/ask', { question: q })
      const card: DecisionCardData = {
        conclusion: data.conclusion || 'yellow',
        title: data.title || '查询结果',
        summary: data.summary || data.answer || '',
        confidence: data.confidence || 0.7,
        coverage: data.coverage || 0.6,
        evidence_chain: data.evidence_chain,
        steps: data.steps,
        risks: data.risks,
        suggestion: data.suggestion,
      }
      const assistantMsg: Message = {
        role: 'assistant',
        content: data.summary || data.answer || '',
        decisionCard: card,
      }
      setMessages(prev => [...prev, assistantMsg])

      // 更新 thread 列表
      const threadId = data.thread_id || activeThread || `t${Date.now()}`
      if (!activeThread) setActiveThread(threadId)
      setThreads(prev => {
        const existing = prev.find(t => t.id === threadId)
        if (existing) {
          return prev.map(t => t.id === threadId ? { ...t, lastMessage: q, updatedAt: '刚刚' } : t)
        }
        return [{ id: threadId, title: q.slice(0, 30), lastMessage: q, updatedAt: '刚刚' }, ...prev]
      })
    } catch (e: any) {
      const errMsg: Message = { role: 'assistant', content: `抱歉，出了点问题：${e.message}` }
      setMessages(prev => [...prev, errMsg])
    } finally {
      setLoading(false)
    }
  }

  function handleRetry() {
    // 找出错误消息前的最后一条用户消息
    const errIdx = messages.findLastIndex(m => m.role === 'assistant' && m.content.startsWith('抱歉'))
    if (errIdx < 0) return
    // 向前搜索最近一条用户消息
    let userMsg: Message | undefined
    for (let i = errIdx - 1; i >= 0; i--) {
      if (messages[i].role === 'user') {
        userMsg = messages[i]
        break
      }
    }
    if (userMsg) {
      setMessages(prev => prev.filter((_, i) => i !== errIdx))
      handleSend(userMsg.content)
    }
  }

  function handleKeyDown(e: React.KeyboardEvent) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  return (
    <div className="flex h-full">
      {/* Thread 列表 */}
      <aside className="w-64 border-r border-slate-200 bg-white shrink-0">
        <ThreadList
          threads={threads}
          activeId={activeThread || undefined}
          onSelect={setActiveThread}
          onDelete={(id) => {
            setThreads(prev => prev.filter(t => t.id !== id))
            if (activeThread === id) {
              setActiveThread(null)
              setMessages([])
            }
          }}
          onNew={() => {
            setActiveThread(null)
            setMessages([])
          }}
        />
      </aside>

      {/* 对话主区域 */}
      <main className="flex-1 flex flex-col min-w-0">
        <div className="flex-1 overflow-y-auto">
          {messages.length === 0 ? (
            <div className="flex flex-col items-center justify-center h-full p-8">
              <div className="w-16 h-16 bg-primary-light rounded-2xl flex items-center justify-center mb-4">
                <span className="text-primary font-bold text-3xl">策</span>
              </div>
              <h2 className="text-xl font-semibold text-slate-800 mb-1">我是源策，你的财税决策顾问</h2>
              <p className="text-sm text-slate-500 mb-6">输入问题，获取基于本体的结构化决策建议</p>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-3 w-full max-w-xl">
                {[
                  '公司买办公电脑开的专票能抵扣进项吗？',
                  '本月业务招待费超了怎么调整？',
                  '员工工资和社保怎么算个税？',
                  '收到异常发票通知该怎么处理？',
                  '我的企业能享受小微企业优惠吗？',
                  '这个月进项比销项多15万能退吗？',
                ].map((q, i) => (
                  <button
                    key={i}
                    onClick={() => { setInput(q); /* focus will happen naturally */ }}
                    className="flex items-center gap-2 p-3 text-left text-sm text-slate-600 bg-white border border-slate-200 rounded-xl hover:border-primary hover:bg-primary-light/50 transition-colors"
                  >
                    <MessageSquare className="w-4 h-4 text-primary shrink-0" />
                    <span>{q}</span>
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div className="max-w-3xl mx-auto p-6 space-y-4">
              {messages.map((msg, i) => (
                <div key={i} className={`flex gap-3 ${msg.role === 'user' ? 'justify-end' : ''}`}>
                  {msg.role === 'assistant' && (
                    <div className="w-8 h-8 rounded-full bg-primary-light flex items-center justify-center shrink-0">
                      <span className="text-primary font-bold text-sm">策</span>
                    </div>
                  )}

                  <div className={msg.role === 'user' ? 'max-w-[80%]' : 'flex-1 min-w-0'}>
                    {msg.role === 'user' ? (
                      <div className="bg-primary text-white rounded-2xl rounded-tr-md px-4 py-2.5 text-sm">
                        {msg.content}
                      </div>
                    ) : msg.content.startsWith('抱歉') ? (
                      <div className="bg-red-50 border border-red-200 rounded-xl p-4">
                        <p className="text-sm text-red-700">{msg.content}</p>
                        <button
                          onClick={handleRetry}
                          className="mt-2 text-sm text-primary hover:underline"
                        >
                          重试
                        </button>
                      </div>
                    ) : (
                      <div className="space-y-3">
                        {msg.decisionCard && <DecisionCard data={msg.decisionCard} />}
                        {!msg.decisionCard && (
                          <p className="text-sm text-slate-600 bg-white border rounded-xl p-4">{msg.content}</p>
                        )}
                      </div>
                    )}
                  </div>

                  {msg.role === 'user' && (
                    <div className="w-8 h-8 rounded-full bg-slate-200 flex items-center justify-center shrink-0">
                      <User className="w-4 h-4 text-slate-500" />
                    </div>
                  )}
                </div>
              ))}

              {loading && (
                <div className="flex gap-3">
                  <div className="w-8 h-8 rounded-full bg-primary-light flex items-center justify-center shrink-0">
                    <span className="text-primary font-bold text-sm">策</span>
                  </div>
                  <div className="flex-1 space-y-2">
                    <Skeleton className="h-4 w-3/4" />
                    <Skeleton className="h-4 w-1/2" />
                    <Skeleton className="h-4 w-5/6" />
                  </div>
                </div>
              )}

              <div ref={messagesEndRef} />
            </div>
          )}
        </div>

        {/* 输入区 */}
        <div className="p-4 border-t border-slate-200 bg-white">
          <div className="max-w-3xl mx-auto">
            <div className="flex gap-2">
              <textarea
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="输入你的问题，Enter 发送，Shift+Enter 换行..."
                className="flex-1 min-h-[44px] max-h-[120px] resize-none rounded-lg border border-slate-200 px-4 py-2.5 text-sm focus:outline-none focus:border-primary focus:ring-1 focus:ring-primary"
                rows={1}
                disabled={loading}
              />
              <button
                onClick={() => handleSend()}
                disabled={loading || !input.trim()}
                className="px-4 py-2 bg-primary text-white text-sm rounded-lg hover:bg-blue-700 transition-colors shrink-0 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                <Send className="w-4 h-4" />
              </button>
            </div>
            <p className="text-xs text-slate-400 mt-2 text-center">
              源策可能出错，关键决策请咨询专业人员
            </p>
          </div>
        </div>
      </main>
    </div>
  )
}
