const STEPS = [
  { label: 'Uploading CSV to backend',               icon: '⬆' },
  { label: 'Parsing & validating file structure',    icon: '📋' },
  { label: 'Running deterministic checks',           icon: '🔍' },
  { label: 'Isolation Forest anomaly detection',     icon: '🤖' },
  { label: 'Sending to Groq AI for deep analysis',  icon: '⚡' },
  { label: 'Building your dashboard',               icon: '📊' },
]

export default function LoadingScreen({ activeStep, progress }) {
  return (
    <div className="loading-screen">
      <div className="loading-header">
        <div className="loading-title">Scanning dataset…</div>
        <div className="loading-subtitle">
          {activeStep > 0 && activeStep <= STEPS.length
            ? STEPS[activeStep - 1].label
            : 'Initialising…'}
        </div>
      </div>

      <div className="progress-wrap">
        <div className="progress-bar-outer">
          <div className="progress-bar-fill" style={{ width: `${progress}%` }} />
        </div>
        <div className="loading-steps">
          {STEPS.map((s, i) => {
            const n = i + 1
            const state = n < activeStep ? 'done' : n === activeStep ? 'active' : ''
            return (
              <div key={n} className={`loading-step ${state}`}>
                <div className="step-icon">
                  {n < activeStep ? '✓' : n === activeStep ? s.icon : n}
                </div>
                {s.label}
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}
