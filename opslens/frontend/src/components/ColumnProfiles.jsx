export default function ColumnProfiles({ profiles }) {
  if (!profiles?.length) return null

  return (
    <div className="profiles-grid">
      {profiles.map(p => {
        const missingColor = p.missing_pct > 20 ? '#ef4444' : p.missing_pct > 5 ? '#f59e0b' : '#10b981'
        return (
          <div className="profile-card" key={p.name}>
            <div className="profile-col-name">
              <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{p.name}</span>
              <span className="profile-dtype">{p.is_numeric ? 'num' : 'text'}</span>
            </div>

            <div className="profile-stat">
              <span>Unique values</span>
              <span className="profile-stat-val">{p.unique_count.toLocaleString()}</span>
            </div>
            <div className="profile-stat">
              <span>Missing</span>
              <span className="profile-stat-val" style={{ color: missingColor }}>
                {p.missing_pct}%
              </span>
            </div>

            {p.is_numeric && (
              <>
                <div className="profile-stat">
                  <span>Range</span>
                  <span className="profile-stat-val">{p.min} – {p.max}</span>
                </div>
                <div className="profile-stat">
                  <span>Mean</span>
                  <span className="profile-stat-val">{p.mean}</span>
                </div>
              </>
            )}

            {!p.is_numeric && p.sample_values?.length > 0 && (
              <div className="profile-samples">
                <div className="profile-sample-label">Samples</div>
                {p.sample_values.slice(0, 3).map((v, i) => (
                  <div className="profile-sample-val" key={i}>{v || '(empty)'}</div>
                ))}
              </div>
            )}

            <div className="profile-missing-track">
              <div
                className="profile-missing-fill"
                style={{ width: `${Math.min(p.missing_pct, 100)}%`, background: missingColor }}
              />
            </div>
          </div>
        )
      })}
    </div>
  )
}
