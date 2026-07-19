'use client'

import { useEffect, useState, useCallback } from 'react'
import { useRouter, usePathname } from 'next/navigation'
import { getToken, setToken, clearToken, isAuthenticated } from '@/lib/api'

interface AuthState {
  checked: boolean
  authenticated: boolean
  demoLogin: () => void
  logout: () => void
}

export function useAuth(): AuthState {
  const router = useRouter()
  const pathname = usePathname()
  const [checked, setChecked] = useState(false)

  useEffect(() => {
    const authed = isAuthenticated()
    if (!authed && pathname !== '/login') {
      router.push('/login')
    }
    setChecked(true)
  }, [router, pathname])

  const demoLogin = useCallback(() => {
    const token = 'demo-' + Date.now().toString(36)
    setToken(token)
    router.push('/dashboard')
  }, [router])

  const logout = useCallback(() => {
    clearToken()
    router.push('/login')
  }, [router])

  return { checked, authenticated: isAuthenticated(), demoLogin, logout }
}
