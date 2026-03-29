import { useState } from 'react'
import UploadScreen from './components/UploadScreen'
import LoadingScreen from './components/LoadingScreen'
import Dashboard from './components/Dashboard'
import { analyzeCSV } from './utils/api'

const SCREEN = { UPLOAD: 'upload', LOADING: 'loading', DASHBOARD: 'dashboard' }

export default function App() {
  const [screen, setScreen]         = useState(SCREEN.UPLOAD)
  const [activeStep, setActiveStep] = useState(0)
  const [progress, setProgress]     = useState(0)
  const [result, setResult]         = useState(null)
  const [error, setError]           = useState(null)

  async function handleSubmit(file) {
    setError(null)
    setScreen(SCREEN.LOADING)
    setActiveStep(1); setProgress(10)

    const timers = [
      setTimeout(() => { setActiveStep(2); setProgress(25) }, 500),
      setTimeout(() => { setActiveStep(3); setProgress(40) }, 1200),
      setTimeout(() => { setActiveStep(4); setProgress(58) }, 2000),
      setTimeout(() => { setActiveStep(5); setProgress(74) }, 3200),
    ]

    try {
      const data = await analyzeCSV(file)
      timers.forEach(clearTimeout)
      setActiveStep(6); setProgress(100)
      await delay(350)
      setResult(data)
      setScreen(SCREEN.DASHBOARD)
      window.scrollTo(0, 0)
    } catch (err) {
      timers.forEach(clearTimeout)
      setError(err.message)
      setScreen(SCREEN.UPLOAD)
      setActiveStep(0); setProgress(0)
    }
  }

  function handleReset() {
    setResult(null); setError(null)
    setActiveStep(0); setProgress(0)
    setScreen(SCREEN.UPLOAD)
    window.scrollTo(0, 0)
  }

  return (
    <div className="app">
      <div className="topbar">
        <div className="logo">
          <div className="logo-icon">◈</div>
          <span className="logo-word">OpsLens</span>
          <span className="logo-tag">AI</span>
        </div>
        <div className="topbar-right">
          <span className="topbar-badge">
            Isolation Forest · <strong>Groq + Llama 3.3</strong>
          </span>
        </div>
      </div>

      {screen === SCREEN.UPLOAD    && <UploadScreen onSubmit={handleSubmit} error={error} />}
      {screen === SCREEN.LOADING   && <LoadingScreen activeStep={activeStep} progress={progress} />}
      {screen === SCREEN.DASHBOARD && result && <Dashboard data={result} onReset={handleReset} />}
    </div>
  )
}

function delay(ms) { return new Promise(r => setTimeout(r, ms)) }
