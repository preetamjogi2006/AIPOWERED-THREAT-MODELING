import React from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider, useAuth } from './context/AuthContext.jsx'
import Layout from './components/Layout.jsx'
import Login from './pages/Login.jsx'
import ResetPassword from './pages/ResetPassword.jsx'
import Dashboard from './pages/Dashboard.jsx'
import CCTVRegistration from './pages/CCTVRegistration.jsx'
import HybridConnection from './pages/HybridConnection.jsx'
import IntrusionDetection from './pages/IntrusionDetection.jsx'
import InstantAlerts from './pages/InstantAlerts.jsx'
import AIThreatAnalysis from './pages/AIThreatAnalysis.jsx'
import SecurityReports from './pages/SecurityReports.jsx'

function RequireAuth({ children }) {
  const { user } = useAuth()
  return user ? children : <Navigate to="/login" replace />
}

function AppRoutes() {
  const { user } = useAuth()
  return (
    <Routes>
      <Route path="/login" element={user ? <Navigate to="/" replace /> : <Login />} />
      <Route path="/reset-password" element={<ResetPassword />} />
      <Route path="/" element={<RequireAuth><Layout /></RequireAuth>}>
        <Route index element={<Dashboard />} />
        <Route path="devices" element={<CCTVRegistration />} />
        <Route path="connection" element={<HybridConnection />} />
        <Route path="detection" element={<IntrusionDetection />} />
        <Route path="alerts" element={<InstantAlerts />} />
        <Route path="ai-analysis" element={<AIThreatAnalysis />} />
        <Route path="reports" element={<SecurityReports />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

export default function App() {
  return (
    <AuthProvider>
      <AppRoutes />
    </AuthProvider>
  )
}
