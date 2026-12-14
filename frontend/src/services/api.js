import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  headers: { 'Content-Type': 'application/json' },
})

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
