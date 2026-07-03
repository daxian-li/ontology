'use client'

import { useState } from 'react'

export default function LoginPage() {
  const [loading, setLoading] = useState(false)

  const handleDemoLogin = () => {
    setLoading(true)
    localStorage.setItem('access_token', 'demo-token')
    window.location.href = '/dashboard'
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 to-slate-100">
      <div className="bg-white rounded-2xl shadow-sm border border-slate-200 p-8 w-full max-w-sm">
        <div className="text-center mb-6">
          <h1 className="text-xl font-bold text-slate-900">{'{项目名称}'}</h1>
          <p className="text-sm text-slate-500 mt-1">{'{项目描述}'}</p>
        </div>

        <div className="space-y-3">
          <button
            onClick={handleDemoLogin}
            disabled={loading}
            className="w-full py-2.5 text-sm text-white bg-blue-600 hover:bg-blue-700 disabled:opacity-50 rounded-lg transition-colors"
          >
            {loading ? '进入...' : '进入演示模式（跳过登录）'}
          </button>
        </div>
      </div>
    </div>
  )
}
