'use client'

import { useEffect, useState } from 'react'
import { Card, CardContent } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { Skeleton } from '@/components/ui/Skeleton'
import { EmptyState } from '@/components/ui/EmptyState'
import { ExternalLink, FileText, Image, AlertCircle, CheckCircle2, Archive, ChevronDown, ChevronUp, Loader2 } from 'lucide-react'

interface Article {
  id: number
  title: string
  file: string
  author: string
  date: string
  type: string
  status: string
}

interface ArticleContent {
  filename: string
  title: string
  content: string
  size: number
  error?: string
}

const SKELETON_ITEMS = Array.from({ length: 8 }, (_, i) => i)

export default function AdminInboxPage() {
  const [articles, setArticles] = useState<Article[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [expandedId, setExpandedId] = useState<number | null>(null)
  const [articleContent, setArticleContent] = useState<ArticleContent | null>(null)
  const [contentLoading, setContentLoading] = useState(false)

  const fetchInbox = async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await fetch('/api/inbox')
      if (!res.ok) throw new Error('加载失败')
      const json = await res.json()
      setArticles(json.articles || [])
    } catch (e) {
      setError(e instanceof Error ? e.message : '未知错误')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchInbox() }, [])

  const toggleArticle = async (article: Article) => {
    if (expandedId === article.id) {
      setExpandedId(null)
      setArticleContent(null)
      return
    }
    setExpandedId(article.id)
    setContentLoading(true)
    setArticleContent(null)
    try {
      const res = await fetch(`/api/inbox/article?file=${encodeURIComponent(article.file)}`)
      const data = await res.json()
      setArticleContent(data)
    } catch {
      setArticleContent({ filename: article.file, title: article.title, content: '', size: 0, error: '加载失败' })
    } finally {
      setContentLoading(false)
    }
  }

  if (loading) {
    return (
      <div className="max-w-5xl mx-auto p-6">
        <h1 className="text-xl font-bold text-slate-900 mb-6">采集收件箱</h1>
        <div className="space-y-3">
          {SKELETON_ITEMS.map((i) => <Skeleton key={i} className="h-20 w-full" />)}
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="max-w-5xl mx-auto p-6">
        <h1 className="text-xl font-bold text-slate-900 mb-6">采集收件箱</h1>
        <EmptyState
          icon={<AlertCircle className="w-8 h-8 text-red-400" />}
          title="加载失败" description={error}
          action={<button onClick={fetchInbox} className="px-4 py-2 text-sm bg-primary text-white rounded-lg hover:bg-primary/90">重试</button>}
        />
      </div>
    )
  }

  if (!articles || articles.length === 0) {
    return (
      <div className="max-w-5xl mx-auto p-6">
        <h1 className="text-xl font-bold text-slate-900 mb-6">采集收件箱</h1>
        <EmptyState title="暂无采集文章" description="等待飞书群消息同步" />
      </div>
    )
  }

  const analyzed = articles.filter(a => a.status.includes('已分析')).length
  const archived = articles.filter(a => a.status.includes('已归档')).length

  return (
    <div className="max-w-5xl mx-auto p-6">
      <div className="flex items-center justify-between mb-2">
        <div>
          <h1 className="text-xl font-bold text-slate-900">采集收件箱</h1>
          <p className="text-sm text-slate-500 mt-1">飞书「头条采集箱」群同步的行业文章</p>
        </div>
        <div className="flex items-center gap-3 text-sm text-slate-500">
          <span className="flex items-center gap-1"><CheckCircle2 className="w-4 h-4 text-green-500" /> 已分析 {analyzed}</span>
          <span className="flex items-center gap-1"><Archive className="w-4 h-4 text-blue-500" /> 已归档 {archived}</span>
          <span className="font-semibold text-slate-700">{articles.length} 篇</span>
        </div>
      </div>

      <div className="mb-4 p-3 bg-blue-50 border border-blue-100 rounded-lg text-xs text-blue-700 flex items-center gap-2">
        <ExternalLink className="w-3.5 h-3.5 shrink-0" />
        来源：飞书「头条采集箱」群 · 最后同步：2026-07-18 · 飞书连接：✅ lark-cli
      </div>

      <div className="space-y-2">
        {articles.map((article) => {
          const isExpanded = expandedId === article.id
          return (
            <Card key={article.id} className={`hover:border-primary/30 transition-colors ${isExpanded ? 'border-primary/40 ring-1 ring-primary/10' : ''}`}>
              <CardContent className="p-4">
                <div className="flex items-start justify-between gap-4">
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-1">
                      <span className="text-xs text-slate-400 font-mono">#{article.id}</span>
                      <h3
                        className="text-sm font-semibold text-slate-800 hover:text-primary transition-colors cursor-pointer truncate"
                        onClick={() => toggleArticle(article)}
                      >{article.title}</h3>
                      {article.type === 'PPT图片' ? (
                        <Badge variant="warning"><Image className="w-3 h-3" /> PPT</Badge>
                      ) : (
                        <Badge variant="default"><FileText className="w-3 h-3" /> 文本</Badge>
                      )}
                    </div>
                    <div className="flex items-center gap-3 text-xs text-slate-500">
                      {article.author && article.author !== '—' && <span>{article.author}</span>}
                      <span>{article.date}</span>
                      <span className="text-slate-400">{article.file}</span>
                    </div>
                    {/* 展开的文章全文 */}
                    {isExpanded && (
                      <div className="mt-3 border-t border-slate-100 pt-3">
                        {contentLoading ? (
                          <div className="flex items-center gap-2 text-sm text-slate-400 py-4">
                            <Loader2 className="w-4 h-4 animate-spin" />加载文章中...
                          </div>
                        ) : articleContent?.error ? (
                          <p className="text-sm text-red-500 py-2">{articleContent.error}</p>
                        ) : articleContent?.content ? (
                          <div className="text-sm text-slate-700 leading-relaxed max-h-96 overflow-y-auto whitespace-pre-wrap font-sans bg-slate-50 rounded-lg p-4 border border-slate-100">
                            {articleContent.content}
                          </div>
                        ) : null}
                      </div>
                    )}
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    <Badge variant={article.status.includes('已分析') ? 'success' : article.status.includes('已归档') ? 'info' : 'default'}>
                      {article.status.replace('✅ ', '')}
                    </Badge>
                    <button
                      onClick={() => toggleArticle(article)}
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
    </div>
  )
}
