import React, { useState, useEffect } from 'react'
import { Bell, Check, RefreshCw, Loader, AlertTriangle } from 'lucide-react'
import api from '../services/api.js'
import { useAuth } from '../context/AuthContext.jsx'

function SeverityBadge({ severity }) {
  const cls = { critical: 'badge-critical', high: 'badge-high', medium: 'badge-medium', low: 'badge-low' }[severity] || 'badge-low'
  return <span className={cls}>{severity?.toUpperCase()}</span>
}

export default function InstantAlerts() {
  const { alerts: liveAlerts, dismissAlert } = useAuth()
  const [notifications, setNotifications] = useState([])
  const [loading, setLoading] = useState(true)
  const [acking, setAcking] = useState({})

  async function load() {
    setLoading(true)
    try {
      const res = await api.get('/notifications')
      setNotifications(res.data)
    } catch (e) { console.error(e) }
    finally { setLoading(false) }
  }

  useEffect(() => { load() }, [])

  async function acknowledge(id) {
    setAcking((p) => ({ ...p, [id]: true }))
    try {
      await api.patch(`/notifications/${id}/acknowledge`)
      load()
    } catch (e) { alert('Failed') }
    finally { setAcking((p) => ({ ...p, [id]: false })) }
  }

  const statusColor = {
    pending: 'text-yellow-400', sent: 'text-cyber-cyan', delivered: 'text-emerald-400',
    failed: 'text-err-text', acknowledged: 'text-txt-secondary',
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="page-title"><Bell size={24} className="text-cyber-cyan" />Instant Alerts</h1>
          <p className="page-subtitle">Real-time security notifications and delivery history</p>
        </div>
        <button onClick={load} className="btn-secondary flex items-center gap-2 text-sm">
          <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />Refresh
        </button>
      </div>

      {/* Live WebSocket alerts */}
      {liveAlerts.length > 0 && (
        <div className="card border-err-border">
          <h2 className="text-err-text font-bold mb-4 flex items-center gap-2">
            <AlertTriangle size={18} />Live Alerts ({liveAlerts.length})
          </h2>
          <div className="space-y-2.5">
            {liveAlerts.map((alert) => (
              <div key={alert.alert_id} className="bg-err-bg/60 border border-err-border rounded-lg p-4">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2 mb-2 flex-wrap">
                      <SeverityBadge severity={alert.severity} />
                      {alert.is_simulated && <span className="sim-badge">SIMULATED</span>}
                      <span className="text-xs text-cyber-cyan font-mono">{alert.incident_ref}</span>
                    </div>
                    <div className="text-txt-primary font-medium">{alert.event_type}</div>
                    <div className="text-txt-secondary text-xs mt-1">
                      Camera: {alert.camera_name} ({alert.camera_ip}) · Source: {alert.source_ip || 'Unknown'}
                    </div>
                    <div className="text-txt-secondary text-xs mt-1">{alert.description}</div>
                    <div className="mt-2 text-xs text-cyber-heading">{alert.recommended_action}</div>
                  </div>
                  <button onClick={() => dismissAlert(alert.alert_id)} className="text-txt-secondary hover:text-err-text shrink-0">✕</button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Notification history */}
      <div className="card">
        <h2 className="section-title mb-4">Notification History</h2>
        {loading ? (
          <div className="text-center py-12"><Loader size={24} className="animate-spin mx-auto text-cyber-cyan" /></div>
        ) : notifications.length === 0 ? (
          <div className="text-center py-12 text-txt-secondary">
            <Bell size={48} className="mx-auto mb-3 opacity-30 text-cyber-cyan" />
            <p>No notifications yet. Security incidents will appear here.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="table-head">
                  {['Incident', 'Severity', 'Type', 'Status', 'Message', 'Sent', 'Action'].map((h) => (
                    <th key={h} className="text-left pb-2.5 pr-4 font-medium text-xs">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {notifications.map((n) => (
                  <tr key={n.id} className={`table-row ${n.status === 'acknowledged' ? 'opacity-50' : ''}`}>
                    <td className="py-3 pr-4">
                      <div className="text-cyber-cyan font-mono text-xs">{n.incident_ref}</div>
                      {n.is_simulated && <span className="sim-badge">SIM</span>}
                    </td>
                    <td className="py-3 pr-4">{n.severity ? <SeverityBadge severity={n.severity} /> : '—'}</td>
                    <td className="py-3 pr-4">
                      <span className="badge-unknown capitalize">{n.notification_type}</span>
                    </td>
                    <td className="py-3 pr-4">
                      <span className={`text-xs font-medium ${statusColor[n.status] || 'text-txt-secondary'}`}>{n.status}</span>
                    </td>
                    <td className="py-3 pr-4 max-w-xs">
                      <div className="text-txt-secondary text-xs truncate">{n.message}</div>
                    </td>
                    <td className="py-3 pr-4 text-txt-secondary text-xs">
                      {n.sent_at ? new Date(n.sent_at).toLocaleString() : '—'}
                    </td>
                    <td className="py-3">
                      {n.status !== 'acknowledged' && (
                        <button onClick={() => acknowledge(n.id)} disabled={acking[n.id]}
                          className="text-xs flex items-center gap-1 text-txt-secondary hover:text-cyber-cyan transition-colors">
                          {acking[n.id] ? <Loader size={12} className="animate-spin" /> : <Check size={12} />}
                          Ack
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
