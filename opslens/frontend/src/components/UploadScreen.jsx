import { useState, useRef } from 'react'

export default function UploadScreen({ onSubmit, error }) {
  const [file, setFile]         = useState(null)
  const [dragOver, setDragOver] = useState(false)
  const inputRef = useRef()

  function handleFile(f) {
    if (f && f.name.endsWith('.csv')) setFile(f)
  }
  function handleDrop(e) {
    e.preventDefault(); setDragOver(false)
    handleFile(e.dataTransfer.files[0])
  }
  function fmt(bytes) {
    if (bytes < 1024)        return `${bytes} B`
    if (bytes < 1024*1024)   return `${(bytes/1024).toFixed(1)} KB`
    return `${(bytes/1024/1024).toFixed(1)} MB`
  }

  return (
    <div className="upload-screen">
      {/* Hero text */}
      <div className="upload-hero">
        <div className="upload-eyebrow">
          <span className="eyebrow-dot" />
          ML-Powered · Production Ready
        </div>
        <h1 className="upload-title">
          <strong>Diagnose</strong> your data.<br />
          Catch problems <span className="highlight">before they cost you.</span>
        </h1>
        <p className="upload-sub">
          Drop any CSV file — OpsLens runs real Isolation Forest anomaly detection,
          duplicate analysis, and an AI-written audit report in seconds.
        </p>
        <div className="upload-features">
          <span className="upload-feature">Isolation Forest ML</span>
          <span className="upload-feature">Files up to 200 MB</span>
          <span className="upload-feature">Auto-fix exports</span>
          <span className="upload-feature">Groq AI analysis</span>
        </div>
      </div>

      {/* Upload card */}
      <div className="upload-card">
        <div
          className={`drop-zone${dragOver ? ' drag-over' : ''}`}
          onDragOver={e => { e.preventDefault(); setDragOver(true) }}
          onDragLeave={() => setDragOver(false)}
          onDrop={handleDrop}
          onClick={() => inputRef.current.click()}
        >
          <div className="drop-icon-wrap">📂</div>
          <div className="drop-label">Drop your CSV file here</div>
          <div className="drop-sub">or click to browse &nbsp;·&nbsp; .csv · max 200 MB</div>
          <input
            ref={inputRef} type="file" accept=".csv"
            style={{ display: 'none' }}
            onChange={e => handleFile(e.target.files[0])}
          />
        </div>

        {file && (
          <div style={{ padding: '0 1.5rem', marginTop: '1rem' }}>
            <div className="file-chosen visible">
              <span>✓</span>
              <span className="file-name">{file.name}</span>
              <span className="file-size">{fmt(file.size)}</span>
            </div>
          </div>
        )}

        <div className="upload-footer">
          {error && <div className="err-box">{error}</div>}
          <button
            className="scan-btn"
            disabled={!file}
            onClick={() => onSubmit(file)}
          >
            <svg width="15" height="15" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2.2">
              <path strokeLinecap="round" strokeLinejoin="round" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4"/>
            </svg>
            Run Analysis
          </button>
        </div>
      </div>
    </div>
  )
}
