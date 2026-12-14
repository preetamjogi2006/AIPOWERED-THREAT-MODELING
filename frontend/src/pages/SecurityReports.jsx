import React, { useState, useEffect } from 'react'
import { FileText, Download, Plus, RefreshCw, Loader } from 'lucide-react'
import api from '../services/api.js'
import { useAuth } from '../context/AuthContext.jsx'

export default function SecurityReports() {
  const { user } = useAuth()
  const [reports, setReports] = useState([])
  const [incidents, setIncidents] = useState([])
  const [loading, setLoading] = useState(true)
  const [generating, setGenerating] = useState(false)
  const [form, setForm] = useState({ incident_id: '', investigation_status: 'Under Review' })
  const [genResult, setGenResult] = useState(null)

  async function load() {
    setLoading(true)
    try {
      const [rRes, iRes] = await Promise.all([api.get('/reports'), api.get('/incidents')])
      setReports(rRes.data)
      setIncidents(iRes.data)
    } catch (e) { console.error(e) }
    finally { setLoading(false) }
  }

  useEffect(() => { load() }, [])

  async function generate(e) {
    e.preventDefault()
    if (!form.incident_id) return
    setGenerating(true); setGenResult(null)
    try {
      const res = await api.post('/reports', {
        incident_id: parseInt(form.incident_id),
        investigation_status: form.investigation_status,
      })
      setGenResult({ success: true, ref: res.data.report_ref, id: res.data.id })
      load()
    } catch (err) {
      setGenResult({ success: false, message: err.response?.data?.detail || 'Generation failed' })
    } finally { setGenerating(false) }
  }

  async function download(reportId, reportRef) {
    try {
      const res = await api.get(`/reports/${reportId}/download`, { responseType: 'blob' })
      const url = window.URL.createObjectURL(new Blob([res.data], { type: 'application/pdf' }))
      const a = document.createElement('a')
      a.href = url
      a.download = `${reportRef}.pdf`
      a.click()
      window.URL.revokeObjectURL(url)
    } catch (e) { alert('Download failed') }
  }

  const isAdmin = user?.role === 'central_authority_admin'

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="page-title"><FileText size={24} className="text-cyber-cyan" />Security Reports</h1>
          <p className="page-subtitle">Generate and download professional PDF security incident reports</p>
        </div>
        <button onClick={load} className="btn-secondary flex items-center gap-2 text-sm">
          <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />Refresh
        </button>
      </div>

      {/* Generate report */}
      {isAdmin && (
        <div className="card border-cyber-cyan/40">
          <h2 className="section-title mb-3">
            <Plus size={16} className="text-cyber-cyan" />Generate New Report
          </h2>
          <form onSubmit={generate} className="grid grid-cols-1 md:grid-cols-3 gap-4 items-end">
            <div>
              <label className="label">Select Incident *</label>
              <select className="input" value={form.incident_id} onChange={(e) => setForm({ ...form, incident_id: e.target.value })} required>
                <option value="">Choose an incident...</option>
                {incidents.map((i) => (
                  <option key={i.id} value={i.id}>
                    [{i.severity?.toUpperCase()}] {i.incident_ref} — {i.event_category}
                    {i.is_simulated ? ' [SIM]' : ''}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="label">Investigation Status</label>
              <select className="input" value={form.investigation_status} onChange={(e) => setForm({ ...form, investigation_status: e.target.value })}>
                {['Under Review', 'Investigating', 'Closed - Confirmed Incident', 'Closed - False Positive', 'Pending Escalation'].map((s) => (
                  <option key={s} value={s}>{s}</option>
                ))}
              </select>
            </div>
            <button type="submit" disabled={generating || !form.incident_id} className="btn-primary flex items-center justify-center gap-2">
              {generating ? <Loader size={14} className="animate-spin" /> : <FileText size={14} />}
              {generating ? 'Generating PDF...' : 'Generate PDF Report'}
            </button>
          </form>
          {genResult && (
            <div className={`mt-3 ${genResult.success ? 'bg-emerald-950/50 border border-emerald-700 text-emerald-300 p-3 rounded-lg text-sm' : 'error-box'}`}>
              {genResult.success
                ? <>✓ Report generated: <span className="font-mono text-cyber-cyan">{genResult.ref}</span> — <button onClick={() => download(genResult.id, genResult.ref)} className="underline hover:text-emerald-100">Download PDF</button></>
                : genResult.message
              }
            </div>
          )}
        </div>
      )}

      {/* Reports list */}
      <div className="card">
        <h2 className="section-title mb-4">Generated Reports ({reports.length})</h2>
        {loading ? (
          <div className="text-center py-12"><Loader size={24} className="animate-spin mx-auto text-cyber-cyan" /></div>
        ) : reports.length === 0 ? (
          <div className="text-center py-12 text-txt-secondary">
            <FileText size={48} className="mx-auto mb-3 opacity-30 text-cyber-cyan" />
            <p>No reports generated yet.{isAdmin ? ' Select an incident above to create one.' : ''}</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="table-head">
                  {['Report Ref', 'Incident', 'Investigation Status', 'Generated By', 'Date', 'Size', 'Download'].map((h) => (
                    <th key={h} className="text-left pb-3 pr-4 font-medium text-xs">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {reports.map((r) => (
                  <tr key={r.id} className="table-row">
                    <td className="py-3 pr-4 text-cyber-cyan font-mono text-xs">{r.report_ref}</td>
                    <td className="py-3 pr-4 text-txt-primary text-xs">{r.incident_ref}</td>
                    <td className="py-3 pr-4">
                      <span className="badge-unknown">{r.investigation_status}</span>
                    </td>
                    <td className="py-3 pr-4 text-txt-secondary text-xs">{r.generated_by_name || '—'}</td>
                    <td className="py-3 pr-4 text-txt-secondary text-xs">
                      {r.generated_at ? new Date(r.generated_at).toLocaleString() : '—'}
                    </td>
                    <td className="py-3 pr-4 text-txt-secondary text-xs">
                      {r.file_size_bytes ? `${(r.file_size_bytes / 1024).toFixed(1)} KB` : '—'}
                    </td>
                    <td className="py-3">
                      <button onClick={() => download(r.id, r.report_ref)} className="flex items-center gap-1 text-cyber-cyan hover:text-cyber-heading text-xs font-semibold transition-colors">
                        <Download size={14} />PDF
                      </button>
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
