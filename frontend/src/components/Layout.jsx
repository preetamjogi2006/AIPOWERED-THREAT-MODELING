import React, { useState } from 'react'
import { Outlet, NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext.jsx'
import {
  LayoutDashboard, Camera, Network, ShieldAlert,
  Bell, Brain, FileText, LogOut, Menu, X, AlertTriangle, Shield
} from 'lucide-react'

const navItems = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard, exact: true },
  { to: '/devices', label: 'CCTV Registration', icon: Camera },
  { to: '/connection', label: 'Hybrid Connection', icon: Network },
  { to: '/detection', label: 'Intrusion Detection', icon: ShieldAlert },
  { to: '/alerts', label: 'Instant Alerts', icon: Bell },
  { to: '/ai-analysis', label: 'AI Threat Analysis', icon: Brain },
  { to: '/reports', label: 'Security Reports', icon: FileText },
]

function SeverityBadge({ severity }) {
  const cls = {
    critical: 'badge-critical',
    high: 'badge-high',
    medium: 'badge-medium',
    low: 'badge-low',
  }[severity] || 'badge-low'
  return <span className={cls}>{severity?.toUpperCase()}</span>
}

export default function Layout() {
  const { user, alerts, logout, dismissAlert } = useAuth()
  const navigate = useNavigate()
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const [mobileOpen, setMobileOpen] = useState(false)
  const [showAlerts, setShowAlerts] = useState(false)

  const unread = alerts.length

  const sidebarContent = (isMobile = false) => (
    <>
      {/* Logo */}
      <div className="flex items-center gap-3 p-4 border-b border-navy-600">
        <div className="w-9 h-9 rounded-lg bg-cyber-cyan/15 border border-cyber-cyan/40 flex items-center justify-center shrink-0">
          <Shield className="text-cyber-cyan" size={20} />
        </div>
        {(sidebarOpen || isMobile) && (
          <div className="min-w-0">
            <div className="text-cyber-heading font-bold text-sm leading-tight truncate">SecuraEmbed</div>
            <div className="text-txt-secondary text-xs truncate">CCTV Security Monitor</div>
          </div>
        )}
        <button
          onClick={() => (isMobile ? setMobileOpen(false) : setSidebarOpen(!sidebarOpen))}
          className="ml-auto text-txt-secondary hover:text-cyber-cyan transition-colors p-1"
          aria-label="Toggle sidebar"
        >
          {(sidebarOpen || isMobile) ? <X size={16} /> : <Menu size={16} />}
        </button>
      </div>

      {/* Nav */}
      <nav className="flex-1 py-4 space-y-1 px-2.5 overflow-y-auto">
        {navItems.map(({ to, label, icon: Icon, exact }) => (
          <NavLink
            key={to}
            to={to}
            end={exact}
            onClick={() => isMobile && setMobileOpen(false)}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-lg transition-all duration-150
               ${isActive
                 ? 'bg-cyber-cyan/15 text-cyber-cyan border border-cyber-cyan/40 shadow-sm'
                 : 'text-txt-secondary border border-transparent hover:bg-navy-700 hover:text-txt-primary'}`
            }
          >
            <Icon size={18} className="shrink-0" />
            {(sidebarOpen || isMobile) && <span className="text-sm font-medium truncate">{label}</span>}
          </NavLink>
        ))}
      </nav>

      {/* User info */}
      <div className="p-3 border-t border-navy-600">
        {(sidebarOpen || isMobile) ? (
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-full bg-cyber-cyan/15 border border-cyber-cyan/40 flex items-center justify-center text-cyber-cyan font-bold text-sm shrink-0">
              {user?.username?.[0]?.toUpperCase()}
            </div>
            <div className="flex-1 min-w-0">
              <div className="text-txt-primary text-xs font-semibold truncate">{user?.username}</div>
              <div className="text-txt-secondary text-xs capitalize truncate">
                {user?.role?.replace(/_/g, ' ')}
              </div>
            </div>
            <button
              onClick={logout}
              className="text-txt-secondary hover:text-err-text transition-colors p-1.5 rounded hover:bg-err-bg"
              title="Logout"
            >
              <LogOut size={16} />
            </button>
          </div>
        ) : (
          <button
            onClick={logout}
            className="w-full flex justify-center text-txt-secondary hover:text-err-text transition-colors p-1.5 rounded hover:bg-err-bg"
            title="Logout"
          >
            <LogOut size={18} />
          </button>
        )}
      </div>
    </>
  )

  return (
    <div className="flex h-screen bg-navy-900 text-txt-primary overflow-hidden">
      {/* Desktop Sidebar */}
      <aside className={`hidden md:flex ${sidebarOpen ? 'w-64' : 'w-16'} bg-navy-800 border-r border-navy-600 flex-col transition-all duration-300 shrink-0`}>
        {sidebarContent(false)}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 md:hidden flex">
          <div className="fixed inset-0 bg-black/70" onClick={() => setMobileOpen(false)} />
          <aside className="relative w-64 bg-navy-800 border-r border-navy-600 flex flex-col z-10">
            {sidebarContent(true)}
          </aside>
        </div>
      )}

      {/* Main */}
      <div className="flex-1 flex flex-col overflow-hidden min-w-0">
        {/* Top bar */}
        <header className="bg-navy-800 border-b border-navy-600 px-4 sm:px-6 py-3 flex items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              className="md:hidden text-txt-secondary hover:text-cyber-cyan p-1"
              aria-label="Open menu"
            >
              <Menu size={20} />
            </button>
            <div className="text-txt-secondary text-xs sm:text-sm flex items-center gap-2">
              <span className="text-cyber-cyan animate-pulse">●</span>
              <span className="font-medium tracking-wide">LIVE MONITORING ACTIVE</span>
            </div>
          </div>

          <div className="flex items-center gap-4">
            <div className="hidden sm:block text-txt-secondary text-xs">{new Date().toLocaleString()}</div>
            {/* Alert bell */}
            <div className="relative">
              <button
                onClick={() => setShowAlerts(!showAlerts)}
                className="relative text-txt-secondary hover:text-cyber-cyan transition-colors p-1.5 rounded-lg hover:bg-navy-700"
                aria-label="Alerts"
              >
                <Bell size={20} />
                {unread > 0 && (
                  <span className="absolute -top-0.5 -right-0.5 bg-err-border text-white text-[10px] rounded-full w-4 h-4 flex items-center justify-center font-bold">
                    {unread > 9 ? '9+' : unread}
                  </span>
                )}
              </button>

              {/* Alert dropdown */}
              {showAlerts && (
                <div className="absolute right-0 top-11 w-80 sm:w-96 bg-navy-700 border border-navy-600 rounded-xl shadow-2xl z-50 max-h-96 overflow-y-auto">
                  <div className="p-3 border-b border-navy-600 flex justify-between items-center bg-navy-800/60 rounded-t-xl">
                    <span className="text-sm font-bold text-cyber-heading">Live Alerts</span>
                    <button
                      onClick={() => { navigate('/alerts'); setShowAlerts(false) }}
                      className="text-xs text-cyber-cyan hover:underline"
                    >
                      View All
                    </button>
                  </div>
                  {alerts.length === 0 ? (
                    <div className="p-6 text-center text-txt-secondary text-sm">No active alerts</div>
                  ) : (
                    alerts.map((alert) => (
                      <div key={alert.alert_id} className="p-3 border-b border-navy-600 hover:bg-navy-800/50 transition-colors">
                        <div className="flex justify-between items-start mb-1">
                          <div className="flex items-center gap-2">
                            <AlertTriangle size={14} className={
                              alert.severity === 'critical' ? 'text-err-text' :
                              alert.severity === 'high' ? 'text-orange-400' :
                              alert.severity === 'medium' ? 'text-yellow-400' : 'text-emerald-400'
                            } />
                            <SeverityBadge severity={alert.severity} />
                            {alert.is_simulated && <span className="sim-badge">SIMULATED</span>}
                          </div>
                          <button
                            onClick={() => dismissAlert(alert.alert_id)}
                            className="text-txt-secondary hover:text-err-text text-xs px-1"
                          >
                            ✕
                          </button>
                        </div>
                        <div className="text-txt-primary text-xs font-medium">{alert.event_type}</div>
                        <div className="text-txt-secondary text-xs">{alert.camera_name} · {alert.source_ip || 'Unknown IP'}</div>
                      </div>
                    ))
                  )}
                </div>
              )}
            </div>
          </div>
        </header>

        {/* Page content */}
        <main className="flex-1 overflow-y-auto p-4 sm:p-6 bg-navy-900">
          <Outlet />
        </main>

        {/* Footer */}
        <footer className="bg-navy-800 border-t border-navy-600 px-6 py-2 flex items-center justify-between text-xs text-txt-secondary">
          <span>SecuraEmbed · AI-Powered CCTV Cybersecurity</span>
          <span className="text-cyber-cyan/80">Encrypted · Real-Time IDS</span>
        </footer>
      </div>
    </div>
  )
}
