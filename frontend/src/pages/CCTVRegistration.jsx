import React, { useState, useEffect } from 'react'
import { Camera, Plus, Edit2, Trash2, Wifi, WifiOff, TestTube, X, Loader, Info } from 'lucide-react'
import api from '../services/api.js'

const CAMERA_TYPES = ['dome', 'bullet', 'ptz', 'fisheye', 'box', 'other']
const CONN_TYPES = ['wired', 'wireless', 'poe', 'other']
const MON_STATUSES = ['active', 'inactive', 'maintenance']

function StatusBadge({ status }) {
  if (status === 'online') return <span className="badge-online inline-flex items-center gap-1"><Wifi size={10} />Online</span>
  if (status === 'offline') return <span className="badge-offline inline-flex items-center gap-1"><WifiOff size={10} />Offline</span>
  return <span className="badge-unknown">Unknown</span>
}

function Modal({ title, onClose, children }) {
  return (
    <div className="modal-overlay">
      <div className="modal-panel max-w-2xl max-h-[90vh] overflow-y-auto">
        <div className="flex items-center justify-between p-5 border-b border-navy-600">
          <h2 className="font-bold text-cyber-heading">{title}</h2>
          <button onClick={onClose} className="text-txt-secondary hover:text-err-text transition-colors"><X size={18} /></button>
        </div>
        <div className="p-5">{children}</div>
      </div>
    </div>
  )
}

const emptyForm = {
  camera_name: '', manufacturer: '', model: '', ip_address: '', port: 80,
  installation_location: '', camera_type: 'dome', connection_type: 'wired',
  onvif_username: '', onvif_password: '', rtsp_url: '', monitoring_status: 'active', notes: '',
}

export default function CCTVRegistration() {
  const [devices, setDevices] = useState([])
  const [loading, setLoading] = useState(true)
  const [modal, setModal] = useState(null)
  const [form, setForm] = useState(emptyForm)
  const [editId, setEditId] = useState(null)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [testResult, setTestResult] = useState(null)
  const [testLoading, setTestLoading] = useState(false)
  const [infoDevice, setInfoDevice] = useState(null)

  async function load() {
    setLoading(true)
    try {
      const res = await api.get('/devices')
      setDevices(res.data)
    } catch (e) { console.error(e) }
    finally { setLoading(false) }
  }

  useEffect(() => { load() }, [])

  function openAdd() { setForm(emptyForm); setEditId(null); setError(''); setModal('add') }
  function openEdit(d) {
    setForm({ ...d, onvif_password: '', port: d.port || 80 })
    setEditId(d.id); setError(''); setModal('edit')
  }
  function openInfo(d) { setInfoDevice(d); setModal('info') }

  async function openTest(d) {
    setTestResult(null); setTestLoading(true); setModal('test')
    try {
      const res = await api.post(`/devices/${d.id}/test-connection`)
      setTestResult(res.data)
    } catch (e) {
      setTestResult({ error: e.response?.data?.detail || 'Connection test failed' })
    } finally { setTestLoading(false); load() }
  }

  function closeModal() { setModal(null); setError('') }

  async function handleSubmit(e) {
    e.preventDefault(); setError(''); setSubmitting(true)
    try {
      if (editId) {
        await api.put(`/devices/${editId}`, form)
      } else {
        await api.post('/devices', form)
      }
      closeModal(); load()
    } catch (err) {
      setError(err.response?.data?.detail || 'Save failed')
    } finally { setSubmitting(false) }
  }

  async function handleDelete(id) {
    if (!confirm('Delete this camera?')) return
    try { await api.delete(`/devices/${id}`); load() }
    catch (e) { alert('Delete failed') }
  }

  const F = ({ label, name, type = 'text', options, placeholder }) => (
    <div>
      <label className="label">{label}</label>
      {options ? (
        <select className="input" value={form[name]} onChange={(e) => setForm({ ...form, [name]: e.target.value })}>
          {options.map((o) => <option key={o} value={o}>{o.charAt(0).toUpperCase() + o.slice(1)}</option>)}
        </select>
      ) : (
        <input className="input" type={type} placeholder={placeholder} value={form[name]}
          onChange={(e) => setForm({ ...form, [name]: e.target.value })} />
      )}
    </div>
  )

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="page-title"><Camera size={24} className="text-cyber-cyan" />CCTV Registration</h1>
          <p className="page-subtitle">Register and manage authorized CCTV cameras</p>
        </div>
        <button onClick={openAdd} className="btn-primary flex items-center gap-2"><Plus size={16} />Add Camera</button>
      </div>

      {/* Device table */}
      <div className="card">
        {loading ? (
          <div className="text-center py-12 text-txt-secondary"><Loader size={24} className="animate-spin mx-auto mb-2 text-cyber-cyan" />Loading cameras...</div>
        ) : devices.length === 0 ? (
          <div className="text-center py-16 text-txt-secondary">
            <Camera size={48} className="mx-auto mb-3 opacity-30 text-cyber-cyan" />
            <p>No cameras registered yet.</p>
            <button onClick={openAdd} className="btn-primary mt-4 inline-flex items-center gap-2"><Plus size={14} />Register First Camera</button>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="table-head">
                  {['Camera Name', 'IP Address', 'Type', 'Location', 'Status', 'Monitoring', 'Actions'].map((h) => (
                    <th key={h} className="text-left pb-3 font-medium pr-4">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {devices.map((d) => (
                  <tr key={d.id} className="table-row">
                    <td className="py-3 pr-4 text-txt-primary font-medium">{d.camera_name}</td>
                    <td className="py-3 pr-4 text-cyber-cyan font-mono text-xs">{d.ip_address}:{d.port}</td>
                    <td className="py-3 pr-4 text-txt-secondary capitalize">{d.camera_type}</td>
                    <td className="py-3 pr-4 text-txt-secondary max-w-xs truncate">{d.installation_location || '—'}</td>
                    <td className="py-3 pr-4"><StatusBadge status={d.connection_status} /></td>
                    <td className="py-3 pr-4">
                      <span className={d.monitoring_status === 'active' ? 'badge-online' : 'badge-unknown'}>
                        {d.monitoring_status}
                      </span>
                    </td>
                    <td className="py-3">
                      <div className="flex items-center gap-2">
                        <button onClick={() => openInfo(d)} title="Info" className="text-txt-secondary hover:text-cyber-cyan p-1 transition-colors"><Info size={14} /></button>
                        <button onClick={() => openTest(d)} title="Test Connection" className="text-txt-secondary hover:text-emerald-400 p-1 transition-colors"><TestTube size={14} /></button>
                        <button onClick={() => openEdit(d)} title="Edit" className="text-txt-secondary hover:text-cyber-cyan p-1 transition-colors"><Edit2 size={14} /></button>
                        <button onClick={() => handleDelete(d.id)} title="Delete" className="text-txt-secondary hover:text-err-text p-1 transition-colors"><Trash2 size={14} /></button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Add/Edit Modal */}
      {(modal === 'add' || modal === 'edit') && (
        <Modal title={modal === 'add' ? 'Register New Camera' : 'Edit Camera'} onClose={closeModal}>
          {error && <div className="error-box mb-4">{error}</div>}
          <form onSubmit={handleSubmit} className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="sm:col-span-2"><F label="Camera Name *" name="camera_name" placeholder="Entrance Camera 1" /></div>
            <F label="Manufacturer" name="manufacturer" placeholder="Hikvision" />
            <F label="Model" name="model" placeholder="DS-2CD2143G2" />
            <F label="IP Address *" name="ip_address" placeholder="192.168.1.100" />
            <F label="Port" name="port" type="number" placeholder="80" />
            <div className="sm:col-span-2"><F label="Installation Location" name="installation_location" placeholder="Main Entrance, Floor 1" /></div>
            <F label="Camera Type" name="camera_type" options={CAMERA_TYPES} />
            <F label="Connection Type" name="connection_type" options={CONN_TYPES} />
            <F label="ONVIF Username" name="onvif_username" placeholder="admin" />
            <F label="ONVIF Password" name="onvif_password" type="password" placeholder="••••••••" />
            <div className="sm:col-span-2"><F label="RTSP URL (optional)" name="rtsp_url" placeholder="rtsp://user:pass@192.168.1.100:554/stream" /></div>
            <F label="Monitoring Status" name="monitoring_status" options={MON_STATUSES} />
            <div className="sm:col-span-2">
              <label className="label">Notes</label>
              <textarea className="input" rows={2} value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} />
            </div>
            <div className="sm:col-span-2 flex gap-3 justify-end pt-2">
              <button type="button" onClick={closeModal} className="btn-secondary">Cancel</button>
              <button type="submit" disabled={submitting} className="btn-primary flex items-center gap-2">
                {submitting && <Loader size={14} className="animate-spin" />}
                {modal === 'add' ? 'Register Camera' : 'Save Changes'}
              </button>
            </div>
          </form>
        </Modal>
      )}

      {/* Info Modal */}
      {modal === 'info' && infoDevice && (
        <Modal title={`Camera Info: ${infoDevice.camera_name}`} onClose={closeModal}>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-sm">
            {[
              ['Manufacturer', infoDevice.manufacturer],
              ['Model', infoDevice.model],
              ['IP Address', infoDevice.ip_address],
              ['Port', infoDevice.port],
              ['Camera Type', infoDevice.camera_type],
              ['Connection Type', infoDevice.connection_type],
              ['Monitoring Status', infoDevice.monitoring_status],
              ['Connection Status', infoDevice.connection_status],
              ['ONVIF', infoDevice.supports_onvif ? '✓ Supported' : '—'],
              ['RTSP', infoDevice.supports_rtsp ? '✓ Supported' : '—'],
              ['HTTPS', infoDevice.supports_https ? '✓ Supported' : '—'],
              ['Firmware', infoDevice.firmware_version || '—'],
              ['Serial', infoDevice.serial_number || '—'],
              ['Last Seen', infoDevice.last_seen ? new Date(infoDevice.last_seen).toLocaleString() : 'Never'],
            ].map(([k, v]) => (
              <div key={k} className="subpanel">
                <div className="text-txt-secondary text-xs mb-1">{k}</div>
                <div className="text-txt-primary font-medium">{v || '—'}</div>
              </div>
            ))}
            {infoDevice.installation_location && (
              <div className="sm:col-span-2 subpanel">
                <div className="text-txt-secondary text-xs mb-1">Installation Location</div>
                <div className="text-txt-primary">{infoDevice.installation_location}</div>
              </div>
            )}
          </div>
        </Modal>
      )}

      {/* Test Connection Modal */}
      {modal === 'test' && (
        <Modal title="Connection Test Result" onClose={closeModal}>
          {testLoading ? (
            <div className="text-center py-12"><Loader size={32} className="animate-spin mx-auto mb-3 text-cyber-cyan" /><p className="text-txt-secondary">Testing connectivity...</p></div>
          ) : testResult?.error ? (
            <div className="error-box">{testResult.error}</div>
          ) : testResult ? (
            <div className="space-y-3">
              <div className={`p-4 rounded-lg border ${testResult.overall_status === 'online' ? 'bg-emerald-950/60 border-emerald-700' : 'bg-err-bg border-err-border'}`}>
                <div className={`text-lg font-bold ${testResult.overall_status === 'online' ? 'text-emerald-300' : 'text-err-text'}`}>
                  {testResult.overall_status === 'online' ? '✓ Camera Online' : '✗ Camera Offline'}
                </div>
                <div className="text-txt-secondary text-sm mt-1">{testResult.ip_address} · Tested at {testResult.tested_at ? new Date(testResult.tested_at).toLocaleTimeString() : ''}</div>
              </div>
              <div className="grid grid-cols-2 gap-2 text-sm">
                {[
                  ['HTTP (80)', testResult.tcp_80],
                  ['HTTPS (443)', testResult.tcp_443],
                  ['RTSP (554)', testResult.tcp_554 || testResult.rtsp],
                  ['Alt (8000)', testResult.tcp_8000],
                ].map(([label, ok]) => (
                  <div key={label} className={`p-3 rounded-lg border ${ok ? 'bg-emerald-950/40 border-emerald-700/60' : 'bg-navy-800 border-navy-600'}`}>
                    <span className={ok ? 'text-emerald-300' : 'text-txt-secondary'}>{ok ? '✓' : '—'} {label}</span>
                  </div>
                ))}
              </div>
              {testResult.onvif?.success && (
                <div className="bg-cyber-cyan/10 border border-cyber-cyan/40 p-3 rounded-lg">
                  <div className="text-cyber-cyan font-medium text-sm mb-1">✓ ONVIF Connected</div>
                  <div className="text-txt-secondary text-xs">{testResult.onvif.manufacturer} {testResult.onvif.model}</div>
                </div>
              )}
            </div>
          ) : null}
        </Modal>
      )}
    </div>
  )
}
