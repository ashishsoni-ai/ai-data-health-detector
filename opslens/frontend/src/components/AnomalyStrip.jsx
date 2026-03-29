import { useState } from 'react'

export default function AnomalyStrip({ anomaly }) {
  const [expanded, setExpanded] = useState(false)
  if (!anomaly?.anomaly_rows?.length) return null

  const { anomaly_rows, features_used, top_anomalies } = anomaly
  const shown = anomaly_rows.slice(0, 24)
  const extra = anomaly_rows.length - shown.length
  const featureKeys = top_anomalies?.[0]
    ? Object.keys(top_anomalies[0]).filter(k => !k.startsWith('_'))
    : []

  return (
    <div className="anomaly-panel fade-in-2">
      <div className="anomaly-panel-header">
        <div className="anomaly-panel-title">
          <div className="anomaly-badge-icon">🤖</div>
          Isolation Forest Detection
          <span className="anomaly-count">{anomaly_rows.length} anomalies</span>
        </div>
      </div>

      <div className="anomaly-body">
        <div className="anomaly-meta">
          Features analysed: <span>{features_used.join(', ')}</span>
        </div>

        <div className="anomaly-pills">
          {shown.map(r => (
            <span className="anomaly-pill" key={r}>row {r}</span>
          ))}
          {extra > 0 && (
            <span className="anomaly-pill" style={{ opacity: 0.5 }}>+{extra} more</span>
          )}
        </div>

        {top_anomalies?.length > 0 && (
          <>
            <button
              className="anomaly-expand-btn"
              onClick={() => setExpanded(v => !v)}
            >
              {expanded ? '▲ Hide' : '▾ View'} top anomalous rows
            </button>

            {expanded && (
              <div className="anomaly-table-wrap">
                <table className="anomaly-table">
                  <thead>
                    <tr>
                      <th>Row</th>
                      <th>Score</th>
                      {featureKeys.slice(0, 6).map(k => <th key={k}>{k}</th>)}
                    </tr>
                  </thead>
                  <tbody>
                    {top_anomalies.map((a, i) => (
                      <tr key={i}>
                        <td className="cell-row">#{a._row}</td>
                        <td className="cell-score">{a._score?.toFixed(4)}</td>
                        {featureKeys.slice(0, 6).map(k => (
                          <td key={k}>{a[k]}</td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  )
}
