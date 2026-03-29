/**
 * OpsLens AI — API client
 * No API keys here. All credentials live in backend .env
 */

const BASE = '/api/v1'

/**
 * Upload CSV, returns full AnalysisResponse JSON.
 * @param {File} file
 */
export async function analyzeCSV(file) {
  const form = new FormData()
  form.append('file', file)

  const resp = await fetch(`${BASE}/analyze`, {
    method: 'POST',
    body: form,
  })

  if (!resp.ok) {
    const err = await resp.json().catch(() => ({}))
    throw new Error(err.detail || `Server error ${resp.status}`)
  }

  return resp.json()
}

/**
 * Trigger a CSV download from the backend.
 * @param {'cleaned'|'flagged'|'anomalies'} mode
 * @param {string} sessionId
 */
export function downloadExport(mode, sessionId) {
  const url = `${BASE}/export/${mode}?session_id=${encodeURIComponent(sessionId)}`
  const a = document.createElement('a')
  a.href = url
  a.download = ''
  document.body.appendChild(a)
  a.click()
  a.remove()
}
