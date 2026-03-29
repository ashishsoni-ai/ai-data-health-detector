const CONF_SYMS = { high: '●●●', medium: '●●○', low: '●○○' }

function DownloadIcon() {
  return (
    <svg width="13" height="13" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
      <path strokeLinecap="round" strokeLinejoin="round" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
    </svg>
  )
}

export default function IssuesTable({ issues }) {
  if (!issues?.length) {
    return (
      <div className="table-card" style={{ padding: '2rem', textAlign: 'center', color: 'var(--text3)' }}>
        <div style={{ fontSize: '2rem', marginBottom: '0.5rem' }}>✓</div>
        <div style={{ fontSize: '0.85rem' }}>No issues detected</div>
      </div>
    )
  }

  return (
    <div className="table-card">
      <div style={{ overflowX: 'auto' }}>
        <table className="issues-table">
          <thead>
            <tr>
              <th>ID</th>
              <th>Severity</th>
              <th>Type</th>
              <th>Issue</th>
              <th>Affected</th>
              <th>Columns</th>
              <th>Auto-Fix</th>
            </tr>
          </thead>
          <tbody>
            {issues.map((iss, idx) => {
              const sev  = (iss.severity || 'low').toLowerCase()
              const fix  = iss.auto_fix || {}
              const conf = (fix.confidence || 'low').toLowerCase()

              const arows = iss.affected_rows
              const rowsStr = Array.isArray(arows)
                ? `${arows.length.toLocaleString()} rows`
                : arows != null ? String(arows) : '—'

              const cols = (iss.affected_columns || []).join(', ') || '—'

              return (
                <tr key={iss.id || idx}>
                  <td>
                    <span className="issue-id">{iss.id || `—`}</span>
                  </td>
                  <td>
                    <span className={`sev-badge sev-${sev}`}>
                      {sev === 'critical' ? '🔴' : sev === 'high' ? '🟠' : sev === 'medium' ? '🟡' : '⚪'}
                      {' '}{sev}
                    </span>
                  </td>
                  <td>
                    <span className="type-chip">{(iss.type || '').replace(/_/g, ' ')}</span>
                  </td>
                  <td style={{ minWidth: '280px', maxWidth: '420px' }}>
                    <div className="issue-title">{iss.title}</div>
                    <div className="issue-desc">{iss.description}</div>
                    {fix.example && (
                      <div className="issue-example">{fix.example}</div>
                    )}
                  </td>
                  <td>
                    <span className="affected-count">{rowsStr}</span>
                  </td>
                  <td style={{ maxWidth: '160px' }}>
                    <span className="affected-cols">{cols}</span>
                  </td>
                  <td style={{ minWidth: '140px' }}>
                    <div className={`fix-confidence conf-${conf}`}>
                      <span className="conf-dots">{CONF_SYMS[conf] || '○○○'}</span>
                      <span style={{ color: 'var(--text2)', fontFamily: 'var(--mono)', fontSize: '0.68rem' }}>{conf}</span>
                    </div>
                    <div className="fix-action">{(fix.action || '').replace(/_/g, ' ')}</div>
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </div>
  )
}
