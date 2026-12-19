import { useEffect, useState } from 'react'

const API = 'http://localhost:8000'

export default function App() {
  const [incidents, setIncidents] = useState([])
  const [logs, setLogs] = useState([])
  const [severityFilter, setSeverityFilter] = useState('')
  const [serviceFilter, setServiceFilter] = useState('')

  const fetchData = async () => {
    try {
      const incRes = await fetch(`${API}/api/v1/incidents?limit=20`)
      if (incRes.ok) setIncidents(await incRes.json())
      const params = new URLSearchParams({ limit: '50' })
      if (severityFilter) params.set('severity', severityFilter)
      if (serviceFilter) params.set('service', serviceFilter)
      const logRes = await fetch(`${API}/api/v1/logs?${params}`)
      if (logRes.ok) setLogs(await logRes.json())
    } catch (e) { console.error(e) }
  }

  useEffect(() => {
    fetchData()
    const id = setInterval(fetchData, 3000)
    return () => clearInterval(id)
  }, [severityFilter, serviceFilter])

  const avgLatency = logs.length
    ? (logs.reduce((s, l) => s + l.latency_ms, 0) / logs.length).toFixed(1)
    : '0.0'
  const errorCount = logs.filter((l) => l.severity === 'ERROR' || l.severity === 'CRITICAL').length
  const badgeColor = (s) => (s === 'CRITICAL' ? '#ef4444' : s === 'ERROR' ? '#f97316' : s === 'WARN' ? '#eab308' : '#22c55e')
  return (
    <div style={{ maxWidth: 1180, margin: '0 auto', padding: '24px 20px' }}>
      <header style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24 }}>
        <div>
          <h1 style={{ margin: 0, fontSize: 24 }}>Incident Copilot</h1>
          <p style={{ margin: '4px 0 0', color: '#9ca3af', fontSize: 13 }}>Real-time observability &amp; IsolationForest anomaly detection</p>
        </div>
        <span style={{ fontSize: 12, color: '#22c55e', border: '1px solid #22c55e44', padding: '4px 10px', borderRadius: 999 }}>● Live</span>
      </header>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 16, marginBottom: 24 }}>
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: 10, padding: 16 }}>
          <div style={{ fontSize: 12, color: '#9ca3af' }}>Active Incidents</div>
          <div style={{ fontSize: 28, fontWeight: 700, color: incidents.length ? '#f87171' : '#e5e7eb' }}>{incidents.length}</div>
        </div>
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: 10, padding: 16 }}>
          <div style={{ fontSize: 12, color: '#9ca3af' }}>Avg Latency (last 50)</div>
          <div style={{ fontSize: 28, fontWeight: 700 }}>{avgLatency} ms</div>
        </div>
        <div style={{ background: '#111827', border: '1px solid #1f2937', borderRadius: 10, padding: 16 }}>
          <div style={{ fontSize: 12, color: '#9ca3af' }}>Errors / Critical</div>
          <div style={{ fontSize: 28, fontWeight: 700, color: errorCount ? '#fb923c' : '#e5e7eb' }}>{errorCount}</div>
        </div>
      </div>
      <h2 style={{ fontSize: 16, marginBottom: 12 }}>AI-Detected Incidents</h2>
      <div style={{ display: 'grid', gap: 12, marginBottom: 24 }}>
        {incidents.map((inc) => (
          <div key={inc.id} style={{ background: '#111827', border: '1px solid #7f1d1d', borderRadius: 10, padding: 16 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
              <span><strong style={{ color: badgeColor(inc.severity) }}>{inc.severity}</strong> · {inc.service} · {inc.avg_latency_ms} ms ({inc.error_count} errors)</span>
              <span style={{ color: '#6b7280', fontSize: 12 }}>{new Date(inc.created_at).toLocaleString()}</span>
            </div>
            <p style={{ margin: 0, fontSize: 13.5, color: '#d1d5db' }}>{inc.summary}</p>
          </div>
        ))}
      </div>
      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 10 }}>
        <h2 style={{ fontSize: 16, margin: 0 }}>Recent Logs</h2>
        <div style={{ display: 'flex', gap: 8 }}>
          <input placeholder="Filter service" value={serviceFilter} onChange={(e) => setServiceFilter(e.target.value)} style={{ background: '#111827', border: '1px solid #374151', color: '#e5e7eb', borderRadius: 6, padding: '6px 10px', fontSize: 12 }} />
          <select value={severityFilter} onChange={(e) => setSeverityFilter(e.target.value)} style={{ background: '#111827', border: '1px solid #374151', color: '#e5e7eb', borderRadius: 6, padding: '6px 10px', fontSize: 12 }}>
            <option value="">All</option><option value="INFO">INFO</option><option value="WARN">WARN</option><option value="ERROR">ERROR</option><option value="CRITICAL">CRITICAL</option>
          </select>
        </div>
      </div>
      <table style={{ width: '100%', borderCollapse: 'collapse', background: '#111827', fontSize: 13 }}>
        <thead><tr style={{ background: '#1f2937', textAlign: 'left', color: '#9ca3af' }}><th style={{ padding: 8 }}>Time</th><th style={{ padding: 8 }}>Service</th><th style={{ padding: 8 }}>Severity</th><th style={{ padding: 8 }}>Latency</th><th style={{ padding: 8 }}>Message</th></tr></thead>
        <tbody>{logs.map((l) => (<tr key={l.id} style={{ borderTop: '1px solid #1f2937' }}><td style={{ padding: 8, color: '#9ca3af' }}>{new Date(l.timestamp).toLocaleTimeString()}</td><td style={{ padding: 8 }}>{l.service}</td><td style={{ padding: 8, color: badgeColor(l.severity), fontWeight: 600 }}>{l.severity}</td><td style={{ padding: 8 }}>{l.latency_ms} ms</td><td style={{ padding: 8 }}>{l.message}</td></tr>))}</tbody>
      </table>
    </div>
  )
}
