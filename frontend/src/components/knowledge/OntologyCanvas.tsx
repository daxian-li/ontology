'use client'

import { useState, useCallback, useMemo } from 'react'
import { cn } from '@/lib/utils'
import { Maximize2, Minimize2, ZoomIn, ZoomOut, RotateCcw } from 'lucide-react'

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

interface OntologyCanvasProps {
  nodes: GraphNode[]
  edges: GraphEdge[]
  selectedNodeId?: number
  onSelectNode: (id: number) => void
  className?: string
}

const NODE_COLORS: Record<string, { fill: string; stroke: string; text: string }> = {
  axiom: { fill: '#FEE2E2', stroke: '#DC2626', text: '#991B1B' },
  theorem: { fill: '#DBEAFE', stroke: '#2563EB', text: '#1E40AF' },
  corollary: { fill: '#F3F4F6', stroke: '#6B7280', text: '#374151' },
}

const NODE_RADIUS = 36

const EDGE_LABELS: Record<string, string> = {
  derives_from: '推导自',
  sourced_from: '法规来源',
  constrains: '约束',
  depends_on: '前提依赖',
  applies_to: '适用范围',
  relates_to: '关联',
  contradicts: '矛盾',
  supersedes: '替代',
  triggers: '触发',
  affects: '影响',
  requires: '需要',
  has_evidence: '证据',
}

const NODE_TYPE_LABELS: Record<string, string> = {
  axiom: '公理',
  theorem: '定理',
  corollary: '推论',
}

function layoutNodes(nodes: GraphNode[], edges: GraphEdge[]): GraphNode[] {
  if (nodes.length === 0) return []

  // Simple force-directed-ish layout
  const positioned = nodes.map((n, i) => {
    if (n.x !== 0 || n.y !== 0) return { ...n }

    const angle = (2 * Math.PI * i) / nodes.length
    const radius = Math.max(200, nodes.length * 18)
    return {
      ...n,
      x: 400 + radius * Math.cos(angle),
      y: 300 + radius * Math.sin(angle),
    }
  })

  // Simple repulsion to spread nodes
  for (let iter = 0; iter < 50; iter++) {
    for (let i = 0; i < positioned.length; i++) {
      let fx = 0, fy = 0
      for (let j = 0; j < positioned.length; j++) {
        if (i === j) continue
        const dx = positioned[i].x - positioned[j].x
        const dy = positioned[i].y - positioned[j].y
        const dist = Math.sqrt(dx * dx + dy * dy) || 1
        const force = 2000 / (dist * dist)
        fx += (dx / dist) * force
        fy += (dy / dist) * force
      }
      // Edge attraction
      for (const edge of edges) {
        let other: number | undefined
        if (edge.source === positioned[i].id) other = edge.target
        else if (edge.target === positioned[i].id) other = edge.source
        if (other === undefined) continue
        const target = positioned.find(n => n.id === other)
        if (!target) continue
        const dx = target.x - positioned[i].x
        const dy = target.y - positioned[i].y
        const dist = Math.sqrt(dx * dx + dy * dy) || 1
        fx += dx * 0.01
        fy += dy * 0.01
      }
      positioned[i].x += fx * 0.1
      positioned[i].y += fy * 0.1
      positioned[i].x = Math.max(60, Math.min(740, positioned[i].x))
      positioned[i].y = Math.max(60, Math.min(540, positioned[i].y))
    }
  }

  return positioned
}

export function OntologyCanvas({ nodes, edges, selectedNodeId, onSelectNode, className }: OntologyCanvasProps) {
  const [scale, setScale] = useState(1)
  const [fullscreen, setFullscreen] = useState(false)

  const positioned = useMemo(() => layoutNodes(nodes, edges), [nodes, edges])

  const edgeSet = useMemo(() => {
    const map = new Map<string, string>()
    for (const e of edges) map.set(`${e.source}-${e.target}`, e.edge_type)
    return map
  }, [edges])

  const viewBox = `0 0 1000 700`

  return (
    <div className={cn('relative bg-slate-50 rounded-xl overflow-hidden', fullscreen ? 'fixed inset-0 z-50' : 'h-full', className)}>
      {/* 工具栏 */}
      <div className="absolute top-3 right-3 flex gap-1 z-10">
        <button
          onClick={() => setScale(s => Math.min(2, s + 0.2))}
          className="p-1.5 bg-white border rounded-md hover:bg-slate-50"
          title="放大"
        >
          <ZoomIn className="w-4 h-4 text-slate-600" />
        </button>
        <button
          onClick={() => setScale(s => Math.max(0.3, s - 0.2))}
          className="p-1.5 bg-white border rounded-md hover:bg-slate-50"
          title="缩小"
        >
          <ZoomOut className="w-4 h-4 text-slate-600" />
        </button>
        <button
          onClick={() => setScale(1)}
          className="p-1.5 bg-white border rounded-md hover:bg-slate-50"
          title="重置"
        >
          <RotateCcw className="w-4 h-4 text-slate-600" />
        </button>
        <button
          onClick={() => setFullscreen(f => !f)}
          className="p-1.5 bg-white border rounded-md hover:bg-slate-50"
          title={fullscreen ? '退出全屏' : '全屏'}
        >
          {fullscreen ? <Minimize2 className="w-4 h-4 text-slate-600" /> : <Maximize2 className="w-4 h-4 text-slate-600" />}
        </button>
      </div>

      <svg
        viewBox={viewBox}
        className="w-full h-full"
        style={{ transform: `scale(${scale})`, transformOrigin: 'center' }}
      >
        {/* 边 */}
        {edges.map((edge, i) => {
          const source = positioned.find(n => n.id === edge.source)
          const target = positioned.find(n => n.id === edge.target)
          if (!source || !target) return null
          const sx = source.x, sy = source.y
          const tx = target.x, ty = target.y
          const dx = tx - sx, dy = ty - sy
          const dist = Math.sqrt(dx * dx + dy * dy) || 1
          const ux = dx / dist, uy = dy / dist
          const nx = sx + ux * NODE_RADIUS
          const ny = sy + uy * NODE_RADIUS
          const ex = tx - ux * NODE_RADIUS
          const ey = ty - uy * NODE_RADIUS

          return (
            <g key={i}>
              <line
                x1={nx} y1={ny} x2={ex} y2={ey}
                stroke="#CBD5E1" strokeWidth={1.5}
                markerEnd="url(#arrowhead)"
              />
              <text
                x={(sx + tx) / 2} y={(sy + ty) / 2 - 5}
                textAnchor="middle"
                className="text-[9px] fill-slate-400 select-none"
              >
                {EDGE_LABELS[edge.edge_type] || edge.edge_type}
              </text>
            </g>
          )
        })}

        <defs>
          <marker id="arrowhead" markerWidth="8" markerHeight="6" refX="8" refY="3" orient="auto">
            <polygon points="0 0, 8 3, 0 6" fill="#CBD5E1" />
          </marker>
        </defs>

        {/* 节点 */}
        {positioned.map(node => {
          const colors = NODE_COLORS[node.node_type] || NODE_COLORS.corollary
          const isSelected = node.id === selectedNodeId

          return (
            <g
              key={node.id}
              onClick={() => onSelectNode(node.id)}
              className="cursor-pointer"
            >
              <circle
                cx={node.x} cy={node.y} r={NODE_RADIUS}
                fill={colors.fill}
                stroke={isSelected ? '#0F172A' : colors.stroke}
                strokeWidth={isSelected ? 2.5 : 1.5}
                className="transition-all hover:opacity-80"
              />
              <text
                x={node.x}
                y={node.y - 6}
                textAnchor="middle"
                className={cn('text-[10px] font-semibold fill-current select-none')}
                style={{ color: colors.text }}
              >
                {node.label.length > 12 ? node.label.slice(0, 12) + '…' : node.label}
              </text>
              <text
                x={node.x}
                y={node.y + 12}
                textAnchor="middle"
                className="text-[8px] fill-slate-400 select-none"
              >
                {NODE_TYPE_LABELS[node.node_type] || node.node_type}
              </text>
            </g>
          )
        })}
      </svg>

      {/* Legend */}
      <div className="absolute bottom-3 left-3 flex gap-3 bg-white/90 rounded-lg px-3 py-1.5 border text-xs">
        {Object.entries(NODE_COLORS).map(([type, colors]) => (
          <span key={type} className="flex items-center gap-1.5">
            <span className="w-3 h-3 rounded-full border" style={{ background: colors.fill, borderColor: colors.stroke }} />
            {type === 'axiom' ? '公理' : type === 'theorem' ? '定理' : '推论'}
          </span>
        ))}
      </div>
    </div>
  )
}
