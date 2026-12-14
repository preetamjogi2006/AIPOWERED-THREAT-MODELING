import React, { useState, useEffect } from 'react'
import {
  Brain, Zap, RefreshCw, Loader, ChevronDown, ChevronUp,
  ShieldCheck, ShieldAlert, CheckCircle2, XCircle, HelpCircle, AlertCircle
} from 'lucide-react'
import api from '../services/api.js'

const STRIDE_META = {
  'Spoofing': 'Identity or IP impersonation',
  'Tampering': 'Unauthorized settings, firmware, or video modification',
  'Repudiation': 'Untraced or unattributed actions',
  'Information Disclosure': 'Exposure of video streams or credentials',
  'Denial of Service': 'Disruption of CCTV availability',
  'Elevation of Privilege': 'Unauthorized admin or ONVIF control',
}

function SeverityBadge({ severity }) {
  const cls = {
    critical: 'badge-critical',
    high: 'badge-high',
    medium: 'badge-medium',
    low: 'badge-low',
  }[severity] || 'badge-low'
  return <span className={cls}>{severity?.toUpperCase()}</span>
}

function ValidationBadge({ status }) {
  if (status === 'Passed') {
    return <span className="badge-online inline-flex items-center gap-1"><CheckCircle2 size={11} />Passed</span>
  }
  if (status === 'Failed') {
    return <span className="badge-offline inline-flex items-center gap-1"><XCircle size={11} />Failed</span>
  }
  if (status === 'Unsupported') {
    return <span className="badge-medium inline-flex items-center gap-1"><AlertCircle size={11} />Unsupported</span>
  }
  return <span className="badge-unknown inline-flex items-center gap-1"><HelpCircle size={11} />Not Tested</span>
}

function StrideThreatCard({ threat }) {
  const [expanded, setExpanded] = useState(false)

  return (
    <div className="border border-navy-600 rounded-lg overflow-hidden bg-navy-800/40">
      <div
        className="flex items-center justify-between p-4 cursor-pointer hover:bg-navy-800 transition-colors gap-3 flex-wrap"
        onClick={() => setExpanded(!expanded)}
      >
        <div className="flex items-center gap-2.5 flex-wrap">
          <span className="text-xs px-2.5 py-0.5 rounded bg-cyber-cyan/15 border border-cyber-cyan/40 text-cyber-cyan font-semibold">
            {threat.stride_category}
          </span>
          <span className="text-cyber-cyan font-mono text-xs">{threat.threat_ref}</span>
          {threat.is_simulated && <span className="sim-badge">SIMULATED</span>}
          <span className="text-txt-primary text-sm font-medium">{threat.affected_component}</span>
        </div>

        <div className="flex items-center gap-3 flex-wrap">
          <span className="text-xs text-txt-secondary font-mono">
            Risk: <strong className="text-txt-primary">{threat.risk_score}/25</strong> ({threat.likelihood}×{threat.impact})
          </span>
          <SeverityBadge severity={threat.severity} />
          <ValidationBadge status={threat.validation_status} />
          {expanded ? <ChevronUp size={16} className="text-cyber-cyan" /> : <ChevronDown size={16} className="text-txt-secondary" />}
        </div>
      </div>

      {expanded && (
        <div className="border-t border-navy-600 p-4 bg-navy-800/70 space-y-3 text-sm">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
            <div className="subpanel">
              <div className="text-txt-secondary mb-1">Camera</div>
              <div className="text-txt-primary font-medium">{threat.camera_name || 'Unknown'} ({threat.camera_ip || 'N/A'})</div>
            </div>
            <div className="subpanel">
              <div className="text-txt-secondary mb-1">Affected Component</div>
              <div className="text-txt-primary">{threat.affected_component}</div>
            </div>
            <div className="subpanel">
              <div className="text-txt-secondary mb-1">Likelihood × Impact</div>
              <div className="text-cyber-cyan font-mono font-bold">{threat.likelihood} × {threat.impact} = {threat.risk_score} / 25</div>
            </div>
            <div className="subpanel">
              <div className="text-txt-secondary mb-1">Event Timestamp</div>
              <div className="text-txt-primary">{threat.event_timestamp ? new Date(threat.event_timestamp).toLocaleString() : '—'}</div>
            </div>
          </div>

          <div className="subpanel">
            <div className="text-txt-secondary text-xs mb-1">Threat Description</div>
            <div className="text-txt-primary">{threat.threat_description}</div>
          </div>

          <div className="subpanel">
            <div className="text-txt-secondary text-xs mb-1">Observed Evidence</div>
            <div className="text-txt-secondary text-xs font-mono break-words">{threat.evidence}</div>
          </div>

          <div className="subpanel border-cyber-cyan/30">
            <div className="text-cyber-heading text-xs font-semibold mb-1">AI Threat Explanation</div>
            <div className="text-txt-primary">{threat.ai_analysis}</div>
          </div>

          <div className="subpanel border-emerald-700/40">
            <div className="text-emerald-300 text-xs font-semibold mb-1">Mitigation Recommendations</div>
            <div className="text-txt-primary">{threat.recommended_mitigation}</div>
          </div>
        </div>
      )}
    </div>
  )
}

function AnalysisCard({ analysis, incident }) {
  const [expanded, setExpanded] = useState(false)
  const sections = [
    { title: 'What Happened', key: 'what_happened', color: 'text-txt-primary' },
    { title: 'Why Suspicious', key: 'why_suspicious', color: 'text-orange-300' },
    { title: 'Security Impact', key: 'security_impact', color: 'text-err-text' },
    { title: 'Severity Assessment', key: 'severity_assessment', color: 'text-yellow-300' },
    { title: 'Risk Summary', key: 'risk_summary', color: 'text-txt-primary' },
    { title: 'Investigation Guidance', key: 'investigation_guidance', color: 'text-cyber-cyan' },
    { title: 'Recommended Actions', key: 'recommended_actions', color: 'text-emerald-300' },
    { title: 'Mitigation Suggestions', key: 'mitigation_suggestions', color: 'text-cyber-heading' },
  ]

  return (
    <div className="border border-navy-600 rounded-lg overflow-hidden bg-navy-800/40">
      <div className="flex items-center justify-between p-4 cursor-pointer hover:bg-navy-800 transition-colors gap-3 flex-wrap" onClick={() => setExpanded(!expanded)}>
        <div className="flex items-center gap-3 flex-wrap">
          <Brain size={16} className="text-cyber-cyan" />
          <span className="text-cyber-cyan font-mono text-xs">{incident?.incident_ref || `INC-${analysis.incident_id}`}</span>
          <span className="text-txt-primary text-sm">{incident?.event_category || 'Security Incident'}</span>
          {incident?.is_simulated && <span className="sim-badge">SIMULATED</span>}
        </div>
        <div className="flex items-center gap-3">
          {incident?.severity && <SeverityBadge severity={incident.severity} />}
          <span className="text-txt-secondary text-xs">{analysis.analyzed_at ? new Date(analysis.analyzed_at).toLocaleString() : ''}</span>
          {expanded ? <ChevronUp size={16} className="text-cyber-cyan" /> : <ChevronDown size={16} className="text-txt-secondary" />}
        </div>
      </div>

      {expanded && (
        <div className="border-t border-navy-600 p-4 bg-navy-800/70">
          {analysis.risk_summary && (
            <div className="bg-err-bg/60 border border-err-border rounded-lg p-3 mb-4">
              <div className="text-err-text text-xs font-bold mb-1">RISK SUMMARY</div>
              <div className="text-txt-primary text-sm">{analysis.risk_summary}</div>
            </div>
          )}
          <div className="space-y-3">
            {sections.filter((s) => analysis[s.key] && analysis[s.key] !== 'N/A').map((s) => (
              <div key={s.key} className="subpanel">
                <div className="text-txt-secondary text-xs mb-1">{s.title}</div>
                <div className={`text-sm ${s.color}`}>{analysis[s.key]}</div>
              </div>
            ))}
          </div>
          <div className="mt-3 text-xs text-txt-secondary">
            Model: {analysis.model_used} · Tokens: {analysis.tokens_used}
          </div>
        </div>
      )}
    </div>
  )
}

export default function AIThreatAnalysis() {
  const [analyses, setAnalyses] = useState([])
  const [incidents, setIncidents] = useState([])
  const [devices, setDevices] = useState([])
  const [strideData, setStrideData] = useState({ overview: [], threats: [] })
  const [categoryFilter, setCategoryFilter] = useState('')
  const [loading, setLoading] = useState(true)
  const [analyzing, setAnalyzing] = useState({})
  const [selectedIncidentId, setSelectedIncidentId] = useState('')

  // Safe security validation state
  const [selectedDeviceId, setSelectedDeviceId] = useState('')
  const [validations, setValidations] = useState([])
  const [validating, setValidating] = useState(false)

  async function load() {
    setLoading(true)
    try {
      const params = categoryFilter ? { category: categoryFilter } : {}
      const [aRes, iRes, sRes, dRes] = await Promise.all([
        api.get('/ai'),
        api.get('/incidents'),
        api.get('/ai/stride/threats', { params }),
        api.get('/devices'),
      ])
      setAnalyses(aRes.data)
      setIncidents(iRes.data)
      setStrideData(sRes.data)
      setDevices(dRes.data)
      if (!selectedDeviceId && dRes.data.length > 0) {
        setSelectedDeviceId(String(dRes.data[0].id))
      }
    } catch (e) { console.error(e) }
    finally { setLoading(false) }
  }

  useEffect(() => { load() }, [categoryFilter])

  useEffect(() => {
    if (!selectedDeviceId) {
      setValidations([])
      return
    }
    api.get(`/ai/validation/${selectedDeviceId}`)
      .then((res) => setValidations(res.data))
      .catch(() => setValidations([]))
  }, [selectedDeviceId])

  async function runAnalysis() {
    if (!selectedIncidentId) return
    setAnalyzing((p) => ({ ...p, [selectedIncidentId]: true }))
    try {
      await api.post(`/ai/analyze/${selectedIncidentId}`)
      load()
    } catch (err) { alert(err.response?.data?.detail || 'Analysis failed') }
    finally { setAnalyzing((p) => ({ ...p, [selectedIncidentId]: false })) }
  }

  async function runValidation() {
    if (!selectedDeviceId) return
    setValidating(true)
    try {
      const res = await api.post(`/ai/validation/${selectedDeviceId}`)
      setValidations(res.data)
      load()
    } catch (err) {
      alert(err.response?.data?.detail || 'Validation failed')
    } finally {
      setValidating(false)
    }
  }

  const analyzedIds = new Set(analyses.map((a) => a.incident_id))
  const unanalyzed = incidents.filter((i) => !analyzedIds.has(i.id))

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between flex-wrap gap-3">
        <div>
          <h1 className="page-title"><Brain size={24} className="text-cyber-cyan" />AI Threat Analysis & STRIDE</h1>
          <p className="page-subtitle">CCTV-specific STRIDE threat modeling, risk scoring (Likelihood × Impact), and safe security validation</p>
        </div>
        <button onClick={load} className="btn-secondary flex items-center gap-2 text-sm">
          <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />Refresh
        </button>
      </div>

      {/* STRIDE 6-Category Overview */}
      <div className="card">
        <div className="flex items-center justify-between mb-4 flex-wrap gap-2">
          <h2 className="section-title">
            <ShieldAlert size={18} className="text-cyber-cyan" />STRIDE Threat Overview (IP CCTV Scope)
          </h2>
          {categoryFilter && (
            <button onClick={() => setCategoryFilter('')} className="text-xs text-cyber-cyan hover:underline">
              Clear filter ({categoryFilter})
            </button>
          )}
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {(strideData.overview.length > 0
            ? strideData.overview
            : Object.keys(STRIDE_META).map((c) => ({ category: c, count: 0, highest_severity: null }))
          ).map((item) => {
            const active = categoryFilter === item.category
            return (
              <button
                key={item.category}
                type="button"
                onClick={() => setCategoryFilter(active ? '' : item.category)}
                className={`text-left subpanel transition-all duration-150 ${
                  active ? 'border-cyber-cyan bg-cyber-cyan/10' : 'hover:border-cyber-cyan/50'
                }`}
              >
                <div className="flex items-center justify-between mb-1">
                  <span className="text-cyber-heading font-bold text-sm">{item.category}</span>
                  <span className="text-xs font-mono px-2 py-0.5 rounded bg-navy-700 text-txt-primary border border-navy-600">
                    {item.count}
                  </span>
                </div>
                <div className="text-txt-secondary text-xs mb-2">{STRIDE_META[item.category]}</div>
                <div>
                  {item.highest_severity ? (
                    <SeverityBadge severity={item.highest_severity} />
                  ) : (
                    <span className="badge-unknown">No threats</span>
                  )}
                </div>
              </button>
            )
          })}
        </div>
      </div>

      {/* Run AI + STRIDE Analysis Panel */}
      <div className="card border-cyber-cyan/40">
        <h2 className="section-title mb-3">
          <Zap size={16} className="text-cyber-cyan" />Run AI & STRIDE Threat Analysis
        </h2>
        <p className="text-txt-secondary text-xs mb-4">
          Select an incident to analyze. SecuraEmbed classifies verified CCTV evidence into STRIDE categories, computes Risk Score (Likelihood × Impact, 1–25), and generates mitigations without fabricating logs or CVEs.
        </p>
        <div className="flex flex-col sm:flex-row gap-3 sm:items-end">
          <div className="flex-1">
            <label className="label">Select Incident</label>
            <select className="input" value={selectedIncidentId} onChange={(e) => setSelectedIncidentId(e.target.value)}>
              <option value="">Choose an incident...</option>
              {incidents.map((i) => (
                <option key={i.id} value={i.id}>
                  [{i.severity?.toUpperCase()}] {i.incident_ref} — {i.event_category}
                  {analyzedIds.has(i.id) ? ' ✓ Analyzed' : ''}
                  {i.is_simulated ? ' [SIMULATED]' : ''}
                </option>
              ))}
            </select>
          </div>
          <button
            onClick={runAnalysis}
            disabled={!selectedIncidentId || analyzing[selectedIncidentId]}
            className="btn-primary flex items-center justify-center gap-2 shrink-0"
          >
            {analyzing[selectedIncidentId] ? <Loader size={14} className="animate-spin" /> : <Brain size={14} />}
            {analyzing[selectedIncidentId] ? 'Analyzing...' : 'Analyze with AI & STRIDE'}
          </button>
        </div>
        {unanalyzed.length > 0 && (
          <div className="mt-3 text-xs text-txt-secondary">{unanalyzed.length} incident(s) pending AI analysis</div>
        )}
      </div>

      {/* STRIDE Threat Classification Cards */}
      <div className="card">
        <h2 className="section-title mb-4">
          STRIDE Threat Classifications ({strideData.threats.length})
        </h2>
        {loading ? (
          <div className="text-center py-10"><Loader size={24} className="animate-spin mx-auto text-cyber-cyan" /></div>
        ) : strideData.threats.length === 0 ? (
          <div className="text-center py-10 text-txt-secondary text-sm">
            No STRIDE threats recorded yet. Run AI & STRIDE analysis on an incident above or simulate an event in Intrusion Detection.
          </div>
        ) : (
          <div className="space-y-2.5">
            {strideData.threats.map((t) => <StrideThreatCard key={t.id} threat={t} />)}
          </div>
        )}
      </div>

      {/* Safe Security Validation Panel */}
      <div className="card">
        <div className="flex items-center justify-between mb-3 flex-wrap gap-3">
          <h2 className="section-title">
            <ShieldCheck size={18} className="text-cyber-cyan" />Safe CCTV Security Validation
          </h2>
          <div className="flex items-center gap-2 flex-wrap">
            <select
              className="input py-1.5 text-xs w-auto"
              value={selectedDeviceId}
              onChange={(e) => setSelectedDeviceId(e.target.value)}
            >
              <option value="">Select camera...</option>
              {devices.map((d) => (
                <option key={d.id} value={d.id}>{d.camera_name} ({d.ip_address})</option>
              ))}
            </select>
            <button
              onClick={runValidation}
              disabled={!selectedDeviceId || validating}
              className="btn-primary text-xs flex items-center gap-1.5 py-2"
            >
              {validating ? <Loader size={12} className="animate-spin" /> : <ShieldCheck size={12} />}
              Run Safe Checks
            </button>
          </div>
        </div>
        <p className="text-txt-secondary text-xs mb-4">
          Performs non-destructive checks on recorded camera authentication, RBAC, HTTPS/TLS, exposed RTSP/HTTP services, configuration integrity, and availability. Checks are only marked Passed when actually verified.
        </p>

        {validations.length === 0 ? (
          <div className="subpanel text-center py-6 text-txt-secondary text-xs">
            Select a camera and click <strong>Run Safe Checks</strong> to record validation results.
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {validations.map((v) => (
              <div key={v.id} className="subpanel flex items-start justify-between gap-3">
                <div>
                  <div className="text-txt-primary text-sm font-semibold">{v.check_name}</div>
                  <div className="text-txt-secondary text-xs mt-1">{v.details}</div>
                </div>
                <div className="shrink-0"><ValidationBadge status={v.status} /></div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Incident AI Summaries */}
      <div className="card">
        <h2 className="section-title mb-4">Incident AI Analysis Summaries ({analyses.length})</h2>
        {loading ? (
          <div className="text-center py-10"><Loader size={24} className="animate-spin mx-auto text-cyber-cyan" /></div>
        ) : analyses.length === 0 ? (
          <div className="text-center py-10 text-txt-secondary">
            <Brain size={40} className="mx-auto mb-2 opacity-30 text-cyber-cyan" />
            <p className="text-sm">No incident summaries yet.</p>
          </div>
        ) : (
          <div className="space-y-2.5">
            {analyses.map((a) => {
              const inc = incidents.find((i) => i.id === a.incident_id)
              return <AnalysisCard key={a.id} analysis={a} incident={inc} />
            })}
          </div>
        )}
      </div>
    </div>
  )
}
