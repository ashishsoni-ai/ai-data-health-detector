import { downloadExport } from '../utils/api'
import Charts from './Charts'
import IssuesTable from './IssuesTable'
import AnomalyStrip from './AnomalyStrip'
import ColumnProfiles from './ColumnProfiles'

function SectionHeader({ title, count }) {
  return (
    <div className="sec-hdr">
      <div className="sec-hdr-line" />
      <div className="sec-hdr-content">
        <span className="sec-hdr-title">{title}</span>
        {count != null && <span className="sec-hdr-count">{count}</span>}
      </div>
      <div className="sec-hdr-line" />
    </div>
  )
}

function DlIcon() {
  return (
    <svg width="13" height="13" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2.2">
      <path strokeLinecap="round" strokeLinejoin="round" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"/>
    </svg>
  )
}

export default function Dashboard({ data, onReset }) {
  const {
    filename, row_count, col_count, health_score, summary,
    issues = [], recommendations = [], quick_wins = [],
    pre_analysis = {}, session_id,
  } = data

  const pre   = pre_analysis
  const score = Math.max(0, Math.min(100, health_score || 0))
  const now   = new Date().toLocaleString()

  const isHealthy  = score >= 75
  const isDegraded = score >= 50
  const statusCls  = isHealthy ? 'healthy' : isDegraded ? 'degraded' : 'critical'
  const statusTxt  = isHealthy ? 'Healthy' : isDegraded ? 'Degraded' : 'Critical'
  const scoreColor = isHealthy ? 'var(--emerald)' : isDegraded ? 'var(--amber)' : 'var(--rose)'

  const sevCounts = {}
  issues.forEach(i => { sevCounts[i.severity] = (sevCounts[i.severity] || 0) + 1 })
  const critHigh  = (sevCounts.critical || 0) + (sevCounts.high || 0)
  const medium    = sevCounts.medium || 0
  const dupes     = pre.duplicate_count || 0
  const stale     = pre.stale_count || 0
  const anomalies = pre.anomaly?.anomaly_rows?.length || 0

  function dl(mode) {
    if (!session_id) { alert('Session expired — please re-run analysis.'); return }
    downloadExport(mode, session_id)
  }

  return (
    <div>
      {/* ── Dashboard header ── */}
      <div className="dash-topbar fade-in">
        <div>
          <div className="dash-eyebrow">{filename}</div>
          <div className="dash-title">Data Health <strong>Report</strong></div>
          <div className="dash-meta-pills">
            <span className="meta-pill">{row_count?.toLocaleString()} rows</span>
            <span className="meta-pill">{col_count} columns</span>
            <span className="meta-pill">{now}</span>
          </div>
        </div>
        <div className="dash-actions">
          <div className="export-group">
            <button className="export-btn" onClick={() => dl('cleaned')}>
              <DlIcon /> Cleaned CSV
            </button>
            <button className="export-btn" onClick={() => dl('flagged')}>
              <DlIcon /> Flagged Rows
            </button>
            <button className="export-btn" onClick={() => dl('anomalies')}>
              <DlIcon /> Anomalies
            </button>
          </div>
          <button className="new-scan-btn" onClick={onReset}>↩ New Scan</button>
        </div>
      </div>

      {/* ── Summary ── */}
      {summary && (
        <div className="summary-card fade-in">
          <div className="summary-icon">💡</div>
          <div className="summary-text">{summary}</div>
        </div>
      )}

      {/* ── Score + KPIs ── */}
      <div className="metrics-row fade-in-2">
        <div className="score-card">
          <div className="score-label">Health Score</div>
          <div className="score-num-wrap">
            <div className="score-num" style={{ color: scoreColor }}>{score}</div>
            <div className="score-denom">/100</div>
          </div>
          <span className={`score-status ${statusCls}`}>
            {statusCls === 'healthy' ? '✓' : statusCls === 'degraded' ? '⚠' : '✕'} {statusTxt}
          </span>
          <div className="score-track">
            <div className="score-fill" style={{ width: `${score}%`, background: scoreColor }} />
          </div>
        </div>

        <div className="kpi-grid">
          {[
            { val: critHigh,  label: 'Critical & High',  barColor: critHigh  > 0 ? 'var(--rose)'    : 'transparent', numColor: critHigh  > 0 ? 'var(--rose)'    : undefined },
            { val: medium,    label: 'Medium Issues',    barColor: medium    > 0 ? 'var(--amber)'   : 'transparent', numColor: medium    > 0 ? 'var(--amber)'   : undefined },
            { val: dupes,     label: 'Duplicates',       barColor: dupes     > 0 ? 'var(--rose)'    : 'transparent', numColor: dupes     > 0 ? 'var(--rose)'    : undefined },
            { val: stale,     label: 'Stale Entries',    barColor: stale     > 0 ? 'var(--amber)'   : 'transparent', numColor: stale     > 0 ? 'var(--amber)'   : undefined },
            { val: anomalies, label: 'ML Anomalies',     barColor: 'var(--sky)',                                     numColor: anomalies > 0 ? 'var(--sky)'     : undefined },
          ].map((k, i) => (
            <div className="kpi-cell" key={i}>
              <div className="kpi-top-bar" style={{ background: k.barColor }} />
              <div className="kpi-num" style={k.numColor && k.val > 0 ? { color: k.numColor } : {}}>
                {k.val.toLocaleString()}
              </div>
              <div className="kpi-label">{k.label}</div>
            </div>
          ))}
        </div>
      </div>

      {/* ── ML Anomaly panel ── */}
      {anomalies > 0 && <AnomalyStrip anomaly={pre.anomaly} />}

      {/* ── Charts ── */}
      {issues.length > 0 && (
        <div className="fade-in-3">
          <Charts issues={issues} />
        </div>
      )}

      {/* ── Column profiles ── */}
      {pre.column_profiles?.length > 0 && (
        <div className="fade-in-3">
          <SectionHeader title="Column Profiles" count={pre.column_profiles.length} />
          <ColumnProfiles profiles={pre.column_profiles} />
        </div>
      )}

      {/* ── Issues table ── */}
      <div className="fade-in-4">
        <SectionHeader title="Detected Issues" count={issues.length} />
        <IssuesTable issues={issues} />
      </div>

      {/* ── Recommendations ── */}
      {recommendations.length > 0 && (
        <div className="fade-in-5">
          <SectionHeader title="Recommendations" count={recommendations.length} />
          <div className="rec-grid">
            {recommendations.map(r => (
              <div className="rec-item" key={r.priority}>
                <div className="rec-num">{String(r.priority).padStart(2, '0')}</div>
                <div>
                  <div className="rec-title">{r.title}</div>
                  <div className="rec-detail">{r.detail}</div>
                  <div className="rec-impact">{r.impact}</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* ── Quick wins ── */}
      {quick_wins.length > 0 && (
        <div className="fade-in-5">
          <SectionHeader title="Quick Wins" count={quick_wins.length} />
          <div className="wins-grid">
            {quick_wins.map((w, i) => (
              <div className="win-cell" key={i}>
                <div className="win-num">{i + 1}</div>
                <div className="win-text">{w}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* ── Footer ── */}
      <div className="dash-footer">
        <div className="footer-left">
          <div className="footer-dot" />
          OpsLens AI · Data Health Audit · Isolation Forest ML
        </div>
        <div className="footer-right">Generated {now}</div>
      </div>
    </div>
  )
}
