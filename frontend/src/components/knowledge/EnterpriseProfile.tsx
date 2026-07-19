'use client'

import { useState, useEffect } from 'react'
import { Card, CardContent, CardHeader } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'
import { Badge } from '@/components/ui/Badge'
import { Skeleton } from '@/components/ui/Skeleton'
import { api } from '@/lib/api'
import { Building2, Pencil, Plus, Trash2, X, Check, Hash, Briefcase, TrendingUp } from 'lucide-react'

interface Enterprise {
  id: number
  name: string
  tax_id?: string
  taxpayer_type: string
  industry?: string
  scale?: string
}

const taxpayerLabels: Record<string, string> = {
  general: '一般纳税人',
  small: '小规模纳税人',
}

const scaleLabels: Record<string, string> = {
  small: '小型',
  medium: '中型',
  large: '大型',
}

export function EnterpriseProfile() {
  const [enterprises, setEnterprises] = useState<Enterprise[]>([])
  const [loading, setLoading] = useState(true)
  const [editing, setEditing] = useState<Enterprise | null>(null)
  const [creating, setCreating] = useState(false)
  const [form, setForm] = useState({ name: '', tax_id: '', taxpayer_type: 'general', industry: '', scale: 'small' })

  useEffect(() => { loadEnterprises() }, [])

  async function loadEnterprises() {
    try {
      const data: any = await api.get('/enterprises')
      setEnterprises(data.enterprises || [])
    } catch { /* ignore */ }
    setLoading(false)
  }

  function resetForm() {
    setForm({ name: '', tax_id: '', taxpayer_type: 'general', industry: '', scale: 'small' })
    setCreating(false)
    setEditing(null)
  }

  async function handleCreate() {
    try {
      await api.post('/enterprises', form)
      resetForm()
      loadEnterprises()
    } catch { /* ignore */ }
  }

  async function handleUpdate() {
    if (!editing) return
    try {
      await api.put(`/enterprises/${editing.id}`, form)
      resetForm()
      loadEnterprises()
    } catch { /* ignore */ }
  }

  async function handleDelete(id: number) {
    try {
      await api.delete(`/enterprises/${id}`)
      loadEnterprises()
    } catch { /* ignore */ }
  }

  function startEdit(enterprise: Enterprise) {
    setEditing(enterprise)
    setForm({
      name: enterprise.name,
      tax_id: enterprise.tax_id || '',
      taxpayer_type: enterprise.taxpayer_type,
      industry: enterprise.industry || '',
      scale: enterprise.scale || 'small',
    })
    setCreating(true)
  }

  if (loading) {
    return (
      <div className="space-y-3 p-4">
        <Skeleton className="h-20 w-full" />
        <Skeleton className="h-20 w-full" />
      </div>
    )
  }

  return (
    <div className="p-4 space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold text-slate-700 flex items-center gap-2">
          <Building2 className="w-4 h-4" /> 企业档案
        </h3>
        {!creating && (
          <Button variant="ghost" size="sm" onClick={() => setCreating(true)}>
            <Plus className="w-3.5 h-3.5" /> 添加
          </Button>
        )}
      </div>

      {/* 新建/编辑表单 */}
      {creating && (
        <Card className="border-primary/50">
          <CardHeader className="flex items-center justify-between py-3 px-4">
            <span className="text-sm font-medium">{editing ? '编辑企业' : '添加企业'}</span>
            <button onClick={resetForm} className="text-slate-400 hover:text-slate-600">
              <X className="w-4 h-4" />
            </button>
          </CardHeader>
          <CardContent className="px-4 pb-4 space-y-2.5">
            <input
              type="text" placeholder="企业名称 *"
              value={form.name} onChange={e => setForm({ ...form, name: e.target.value })}
              className="w-full px-3 py-2 text-sm border rounded-lg focus:outline-none focus:border-primary"
            />
            <input
              type="text" placeholder="税号"
              value={form.tax_id} onChange={e => setForm({ ...form, tax_id: e.target.value })}
              className="w-full px-3 py-2 text-sm border rounded-lg focus:outline-none focus:border-primary"
            />
            <div className="flex gap-2">
              <select
                value={form.taxpayer_type}
                onChange={e => setForm({ ...form, taxpayer_type: e.target.value })}
                className="flex-1 px-3 py-2 text-sm border rounded-lg focus:outline-none focus:border-primary"
              >
                <option value="general">一般纳税人</option>
                <option value="small">小规模纳税人</option>
              </select>
              <select
                value={form.scale}
                onChange={e => setForm({ ...form, scale: e.target.value })}
                className="flex-1 px-3 py-2 text-sm border rounded-lg focus:outline-none focus:border-primary"
              >
                <option value="small">小型</option>
                <option value="medium">中型</option>
                <option value="large">大型</option>
              </select>
            </div>
            <input
              type="text" placeholder="所属行业"
              value={form.industry} onChange={e => setForm({ ...form, industry: e.target.value })}
              className="w-full px-3 py-2 text-sm border rounded-lg focus:outline-none focus:border-primary"
            />
            <div className="flex gap-2 pt-1">
              <Button variant="primary" size="sm" onClick={editing ? handleUpdate : handleCreate} disabled={!form.name}>
                <Check className="w-3.5 h-3.5" /> {editing ? '保存' : '创建'}
              </Button>
              <Button variant="ghost" size="sm" onClick={resetForm}>取消</Button>
            </div>
          </CardContent>
        </Card>
      )}

      {/* 企业列表 */}
      {enterprises.map(enterprise => (
        <Card key={enterprise.id} className="hover:border-primary/30 transition-colors">
          <CardContent className="p-3">
            <div className="flex items-start justify-between">
              <div>
                <h4 className="text-sm font-semibold text-slate-800">{enterprise.name}</h4>
                <div className="flex flex-wrap gap-1.5 mt-1.5">
                  {enterprise.tax_id && (
                    <span className="inline-flex items-center gap-1 text-xs text-slate-500">
                      <Hash className="w-3 h-3" /> {enterprise.tax_id}
                    </span>
                  )}
                  <Badge variant={enterprise.taxpayer_type === 'general' ? 'info' : 'default'}>
                    {taxpayerLabels[enterprise.taxpayer_type] || enterprise.taxpayer_type}
                  </Badge>
                  {enterprise.scale && (
                    <Badge variant="default">
                      <TrendingUp className="w-3 h-3 mr-0.5" />
                      {scaleLabels[enterprise.scale] || enterprise.scale}
                    </Badge>
                  )}
                  {enterprise.industry && (
                    <Badge variant="default">
                      <Briefcase className="w-3 h-3 mr-0.5" />
                      {enterprise.industry}
                    </Badge>
                  )}
                </div>
              </div>
              <div className="flex gap-1">
                <button
                  onClick={() => startEdit(enterprise)}
                  className="p-1.5 text-slate-400 hover:text-primary rounded transition-colors"
                >
                  <Pencil className="w-3.5 h-3.5" />
                </button>
                <button
                  onClick={() => handleDelete(enterprise.id)}
                  className="p-1.5 text-slate-400 hover:text-danger rounded transition-colors"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>
          </CardContent>
        </Card>
      ))}

      {enterprises.length === 0 && !creating && (
        <div className="text-center py-8">
          <Building2 className="w-8 h-8 text-slate-300 mx-auto mb-2" />
          <p className="text-sm text-slate-400">还没有添加企业</p>
          <Button variant="ghost" size="sm" className="mt-2" onClick={() => setCreating(true)}>
            <Plus className="w-3.5 h-3.5" /> 添加企业
          </Button>
        </div>
      )}
    </div>
  )
}
