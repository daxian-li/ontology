'use client'

import { useState } from 'react'
import { useAuth } from '@/hooks/useAuth'

export default function LoginPage() {
  const [loading, setLoading] = useState(false)
  const { demoLogin } = useAuth()

  const handleDemoLogin = () => {
    setLoading(true)
    // MVP 暂用 localStorage — V1.0 迁移至 httpOnly Cookie
    demoLogin()
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 to-slate-100">
      <div className="bg-white rounded-2xl shadow-sm border border-slate-200 p-8 w-full max-w-sm">
        <div className="text-center mb-6">
          <div className="w-12 h-12 bg-primary rounded-xl flex items-center justify-center mx-auto mb-3">
            <span className="text-white font-bold text-xl">策</span>
          </div>
          <h1 className="text-2xl font-bold text-slate-900">源策 YCA</h1>
          <p className="text-sm text-slate-500 mt-1">你的财税决策顾问</p>
        </div>

        <div className="space-y-3">
          <button
            onClick={handleDemoLogin}
            disabled={loading}
            className="w-full py-2.5 text-sm text-white bg-primary hover:bg-blue-700 disabled:opacity-50 rounded-lg transition-colors"
          >
            {loading ? '进入中...' : '进入演示模式（跳过登录）'}
          </button>
        </div>

        <p className="text-xs text-slate-400 text-center mt-6">
          V0.1 MVP · 本地开发版本
        </p>
      </div>
    </div>
  )
}
