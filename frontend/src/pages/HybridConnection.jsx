import React, { useState, useEffect } from 'react'
import { Network, TestTube, Plus, Trash2, Server, X, Loader, Clock } from 'lucide-react'
import api from '../services/api.js'

function Modal({ title, onClose, children }) {
  return (
    <div className="modal-overlay">
      <div className="modal-panel max-w-lg">
        <div className="flex items-center justify-between p-5 border-b border-navy-600">
          <h2 className="font-bold text-cyber-heading">{title}</h2>
          <button onClick={onClose} className="text-txt-secondary hover:text-err-text transition-colors"><X size={18} /></button>
        </div>
        <div className="p-5">{children}</div>
      </div>
    </div>
  )
}

export default function HybridConnection() {
  const [devices, setDevices] = useState([])
  const [gateways, setGateways] = useState([])
  const [loading, setLoading] = useState(true)
  const [testingId, setTestingId] = useState(null)
  const [testResults, setTestResults] = useState({})
  const [modal, setModal] = useState(null)
  const [gwForm, setGwForm] = useState({ gateway_name: '', description: '', connection_type: 'mirror_port', ip_address: '' })
  const [newKey, setNewKey] = useState(null)
  const [submitting, setSubmitting] = useState(false)

  async function load() {
    setLoading(true)
    try {
      const [dRes, gRes] = await Promise.all([api.get('/devices'), api.get('/gateways')])
      setDevices(dRes.data)
      setGateways(gRes.data)
    } catch (e) { console.error(e) }
    finally { setLoading(false) }
  }

  useEffect(() => { load() }, [])

  async function testDevice(device) {
    setTestingId(device.id)
    try {
      const res = await api.post(`/devices/${device.id}/test-connection`)
      setTestResults((prev) => ({ ...prev, [device.id]: res.data }))
      load()
    } catch (e) {
      setTestResults((prev) => ({ ...prev, [device.id]: { overall_status: 'offline', error: 'Test failed' } }))
    } finally { setTestingId(null) }
  }

  async function addGateway(e) {
    e.preventDefault(); setSubmitting(true)
    try {
      const res = await api.post('/gateways', gwForm)
      setNewKey(res.data)
      load()
    } catch (err) { alert(err.response?.data?.detail || 'Failed') }
    finally { setSubmitting(false) }
  }

  async function deleteGateway(id) {
    if (!confirm('Delete gateway?')) return
    try { await api.delete(`/gateways/${id}`); load() }
    catch (e) { alert('Delete failed') }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="page-title"><Network size={24} className="text-cyber-cyan" />Hybrid Connection</h1>
        <p className="page-subtitle">Direct camera connections and network monitoring gateway management</p>
      </div>

      {/* Section A: Direct CCTV Connection */}
      <div className="card">
        <h2 className="section-title mb-3">
          <TestTube size={18} className="text-cyber-cyan" />
          A. Direct CCTV Connection
        </h2>
        <p className="text-txt-secondary text-sm mb-4">
          Test direct connectivity to registered CCTV cameras. SecuraEmbed checks TCP ports, HTTP/HTTPS services, RTSP availability, and ONVIF device discovery.
        </p>

        {loading ? (
          <div className="text-center py-8 text-txt-secondary"><Loader size={20} className="animate-spin mx-auto mb-2 text-cyber-cyan" />Loading...</div>
        ) : devices.length === 0 ? (
          <div className="text-center py-8 text-txt-secondary">No cameras registered. Go to CCTV Registration first.</div>
        ) : (
          <div className="space-y-3">
            {devices.map((d) => {
              const result = testResults[d.id]
              const isOnline = d.connection_status === 'online'
              return (
                <div key={d.id} className="subpanel">
                  <div className="flex items-center justify-between flex-wrap gap-3">
                    <div>
                      <div className="text-txt-primary font-medium">{d.camera_name}</div>
                      <div className="text-cyber-cyan text-xs font-mono">{d.ip_address}:{d.port}</div>
                      <div className="text-txt-secondary text-xs mt-0.5">{d.installation_location}</div>
                    </div>
                    <div className="flex items-center gap-3 flex-wrap">
                      <div className="flex gap-1.5 flex-wrap">
                        {d.supports_onvif && <span className="text-xs bg-cyber-cyan/15 border border-cyber-cyan/40 text-cyber-cyan px-2 py-0.5 rounded">ONVIF</span>}
                        {d.supports_rtsp && <span className="text-xs bg-cyber-cyan/10 border border-navy-600 text-txt-primary px-2 py-0.5 rounded">RTSP</span>}
                        {d.supports_https && <span className="badge-online">HTTPS</span>}
                      </div>
                      <div className={isOnline ? 'badge-online' : d.connection_status === 'offline' ? 'badge-offline' : 'badge-unknown'}>
                        {isOnline ? 'Online' : d.connection_status === 'offline' ? 'Offline' : 'Unknown'}
                      </div>
                      <button
                        onClick={() => testDevice(d)}
                        disabled={testingId === d.id}
                        className="btn-secondary text-xs flex items-center gap-1.5 py-1.5"
                      >
                        {testingId === d.id ? <Loader size={12} className="animate-spin" /> : <TestTube size={12} />}
                        Test
                      </button>
                    </div>
                  </div>

                  {result && (
                    <div className={`mt-3 p-3 rounded-lg border text-xs ${result.overall_status === 'online' ? 'bg-emerald-950/50 border-emerald-700' : 'bg-err-bg border-err-border'}`}>
                      <div className={`font-bold mb-2 ${result.overall_status === 'online' ? 'text-emerald-300' : 'text-err-text'}`}>
                        {result.overall_status === 'online' ? '✓ Camera Online' : '✗ Camera Offline'}
                        {result.error && ` — ${result.error}`}
                      </div>
                      <div className="flex flex-wrap gap-3">
                        {[['HTTP', result.tcp_80], ['HTTPS', result.tcp_443], ['RTSP', result.tcp_554 || result.rtsp], ['Alt', result.tcp_8000]].map(([l, v]) => (
                          <span key={l} className={v ? 'text-emerald-300' : 'text-txt-secondary'}>{v ? '✓' : '✗'} {l}</span>
                        ))}
                        {result.onvif?.success && <span className="text-cyber-cyan">✓ ONVIF ({result.onvif.manufacturer})</span>}
                      </div>
                    </div>
                  )}
                </div>
              )
            })}
          </div>
        )}
      </div>

      {/* Section B: Network Monitoring Gateway */}
      <div className="card">
        <div className="flex items-center justify-between mb-4 flex-wrap gap-3">
          <h2 className="section-title">
            <Server size={18} className="text-cyber-cyan" />
            B. Network Monitoring Gateway
          </h2>
          <button onClick={() => { setNewKey(null); setModal('add') }} className="btn-primary flex items-center gap-2 text-sm">
            <Plus size={14} />Register Gateway
          </button>
        </div>

        <div className="subpanel text-xs text-txt-secondary mb-4">
          <strong className="text-txt-primary">Deployment Note:</strong> The monitoring gateway script (<code className="text-cyber-cyan">gateway/gateway.py</code>) must be deployed on a system with authorized access to CCTV network traffic — such as a mirror port, network TAP, or firewall telemetry interface.
        </div>

        {gateways.length === 0 ? (
          <div className="text-center py-8 text-txt-secondary">No gateways registered yet.</div>
        ) : (
          <div className="space-y-3">
            {gateways.map((gw) => {
              const lastBeat = gw.last_heartbeat ? new Date(gw.last_heartbeat) : null
              const beatAge = lastBeat ? Math.floor((Date.now() - lastBeat) / 1000) : null
              const isActive = gw.status === 'active' && beatAge !== null && beatAge < 120
              return (
                <div key={gw.id} className="subpanel">
                  <div className="flex items-start justify-between gap-4 flex-wrap">
                    <div>
                      <div className="text-txt-primary font-medium flex items-center gap-2">
                        <Server size={14} className="text-cyber-cyan" />
                        {gw.gateway_name}
                        <span className={isActive ? 'badge-online' : 'badge-unknown'}>
                          {isActive ? 'Active' : gw.status}
                        </span>
                      </div>
                      <div className="text-txt-secondary text-xs mt-1">{gw.description || 'No description'}</div>
                      <div className="text-txt-secondary text-xs mt-1">
                        Type: <span className="text-txt-primary">{gw.connection_type?.replace('_', ' ')}</span>
                        {gw.ip_address && <> · IP: <span className="text-cyber-cyan font-mono">{gw.ip_address}</span></>}
                      </div>
                    </div>
                    <div className="text-right">
                      {lastBeat && (
                        <div className="flex items-center gap-1 text-xs text-txt-secondary mb-1">
                          <Clock size={10} />Last heartbeat: {lastBeat.toLocaleTimeString()} ({beatAge}s ago)
                        </div>
                      )}
                      {gw.last_event_time && (
                        <div className="text-xs text-txt-secondary">Last event: {new Date(gw.last_event_time).toLocaleString()}</div>
                      )}
                      <button onClick={() => deleteGateway(gw.id)} className="btn-danger text-xs mt-2 inline-flex items-center gap-1 py-1"><Trash2 size={12} />Remove</button>
                    </div>
                  </div>
                </div>
              )
            })}
          </div>
        )}
      </div>

      {/* Add Gateway Modal */}
      {modal === 'add' && (
        <Modal title="Register Monitoring Gateway" onClose={() => setModal(null)}>
          {newKey ? (
            <div className="space-y-4">
              <div className="bg-emerald-950/50 border border-emerald-700 p-4 rounded-lg">
                <div className="text-emerald-300 font-bold mb-2">✓ Gateway Registered!</div>
                <div className="text-txt-primary text-sm mb-3">Save this API key — it will <strong>not</strong> be shown again:</div>
                <div className="subpanel font-mono text-xs text-cyber-cyan break-all">{newKey.api_key}</div>
              </div>
              <div className="subpanel text-xs text-txt-secondary">
                <div className="font-medium text-txt-primary mb-2">Start the gateway:</div>
                <code className="text-cyber-cyan">cd gateway</code><br />
                <code className="text-cyber-cyan">pip install -r requirements-gateway.txt</code><br />
                <code className="text-cyber-cyan">python gateway.py --server http://127.0.0.1:8000 --key {newKey.api_key}</code>
              </div>
              <button onClick={() => setModal(null)} className="btn-primary w-full">Done</button>
            </div>
          ) : (
            <form onSubmit={addGateway} className="space-y-4">
              <div>
                <label className="label">Gateway Name *</label>
                <input className="input" value={gwForm.gateway_name} onChange={(e) => setGwForm({ ...gwForm, gateway_name: e.target.value })} placeholder="Building A Network Gateway" required />
              </div>
              <div>
                <label className="label">Description</label>
                <input className="input" value={gwForm.description} onChange={(e) => setGwForm({ ...gwForm, description: e.target.value })} placeholder="Mirror port on managed switch" />
              </div>
              <div>
                <label className="label">Connection Type</label>
                <select className="input" value={gwForm.connection_type} onChange={(e) => setGwForm({ ...gwForm, connection_type: e.target.value })}>
                  {['mirror_port', 'network_tap', 'firewall_telemetry', 'other'].map((o) => (
                    <option key={o} value={o}>{o.replace('_', ' ')}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="label">Gateway IP Address (optional)</label>
                <input className="input" value={gwForm.ip_address} onChange={(e) => setGwForm({ ...gwForm, ip_address: e.target.value })} placeholder="192.168.1.50" />
              </div>
              <div className="flex gap-3 justify-end">
                <button type="button" onClick={() => setModal(null)} className="btn-secondary">Cancel</button>
                <button type="submit" disabled={submitting} className="btn-primary flex items-center gap-2">
                  {submitting && <Loader size={14} className="animate-spin" />}Register
                </button>
              </div>
            </form>
          )}
        </Modal>
      )}
    </div>
  )
}
