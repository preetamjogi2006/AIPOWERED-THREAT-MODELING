import React, { useState, useEffect } from 'react'
import { ShieldAlert, RefreshCw, Zap, ChevronDown, ChevronUp, Loader, Settings } from 'lucide-react'
import api from '../services/api.js'

function SeverityBadge({ severity }) {
  const cls = { critical: 'badge-critical', high: 'badge-high', medium: 'badge-medium', low: 'badge-low' }[severity] || 'badge-low'
  return <span className={cls}>{severity?.toUpperCase()}</span>
}

function StatusBadge({ status }) {
  const cls = { open: 'badge-offline', investigating: 'badge-high', resolved: 'badge-online', false_positive: 'badge-unknown' }[status] || 'badge-unknown'
  return <span className={cls}>{status?.replace('_', ' ')}</span>
}

function IncidentRow({ inc, onStatusChange }) {
  const [expanded, setExpanded] = useState(false)
  const [status, setStatus] = useState(inc.status)
  const [updating, setUpdating] = useState(false)

  async function updateStatus(newStatus) {
    setUpdating(true)
    try {
      await api.patch(`/incidents/${inc.id}/status`, { status: newStatus })
      setStatus(newStatus)
      onStatusChange()
    } catch (e) { alert('Update failed') }
    finally { setUpdating(false) }
  }

  return (
    <div className="border border-navy-600 rounded-lg overflow-hidden bg-navy-800/40">
      <div
        className="flex items-center justify-between p-4 cursor-pointer hover:bg-navy-800 transition-colors gap-3 flex-wrap"
        onClick={() => setExpanded(!expanded)}
      >
        <div className="flex items-center gap-3 flex-wrap">
          <SeverityBadge severity={inc.severity} />
          {inc.is_simulated && <span className="sim-badge">SIMULATED</span>}
          <span className="text-cyber-cyan font-mono text-xs">{inc.incident_ref}</span>
          <span className="text-txt-primary text-sm font-medium">{inc.event_category}</span>
        </div>
        <div className="flex items-center gap-3">
          <span className="text-txt-secondary text-xs">{inc.confidence}% confidence</span>
          <StatusBadge status={status} />
          <span className="text-txt-secondary text-xs">{inc.detected_at ? new Date(inc.detected_at).toLocaleString() : ''}</span>
          {expanded ? <ChevronUp size={16} className="text-cyber-cyan" /> : <ChevronDown size={16} className="text-txt-secondary" />}
        </div>
      </div>

      {expanded && (
        <div className="border-t border-navy-600 p-4 bg-navy-800/70">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-4 text-xs">
            {[
              ['Camera', inc.camera_name || '—'],
              ['Camera IP', inc.camera_ip || '—'],
              ['Source IP', inc.source_ip || 'Unknown'],
              ['Method', inc.detection_method?.replace(/_/g, ' ')],
            ].map(([k, v]) => (
              <div key={k} className="subpanel">
                <div className="text-txt-secondary mb-1">{k}</div>
                <div className="text-txt-primary font-mono">{v}</div>
              </div>
            ))}
          </div>
          <div className="subpanel mb-3">
            <div className="text-txt-secondary text-xs mb-1">Description</div>
            <div className="text-txt-primary text-sm">{inc.description}</div>
          </div>
          <div className="subpanel border-cyber-cyan/30 mb-3">
            <div className="text-cyber-heading text-xs font-semibold mb-1">Recommended Action</div>
            <div className="text-txt-primary text-sm">{inc.recommended_action}</div>
          </div>
          <div className="flex items-center gap-2 flex-wrap">
            <span className="text-txt-secondary text-xs">Update Status:</span>
            {['open', 'investigating', 'resolved', 'false_positive'].map((s) => (
              <button
                key={s}
                onClick={() => updateStatus(s)}
                disabled={updating || status === s}
                className={`text-xs px-3 py-1 rounded border transition-colors ${
                  status === s
                    ? 'border-cyber-cyan text-cyber-cyan bg-cyber-cyan/10'
                    : 'border-navy-600 text-txt-secondary hover:border-cyber-cyan/60 hover:text-txt-primary'
                }`}
              >
                {s.replace('_', ' ')}
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

export default function IntrusionDetection() {
  const [incidents, setIncidents] = useState([])
  const [rules, setRules] = useState([])
  const [loading, setLoading] = useState(true)
  const [devices, setDevices] = useState([])
  const [simForm, setSimForm] = useState({ device_id: '', event_type: 'failed_login', source_ip: '192.168.99.100', count: 6 })
  const [simLoading, setSimLoading] = useState(false)
  const [simResult, setSimResult] = useState(null)
  const [filter, setFilter] = useState({ severity: '', status: '' })

  async function load() {
    setLoading(true)
    try {
      const params = {}
      if (filter.severity) params.severity = filter.severity
      if (filter.status) params.status = filter.status
      const [iRes, rRes, dRes] = await Promise.all([
        api.get('/incidents', { params }),
        api.get('/incidents/rules/list'),
        api.get('/devices'),
      ])
      setIncidents(iRes.data)
      setRules(rRes.data)
      setDevices(dRes.data)
    } catch (e) { console.error(e) }
    finally { setLoading(false) }
  }

  useEffect(() => { load() }, [filter])

  async function runSimulation(e) {
    e.preventDefault(); setSimLoading(true); setSimResult(null)
    try {
      const payload = { ...simForm, device_id: simForm.device_id ? parseInt(simForm.device_id) : null, count: parseInt(simForm.count) }
      const res = await api.post('/incidents/simulate', payload)
      setSimResult(res.data)
      load()
    } catch (err) {
      setSimResult({ error: true, message: err.response?.data?.detail || 'Simulation failed' })
    } finally { setSimLoading(false) }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="page-title"><ShieldAlert size={24} className="text-cyber-cyan" />Intrusion Detection</h1>
          <p className="page-subtitle">AI-powered security incident detection and analysis</p>
        </div>
        <button onClick={load} className="btn-secondary flex items-center gap-2 text-sm">
          <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />Refresh
        </button>
      </div>

      {/* Detection Rules */}
      <div className="card">
        <h2 className="section-title mb-3"><Settings size={16} className="text-cyber-cyan" />Active Detection Rules</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="table-head">
                {['Rule Name', 'Event Type', 'Threshold', 'Time Window', 'Severity', 'Status'].map((h) => (
                  <th key={h} className="text-left pb-2.5 pr-4">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rules.map((r) => (
                <tr key={r.id} className="table-row">
                  <td className="py-2.5 pr-4 text-txt-primary font-medium">{r.rule_name}</td>
                  <td className="py-2.5 pr-4 text-cyber-cyan font-mono">{r.event_type}</td>
                  <td className="py-2.5 pr-4 text-txt-primary">{r.threshold} events</td>
                  <td className="py-2.5 pr-4 text-txt-secondary">{r.time_window_seconds}s</td>
                  <td className="py-2.5 pr-4"><SeverityBadge severity={r.severity} /></td>
                  <td className="py-2.5"><span className={r.is_active ? 'badge-online' : 'badge-offline'}>{r.is_active ? 'Active' : 'Disabled'}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Simulation Panel */}
      <div className="card border-cyber-cyan/40">
        <h2 className="section-title mb-3">
          <Zap size={16} className="text-cyber-cyan" />
          Demo Mode — Simulate Security Events
          <span className="sim-badge">DEMO</span>
        </h2>
        <p className="text-txt-secondary text-xs mb-4">
          Inject clearly-labelled simulated events to run the actual intrusion detection engine and demonstrate the full pipeline. All simulated events are marked as SIMULATED throughout the system.
        </p>
        <form onSubmit={runSimulation} className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-3 items-end">
          <div>
            <label className="label">Target Camera</label>
            <select className="input" value={simForm.device_id} onChange={(e) => setSimForm({ ...simForm, device_id: e.target.value })}>
              <option value="">No specific camera</option>
              {devices.map((d) => <option key={d.id} value={d.id}>{d.camera_name}</option>)}
            </select>
          </div>
          <div>
            <label className="label">Event Type</label>
            <select className="input" value={simForm.event_type} onChange={(e) => setSimForm({ ...simForm, event_type: e.target.value })}>
              {[
                'failed_login',
                'rtsp_attempt',
                'auth_failure',
                'unknown_ip_access',
                'port_scan',
                'config_tampering',
                'untraced_access',
                'stream_exposure',
                'privilege_escalation',
              ].map((t) => (
                <option key={t} value={t}>{t.replace(/_/g, ' ')}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="label">Simulated Source IP</label>
            <input className="input" value={simForm.source_ip} onChange={(e) => setSimForm({ ...simForm, source_ip: e.target.value })} />
          </div>
          <div>
            <label className="label">Event Count</label>
            <input className="input" type="number" min="1" max="25" value={simForm.count} onChange={(e) => setSimForm({ ...simForm, count: e.target.value })} />
          </div>
          <div className="sm:col-span-2 md:col-span-4 flex items-center gap-3 flex-wrap">
            <button type="submit" disabled={simLoading} className="btn-primary flex items-center gap-2">
              {simLoading ? <Loader size={14} className="animate-spin" /> : <Zap size={14} />}
              Run Simulation
            </button>
            {simResult && (
              <div className={simResult.error ? 'error-box' : simResult.incident_ref ? 'bg-cyber-cyan/15 border border-cyber-cyan/40 text-txt-primary text-sm px-4 py-2 rounded-lg' : 'subpanel text-sm text-txt-primary'}>
                {simResult.message}
                {simResult.incident_ref && <span className="ml-2 text-xs font-mono text-cyber-cyan">[{simResult.incident_ref}]</span>}
              </div>
            )}
          </div>
        </form>
      </div>

      {/* Incidents List */}
      <div className="card">
        <div className="flex items-center justify-between mb-4 flex-wrap gap-3">
          <h2 className="section-title">Security Incidents ({incidents.length})</h2>
          <div className="flex gap-2">
            <select className="input py-1.5 text-xs w-auto" value={filter.severity} onChange={(e) => setFilter({ ...filter, severity: e.target.value })}>
              <option value="">All Severities</option>
              {['critical', 'high', 'medium', 'low'].map((s) => <option key={s} value={s}>{s.toUpperCase()}</option>)}
            </select>
            <select className="input py-1.5 text-xs w-auto" value={filter.status} onChange={(e) => setFilter({ ...filter, status: e.target.value })}>
              <option value="">All Statuses</option>
              {['open', 'investigating', 'resolved', 'false_positive'].map((s) => <option key={s} value={s}>{s.replace('_', ' ')}</option>)}
            </select>
          </div>
        </div>
        {loading ? (
          <div className="text-center py-12 text-txt-secondary"><Loader size={24} className="animate-spin mx-auto mb-2 text-cyber-cyan" /></div>
        ) : incidents.length === 0 ? (
          <div className="text-center py-12 text-txt-secondary">
            <ShieldAlert size={48} className="mx-auto mb-3 opacity-30 text-cyber-cyan" />
            <p>No incidents detected. Use Demo Mode above to test the pipeline.</p>
          </div>
        ) : (
          <div className="space-y-2.5">
            {incidents.map((inc) => <IncidentRow key={inc.id} inc={inc} onStatusChange={load} />)}
          </div>
        )}
      </div>
    </div>
  )
}
