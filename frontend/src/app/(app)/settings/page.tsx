'use client'

import { useState } from 'react'
import { Card, CardHeader, CardContent } from '@/components/ui/Card'

export default function SettingsPage() {
  const [apiUrl, setApiUrl] = useState(
    typeof window !== 'undefined' ? localStorage.getItem('yca_api_url') || 'http://localhost:8070' : ''
  )
  const [enterprise, setEnterprise] = useState({
    name: '',
    tax_id: '',
    taxpayer_type: 'general',
    industry: '',
    scale: 'small',
  })

  const handleSave = () => {
    localStorage.setItem('yca_api_url', apiUrl)
    alert('设置已保存')
  }

  const handleEnterpriseSave = () => {
    localStorage.setItem('yca_enterprise', JSON.stringify(enterprise))
    alert('企业信息已保存')
  }

  const handleClearCache = () => {
    if (confirm('确认清除所有本地缓存？这将移除会话数据。')) {
      localStorage.clear()
      alert('缓存已清除，请刷新页面。')
    }
  }

  return (
    <div className="flex-1 overflow-auto p-6 max-w-2xl mx-auto">
      <h1 className="text-2xl font-bold mb-6">设置</h1>

      <div className="space-y-6">
        {/* 企业信息 */}
        <Card>
          <CardHeader>企业信息</CardHeader>
          <CardContent>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">企业名称</label>
                <input
                  type="text"
                  value={enterprise.name}
                  onChange={(e) => setEnterprise(prev => ({ ...prev, name: e.target.value }))}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary/50"
                  placeholder="输入企业名称"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">纳税人识别号</label>
                <input
                  type="text"
                  value={enterprise.tax_id}
                  onChange={(e) => setEnterprise(prev => ({ ...prev, tax_id: e.target.value }))}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary/50"
                  placeholder="统一社会信用代码"
                />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">纳税人身份</label>
                  <select
                    value={enterprise.taxpayer_type}
                    onChange={(e) => setEnterprise(prev => ({ ...prev, taxpayer_type: e.target.value }))}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary/50"
                  >
                    <option value="general">一般纳税人</option>
                    <option value="small_scale">小规模纳税人</option>
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">行业</label>
                  <input
                    type="text"
                    value={enterprise.industry}
                    onChange={(e) => setEnterprise(prev => ({ ...prev, industry: e.target.value }))}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary/50"
                    placeholder="例如：信息技术"
                  />
                </div>
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">企业规模</label>
                <select
                  value={enterprise.scale}
                  onChange={(e) => setEnterprise(prev => ({ ...prev, scale: e.target.value }))}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary/50"
                >
                  <option value="small">小型</option>
                  <option value="medium">中型</option>
                  <option value="large">大型</option>
                </select>
              </div>
              <button
                onClick={handleEnterpriseSave}
                className="px-4 py-2 bg-primary text-white rounded-lg text-sm hover:bg-primary/90 transition-colors"
              >
                保存企业信息
              </button>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>API 连接</CardHeader>
          <CardContent>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">
                  API 地址
                </label>
                <input
                  type="text"
                  value={apiUrl}
                  onChange={(e) => setApiUrl(e.target.value)}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary/50"
                  placeholder="http://localhost:8070"
                />
                <p className="text-xs text-slate-400 mt-1">
                  OOE 引擎后端地址，默认 http://localhost:8070
                </p>
              </div>
              <button
                onClick={handleSave}
                className="px-4 py-2 bg-primary text-white rounded-lg text-sm hover:bg-primary/90 transition-colors"
              >
                保存设置
              </button>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>模型配置</CardHeader>
          <CardContent>
            <div className="space-y-3">
              <div className="flex items-center justify-between py-2">
                <div>
                  <p className="text-sm font-medium text-slate-700">主模型</p>
                  <p className="text-xs text-slate-400">Kimi — 提取和推理</p>
                </div>
                <span className="text-xs bg-green-100 text-green-700 px-2 py-1 rounded-full">
                  已连接
                </span>
              </div>
              <div className="flex items-center justify-between py-2">
                <div>
                  <p className="text-sm font-medium text-slate-700">辅助模型</p>
                  <p className="text-xs text-slate-400">DeepSeek — 双模型仲裁</p>
                </div>
                <span className="text-xs bg-green-100 text-green-700 px-2 py-1 rounded-full">
                  已连接
                </span>
              </div>
              <div className="flex items-center justify-between py-2">
                <div>
                  <p className="text-sm font-medium text-slate-700">备用模型</p>
                  <p className="text-xs text-slate-400">Qwen3 — 轮替备用</p>
                </div>
                <span className="text-xs bg-yellow-100 text-yellow-700 px-2 py-1 rounded-full">
                  待配置
                </span>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>存储与缓存</CardHeader>
          <CardContent>
            <div className="space-y-3">
              <div className="flex items-center justify-between py-2">
                <div>
                  <p className="text-sm font-medium text-slate-700">本地数据库</p>
                  <p className="text-xs text-slate-400">SQLite FTS5 — 项目根目录</p>
                </div>
                <span className="text-xs bg-green-100 text-green-700 px-2 py-1 rounded-full">
                  正常
                </span>
              </div>
              <div className="flex items-center justify-between py-2">
                <div>
                  <p className="text-sm font-medium text-slate-700">向量数据库</p>
                  <p className="text-xs text-slate-400">ChromaDB Embedded — 本地内嵌</p>
                </div>
                <span className="text-xs bg-green-100 text-green-700 px-2 py-1 rounded-full">
                  正常
                </span>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>版本信息</CardHeader>
          <CardContent>
            <div className="space-y-2 text-sm text-slate-600">
              <p>源策 YCA V0.1 MVP</p>
              <p>OOE OntoOrigin Engine V1.0</p>
              <p className="text-xs text-slate-400">本体驱动企业决策Agent</p>
            </div>
          </CardContent>
        </Card>

        <div className="flex justify-end">
          <button
            onClick={handleClearCache}
            className="px-4 py-2 text-red-600 border border-red-200 rounded-lg text-sm hover:bg-red-50 transition-colors"
          >
            清除本地缓存
          </button>
        </div>
      </div>
    </div>
  )
}
