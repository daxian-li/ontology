'use client'

import { useState, useEffect } from 'react'
import { ConceptList } from '@/components/knowledge/ConceptList'
import { EnterpriseProfile } from '@/components/knowledge/EnterpriseProfile'
import { OntologyCanvas } from '@/components/knowledge/OntologyCanvas'
import { Card, CardContent, CardHeader } from '@/components/ui/Card'
import { Skeleton } from '@/components/ui/Skeleton'
import { Badge } from '@/components/ui/Badge'
import { EmptyState } from '@/components/ui/EmptyState'
import { api } from '@/lib/api'
import { Network, GitBranch, BookOpen, Hash, Upload, FileText, CheckCircle, Clock } from 'lucide-react'

interface GraphNode {
  id: number
  label: string
  node_type: 'axiom' | 'theorem' | 'corollary'
  domain: string
  x: number
  y: number
}

interface GraphEdge {
  source: number
  target: number
  edge_type: string
}

interface Concept extends GraphNode {
  edge_count?: number
}

export function KnowledgeBrowser() {
  const [concepts, setConcepts] = useState<Concept[]>([])
  const [nodes, setNodes] = useState<GraphNode[]>([])
  const [edges, setEdges] = useState<GraphEdge[]>([])
  const [selectedId, setSelectedId] = useState<number | undefined>()
  const [loading, setLoading] = useState(true)
  const [rightTab, setRightTab] = useState<'detail' | 'concepts'>('detail')

  useEffect(() => {
    loadGraph()
  }, [])

  async function loadGraph() {
    try {
      const data: any = await api.get('/knowledge/search?q=&top_k=50')
      const results = data.results || []

      const graphNodes: GraphNode[] = []
      const graphEdges: GraphEdge[] = []
      const conceptList: Concept[] = []
      const nodeMap = new Map<number, any>()

      for (const item of results) {
        if (item.type === 'kg_node') {
          const node: GraphNode = {
            id: item.id,
            label: item.title,
            node_type: item.node_type || 'corollary',
            domain: item.domain || 'unknown',
            x: 0, y: 0,
          }
          graphNodes.push(node)
          conceptList.push({ ...node, edge_count: 0 })
          nodeMap.set(item.id, node)
        }
      }

      // Load edges via graph traversal
      if (graphNodes.length > 0) {
        try {
          const traverseData: any = await api.get(`/reasoning/graph/traverse/${graphNodes[0].id}?max_depth=2`)
          const rawEdges = traverseData.edges || []
          for (const edge of rawEdges) {
            graphEdges.push({
              source: edge.source_id || edge.source,
              target: edge.target_id || edge.target,
              edge_type: edge.edge_type || 'relates_to',
            })
          }
        } catch { /* edges not loaded */ }
      }

      // Update edge counts
      for (const edge of graphEdges) {
        const src = conceptList.find(c => c.id === edge.source)
        const tgt = conceptList.find(c => c.id === edge.target)
        if (src) src.edge_count = (src.edge_count || 0) + 1
        if (tgt) tgt.edge_count = (tgt.edge_count || 0) + 1
      }

      setNodes(graphNodes)
      setEdges(graphEdges)
      setConcepts(conceptList)
    } catch { /* ignore */ }
    setLoading(false)
  }

  const selectedNode = nodes.find(n => n.id === selectedId)

  if (loading) {
    return (
      <div className="flex h-full">
        <aside className="w-64 border-r border-slate-200 p-4 space-y-2">
          <Skeleton className="h-8 w-full" />
          <Skeleton className="h-8 w-full" />
          <Skeleton className="h-32 w-full" />
        </aside>
        <main className="flex-1">
          <Skeleton className="h-full w-full" />
        </main>
      </div>
    )
  }

  return (
    <div className="flex h-full">
      {/* 左侧：概念列表 + 企业档案 */}
      <aside className="w-72 border-r border-slate-200 bg-white flex flex-col shrink-0">
        <ConceptList
          concepts={concepts}
          onSelect={setSelectedId}
          selectedId={selectedId}
          className="flex-1"
        />
        <div className="border-t border-slate-200 max-h-[50%] overflow-y-auto">
          <EnterpriseProfile />
          {/* 已上传文档 */}
          <div className="border-t border-slate-100 px-4 py-3">
            <h4 className="text-xs font-semibold text-slate-500 flex items-center gap-1.5 mb-2">
              <Upload className="w-3.5 h-3.5" /> 已上传文档
            </h4>
            <div className="text-xs text-slate-400 space-y-1">
              <div className="flex items-center gap-2">
                <CheckCircle className="w-3 h-3 text-success" />
                <span>增值税进项抵扣手册.pdf</span>
                <Clock className="w-3 h-3 ml-auto" />
              </div>
              <div className="flex items-center gap-2">
                <CheckCircle className="w-3 h-3 text-success" />
                <span>企业所得税优惠目录.xlsx</span>
                <Clock className="w-3 h-3 ml-auto" />
              </div>
            </div>
          </div>
        </div>
      </aside>

      {/* 中间：图谱 */}
      <main className="flex-1 flex flex-col min-w-0">
        <div className="flex-1 relative">
          <OntologyCanvas
            nodes={nodes}
            edges={edges}
            selectedNodeId={selectedId}
            onSelectNode={setSelectedId}
            className="h-full"
          />
        </div>
      </main>

      {/* 右侧：节点详情 / 提取概念 */}
      <aside className="w-72 border-l border-slate-200 bg-white shrink-0 overflow-y-auto flex flex-col">
        {/* Tab 切换 */}
        <div className="flex border-b border-slate-200 shrink-0">
          <button
            onClick={() => setRightTab('detail')}
            className={`flex-1 py-2 text-xs font-medium text-center transition-colors ${
              rightTab === 'detail' ? 'text-primary border-b-2 border-primary' : 'text-slate-400 hover:text-slate-600'
            }`}
          >
            节点详情
          </button>
          <button
            onClick={() => setRightTab('concepts')}
            className={`flex-1 py-2 text-xs font-medium text-center transition-colors ${
              rightTab === 'concepts' ? 'text-primary border-b-2 border-primary' : 'text-slate-400 hover:text-slate-600'
            }`}
          >
            提取概念
          </button>
        </div>

        {rightTab === 'detail' ? (
          selectedNode ? (
            <div className="p-4 space-y-4">
              <div>
                <h3 className="text-base font-semibold text-slate-800">{selectedNode.label}</h3>
                <div className="flex gap-2 mt-2">
                  <Badge variant={selectedNode.node_type === 'axiom' ? 'danger' : selectedNode.node_type === 'theorem' ? 'info' : 'default'}>
                    {selectedNode.node_type === 'axiom' ? '公理' : selectedNode.node_type === 'theorem' ? '定理' : '推论'}
                  </Badge>
                  <Badge variant="default">
                    <BookOpen className="w-3 h-3 mr-0.5" />
                    {selectedNode.domain}
                  </Badge>
                </div>
              </div>

              <Card>
                <CardHeader className="py-2 px-3">
                  <span className="text-xs font-semibold text-slate-600 flex items-center gap-1.5">
                    <GitBranch className="w-3.5 h-3.5" /> 关联关系
                  </span>
                </CardHeader>
                <CardContent className="p-3 pt-0">
                  {edges.filter(e => e.source === selectedNode.id || e.target === selectedNode.id).length === 0 ? (
                    <p className="text-xs text-slate-400">暂无关联关系</p>
                  ) : (
                    <div className="space-y-1.5">
                      {edges
                        .filter(e => e.source === selectedNode.id || e.target === selectedNode.id)
                        .slice(0, 10)
                        .map((edge, i) => {
                          const otherId = edge.source === selectedNode.id ? edge.target : edge.source
                          const otherNode = nodes.find(n => n.id === otherId)
                          return (
                            <div key={i} className="flex items-center gap-2 text-xs py-1">
                              <span className="text-primary font-medium">{edge.edge_type}</span>
                              <span className="text-slate-500">
                                {edge.source === selectedNode.id ? '→' : '←'}
                              </span>
                              <button
                                onClick={() => setSelectedId(otherId)}
                                className="text-slate-700 hover:text-primary truncate"
                              >
                                {otherNode?.label || `Node #${otherId}`}
                              </button>
                            </div>
                          )
                        })}
                    </div>
                  )}
                </CardContent>
              </Card>

              <Card>
                <CardContent className="p-3">
                  <div className="grid grid-cols-2 gap-2 text-center">
                    <div>
                      <p className="text-lg font-semibold text-primary">
                        {edges.filter(e => e.source === selectedNode.id).length}
                      </p>
                      <p className="text-xs text-slate-400">出边</p>
                    </div>
                    <div>
                      <p className="text-lg font-semibold text-warning">
                        {edges.filter(e => e.target === selectedNode.id).length}
                      </p>
                      <p className="text-xs text-slate-400">入边</p>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </div>
          ) : (
            <div className="p-6 text-center">
              <Network className="w-8 h-8 text-slate-300 mx-auto mb-2" />
              <p className="text-sm text-slate-400">选择一个节点查看详情</p>
              <p className="text-xs text-slate-300 mt-1">{nodes.length} 个节点, {edges.length} 条边</p>
            </div>
          )
        ) : (
          /* 提取概念列表 */
          <div className="flex-1 overflow-y-auto p-3">
            {concepts.length === 0 ? (
              <EmptyState icon={<FileText className="w-6 h-6" />} title="暂无提取概念" description="上传文档后自动提取" />
            ) : (
              <div className="space-y-1.5">
                {concepts.map(c => (
                  <button
                    key={c.id}
                    onClick={() => { setSelectedId(c.id); setRightTab('detail') }}
                    className="w-full text-left p-2 rounded-lg hover:bg-slate-50 transition-colors"
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-sm font-medium text-slate-700 truncate">{c.label}</span>
                      <Badge variant={c.node_type === 'axiom' ? 'danger' : c.node_type === 'theorem' ? 'info' : 'default'}>
                        {c.node_type === 'axiom' ? '公理' : c.node_type === 'theorem' ? '定理' : '推论'}
                      </Badge>
                    </div>
                    <div className="flex items-center gap-2 text-xs text-slate-400 mt-0.5">
                      <span>{c.domain}</span>
                      {c.edge_count !== undefined && (
                        <span className="flex items-center gap-1">
                          <GitBranch className="w-3 h-3" />
                          {c.edge_count}
                        </span>
                      )}
                    </div>
                  </button>
                ))}
              </div>
            )}
          </div>
        )}
      </aside>
    </div>
  )
}
