import React, { createContext, useContext, useState, useEffect, useRef, useCallback } from 'react'
import { clearAuthStorage } from '../services/api.js'

const AuthContext = createContext(null)

function getInitialAuth() {
  const storage = localStorage.getItem('token') ? localStorage : sessionStorage
  const token = storage.getItem('token')
  const rawUser = storage.getItem('user')
  if (!token || !rawUser) return { user: null, token: null }

  try {
    const payload = JSON.parse(atob(token.split('.')[1]))
    if (payload.exp && payload.exp * 1000 <= Date.now()) {
      clearAuthStorage()
      return { user: null, token: null }
    }
    return { user: JSON.parse(rawUser), token }
  } catch {
    clearAuthStorage()
    return { user: null, token: null }
  }
}

export function AuthProvider({ children }) {
  const initial = getInitialAuth()
  const [user, setUser] = useState(initial.user)
  const [token, setToken] = useState(initial.token)
  const [alerts, setAlerts] = useState([])
  const wsRef = useRef(null)

  const login = useCallback((userData, accessToken, rememberMe = true) => {
    clearAuthStorage()
    const storage = rememberMe ? localStorage : sessionStorage
    storage.setItem('user', JSON.stringify(userData))
    storage.setItem('token', accessToken)
    setUser(userData)
    setToken(accessToken)
  }, [])

  const logout = useCallback(() => {
    setUser(null)
    setToken(null)
    setAlerts([])
    clearAuthStorage()
    if (wsRef.current) wsRef.current.close()
  }, [])

  // Auto-logout when JWT expires
  useEffect(() => {
    if (!token) return
    try {
      const payload = JSON.parse(atob(token.split('.')[1]))
      if (!payload.exp) return
      const msLeft = payload.exp * 1000 - Date.now()
      if (msLeft <= 0) {
        logout()
        return
      }
      const timer = setTimeout(() => {
        logout()
        window.location.href = '/login?expired=1'
      }, msLeft)
      return () => clearTimeout(timer)
    } catch {
      logout()
    }
  }, [token, logout])

  const dismissAlert = useCallback((id) => {
    setAlerts((prev) => prev.filter((a) => a.alert_id !== id))
  }, [])

  // WebSocket connection for real-time alerts
  useEffect(() => {
    if (!user || !token) return
    const wsUrl = `ws://localhost:8000/ws/${user.id}?token=${encodeURIComponent(token)}`
    const ws = new WebSocket(wsUrl)
    wsRef.current = ws

    ws.onopen = () => console.log('[WS] Connected')
    ws.onmessage = (e) => {
      try {
        const msg = JSON.parse(e.data)
        if (msg.type === 'security_alert') {
          setAlerts((prev) => {
            if (prev.some((a) => a.alert_id === msg.data.alert_id)) return prev
            return [{ ...msg.data, _ts: Date.now() }, ...prev.slice(0, 19)]
          })
          if (typeof Notification !== 'undefined' && Notification.permission === 'granted') {
            new Notification(`⚠ SecuraEmbed ${msg.data.severity?.toUpperCase()} Alert`, {
              body: `${msg.data.event_type} | ${msg.data.camera_name}`,
            })
          }
        }
      } catch {}
    }
    ws.onerror = () => console.warn('[WS] Error')
    ws.onclose = () => console.log('[WS] Disconnected')

    const ping = setInterval(() => { if (ws.readyState === 1) ws.send('ping') }, 20000)

    return () => {
      clearInterval(ping)
      ws.close()
    }
  }, [user, token])

  useEffect(() => {
    if (user && typeof Notification !== 'undefined' && Notification.permission === 'default') {
      Notification.requestPermission()
    }
  }, [user])

  return (
    <AuthContext.Provider value={{ user, token, alerts, login, logout, dismissAlert }}>
      {children}
    </AuthContext.Provider>
  )
}

export const useAuth = () => useContext(AuthContext)
