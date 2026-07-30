import axios, { AxiosError } from 'axios'
import type { InternalAxiosRequestConfig } from 'axios'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '',
  withCredentials: true,
})

let accessToken: string | null = localStorage.getItem('cda_access')
let refreshing: Promise<string | null> | null = null

export function setAccessToken(token: string | null) {
  accessToken = token
  if (token) localStorage.setItem('cda_access', token)
  else localStorage.removeItem('cda_access')
}

export function getAccessToken() {
  return accessToken
}

api.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  if (accessToken) {
    config.headers.Authorization = `Bearer ${accessToken}`
  }
  return config
})

api.interceptors.response.use(
  (r) => r,
  async (error: AxiosError) => {
    const original = error.config as InternalAxiosRequestConfig & { _retry?: boolean }
    if (error.response?.status === 401 && original && !original._retry && !original.url?.includes('/auth/refresh')) {
      original._retry = true
      if (!refreshing) {
        refreshing = api
          .post('/api/auth/refresh')
          .then((res) => {
            const token = res.data?.data?.access_token as string | undefined
            if (token) {
              setAccessToken(token)
              return token
            }
            setAccessToken(null)
            return null
          })
          .catch(() => {
            setAccessToken(null)
            return null
          })
          .finally(() => {
            refreshing = null
          })
      }
      const token = await refreshing
      if (token) {
        original.headers.Authorization = `Bearer ${token}`
        return api(original)
      }
    }
    return Promise.reject(error)
  },
)

export type ApiEnvelope<T> = {
  success: boolean
  data: T
  error: { code: string; message: string } | null
}

export default api
