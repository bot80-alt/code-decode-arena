import { createContext, useContext, useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import api, { setAccessToken, getAccessToken } from '../services/api'
import type { ApiEnvelope } from '../services/api'

export type User = {
  id: number
  email: string
  name: string
  role: 'participant' | 'admin'
}

type AuthCtx = {
  user: User | null
  loading: boolean
  login: (email: string, password: string) => Promise<void>
  register: (name: string, email: string, password: string) => Promise<void>
  logout: () => Promise<void>
  refreshMe: () => Promise<void>
}

const Ctx = createContext<AuthCtx | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)

  const refreshMe = async () => {
    if (!getAccessToken()) {
      setUser(null)
      return
    }
    const res = await api.get<ApiEnvelope<User>>('/api/auth/me')
    if (res.data.success) setUser(res.data.data)
    else setUser(null)
  }

  useEffect(() => {
    ;(async () => {
      try {
        if (!getAccessToken()) {
          // try cookie refresh
          const res = await api.post<ApiEnvelope<{ access_token: string; user: User }>>('/api/auth/refresh')
          if (res.data.success) {
            setAccessToken(res.data.data.access_token)
            setUser(res.data.data.user)
          }
        } else {
          await refreshMe()
        }
      } catch {
        setUser(null)
      } finally {
        setLoading(false)
      }
    })()
  }, [])

  const login = async (email: string, password: string) => {
    const res = await api.post<ApiEnvelope<{ access_token: string; user: User }>>('/api/auth/login', {
      email,
      password,
    })
    if (!res.data.success) throw new Error(res.data.error?.message || 'Login failed')
    setAccessToken(res.data.data.access_token)
    setUser(res.data.data.user)
  }

  const register = async (name: string, email: string, password: string) => {
    const res = await api.post<ApiEnvelope<{ access_token: string; user: User }>>('/api/auth/register', {
      name,
      email,
      password,
    })
    if (!res.data.success) throw new Error(res.data.error?.message || 'Register failed')
    setAccessToken(res.data.data.access_token)
    setUser(res.data.data.user)
  }

  const logout = async () => {
    try {
      await api.post('/api/auth/logout')
    } finally {
      setAccessToken(null)
      setUser(null)
    }
  }

  return (
    <Ctx.Provider value={{ user, loading, login, register, logout, refreshMe }}>{children}</Ctx.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(Ctx)
  if (!ctx) throw new Error('useAuth outside provider')
  return ctx
}
