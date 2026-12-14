import React, { useState, useEffect } from 'react'
import { Camera, Wifi, WifiOff, Shield, AlertTriangle, FileText, TrendingUp, RefreshCw } from 'lucide-react'
import api from '../services/api.js'
import { useAuth } from '../context/AuthContext.jsx'

function StatCard({ icon: Icon, label, value, color = 'text-cyber-cyan', bg = 'bg-cyber-cyan/10 border-cyber-cyan/30' }) {
  return (
    <div className="card flex items-center gap-4 hover:border-cyber-cyan/50">
      <div className={`${bg} border rounded-xl p-3 ${color}`}>
        <Icon size={24} />
      </div>
      <div>
        <div className="text-2xl font-bold text-txt-primary">{value ?? '—'}</div>
        <div className="text-txt-secondary text-xs mt-0.5">{label}</div>
      </div>
    </div>
  )
}

function SeverityBadge({ severity }) {
  const cls = { critical: 'badge-critical', high: 'badge-high', medium: 'badge-medium', low: 'badge-low' }[severity] || 'badge-low'
  return <span className={cls}>{severity?.toUpperCase()}</span>
}

export default function Dashboard() {
  const { alerts } = useAuth()
  const [stats, setStats] = useState(null)
  const [loading, setLoading] = useState(true)

  async function load() {
    setLoading(true)
    try {
      const res = await api.get('/dashboard/stats')
      setStats(res.data)
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [])

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="page-title">Security Dashboard</h1>
          <p className="page-subtitle">SecuraEmbed — Real-Time CCTV Security Overview</p>
        </div>
        <button onClick={load} className="btn-secondary flex items-center gap-2 text-sm">
          <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />
          Refresh
        </button>
      </div>

      {/* Stats grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard icon={Camera} label="Total Cameras" value={stats?.total_cameras} />
        <StatCard icon={Wifi} label="Online Cameras" value={stats?.online_cameras} color="text-emerald-400" bg="bg-emerald-950/60 border-emerald-700/50" />
        <StatCard icon={WifiOff} label="Offline Cameras" value={stats?.offline_cameras} color="text-err-text" bg="bg-err-bg border-err-border" />
        <StatCard icon={Shield} label="Open Incidents" value={stats?.open_incidents} color="text-orange-400" bg="bg-orange-950/60 border-orange-700/50" />
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <StatCard icon={AlertTriangle} label="Critical Incidents" value={stats?.critical_incidents} color="text-err-text" bg="bg-err-bg border-err-border" />
        <StatCard icon={TrendingUp} label="Total Incidents" value={stats?.total_incidents} color="text-cyber-cyan" bg="bg-cyber-cyan/10 border-cyber-cyan/30" />
        <StatCard icon={FileText} label="Live Alerts" value={alerts.length} color="text-yellow-400" bg="bg-yellow-950/60 border-yellow-700/50" />
      </div>

      {/* Recent Incidents */}
      <div className="card">
        <h2 className="section-title mb-4">
          <Shield size={18} className="text-cyber-cyan" />
          Recent Security Incidents
        </h2>
        {loading ? (
          <div className="text-txt-secondary text-sm py-8 text-center">Loading...</div>
        ) : stats?.recent_incidents?.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="table-head">
                  <th className="text-left pb-2.5 font-medium">Ref</th>
                  <th className="text-left pb-2.5 font-medium">Category</th>
                  <th className="text-left pb-2.5 font-medium">Severity</th>
                  <th className="text-left pb-2.5 font-medium">Status</th>
                  <th className="text-left pb-2.5 font-medium">Detected</th>
                </tr>
              </thead>
              <tbody>
                {stats.recent_incidents.map((inc) => (
                  <tr key={inc.id} className="table-row">
                    <td className="py-3 text-cyber-cyan font-mono text-xs">{inc.incident_ref}</td>
                    <td className="py-3 text-txt-primary">
                      {inc.event_category}
                      {inc.is_simulated && <span className="sim-badge ml-2">SIM</span>}
                    </td>
                    <td className="py-3"><SeverityBadge severity={inc.severity} /></td>
                    <td className="py-3">
                      <span className={`text-xs px-2 py-0.5 rounded ${
                        inc.status === 'open' ? 'badge-offline' :
                        inc.status === 'resolved' ? 'badge-online' :
                        'badge-unknown'
                      }`}>{inc.status}</span>
                    </td>
                    <td className="py-3 text-txt-secondary text-xs">
                      {inc.detected_at ? new Date(inc.detected_at).toLocaleString() : '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="text-txt-secondary text-sm py-8 text-center flex flex-col items-center gap-2">
            <Shield size={40} className="text-txt-secondary/40" />
            <span>No incidents detected yet</span>
          </div>
        )}
      </div>

      {/* Live WebSocket Alerts */}
      {alerts.length > 0 && (
        <div className="card border-err-border">
          <h2 className="text-err-text font-bold mb-4 flex items-center gap-2">
            <AlertTriangle size={18} />
            Live Security Alerts ({alerts.length})
          </h2>
          <div className="space-y-2">
            {alerts.slice(0, 5).map((alert) => (
              <div key={alert.alert_id} className="bg-err-bg/60 border border-err-border rounded-lg p-3">
                <div className="flex items-center justify-between mb-1">
                  <div className="flex items-center gap-2">
                    <SeverityBadge severity={alert.severity} />
                    {alert.is_simulated && <span className="sim-badge">SIMULATED</span>}
                  </div>
                  <span className="text-txt-secondary text-xs">{alert.detection_time ? new Date(alert.detection_time).toLocaleTimeString() : ''}</span>
                </div>
                <div className="text-txt-primary text-sm">{alert.event_type}</div>
                <div className="text-txt-secondary text-xs">{alert.camera_name} · {alert.source_ip || 'Unknown source'}</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
