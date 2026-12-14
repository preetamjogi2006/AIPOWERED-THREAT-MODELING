import axios from 'axios'

const rawApiOrigin = (import.meta.env.VITE_API_URL || '').trim().replace(/\/+$/, '')

const api = axios.create({
  baseURL: rawApiOrigin ? `${rawApiOrigin}/api` : '/api',
  headers: { 'Content-Type': 'application/json' },
})

export function getWebSocketUrl(userId, token) {
  const rawWsOrigin = (import.meta.env.VITE_WS_URL || '').trim().replace(/\/+$/, '')
  const wsOrigin = rawWsOrigin
    || (rawApiOrigin ? rawApiOrigin.replace(/^http/i, 'ws') : 'ws://localhost:8000')
  return `${wsOrigin}/ws/${userId}?token=${encodeURIComponent(token)}`
}

export function getStoredToken() {
  return localStorage.getItem('token') || sessionStorage.getItem('token')
}

export function clearAuthStorage() {
  localStorage.removeItem('token')
  localStorage.removeItem('user')
  sessionStorage.removeItem('token')
  sessionStorage.removeItem('user')
}

// Attach JWT token to every request
api.interceptors.request.use((config) => {
  const token = getStoredToken()
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// Auto-logout on 401 (skip redirect if already on login/reset-password)
api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      const path = window.location.pathname
      if (path !== '/login' && path !== '/reset-password') {
        clearAuthStorage()
        window.location.href = '/login?expired=1'
      }
    }
    return Promise.reject(err)
  }
)

export default api
