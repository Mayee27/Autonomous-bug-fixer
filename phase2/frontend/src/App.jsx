import { useState } from 'react'
import InputForm from './components/InputForm.jsx'
import Pipeline from './components/Pipeline.jsx'
import ResultCard from './components/ResultCard.jsx'
import './App.css'

export default function App() {
  const [status, setStatus] = useState('idle')   // idle | running | done | error
  const [steps, setSteps] = useState([])
  const [result, setResult] = useState(null)
  const [activeStep, setActiveStep] = useState(null)

  const STEP_META = [
    { id: 1, label: 'Read Issue',       icon: '📋' },
    { id: 2, label: 'Explore Codebase', icon: '🔍' },
    { id: 3, label: 'Localize Bug',     icon: '🎯' },
    { id: 4, label: 'Write Fix',        icon: '🔧' },
    { id: 5, label: 'Run Tests',        icon: '🧪' },
    { id: 6, label: 'Self-Correct',     icon: '🔄' },
    { id: 7, label: 'Open PR',          icon: '🚀' },
  ]

  const handleSubmit = async ({ issueUrl, githubToken }) => {
    setStatus('running')
    setSteps(STEP_META.map(s => ({ ...s, status: 'waiting', data: null })))
    setResult(null)
    setActiveStep(null)

    try {
      const res = await fetch(`${import.meta.env.VITE_API_URL}/fix`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ issue_url: issueUrl, github_token: githubToken }),
      })

      const reader = res.body.getReader()
      const decoder = new TextDecoder()

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        const chunk = decoder.decode(value)
        const lines = chunk.split('\n').filter(l => l.startsWith('data: '))

        for (const line of lines) {
          try {
            const event = JSON.parse(line.slice(6))
            handleEvent(event)
          } catch {}
        }
      }
    } catch (err) {
      setStatus('error')
      setResult({ error: err.message })
    }
  }

  const handleEvent = (event) => {
    if (event.type === 'step_start') {
      setActiveStep(event.step)
      setSteps(prev => prev.map(s =>
        s.id === event.step ? { ...s, status: 'running' } : s
      ))
    }

    if (event.type === 'step_done') {
      setSteps(prev => prev.map(s =>
        s.id === event.step ? { ...s, status: 'done', data: event.data } : s
      ))
    }

    if (event.type === 'complete') {
      setStatus('done')
      setResult(event)
      setActiveStep(null)
      setSteps(prev => prev.map(s => ({
        ...s,
        status: s.status === 'waiting' ? 'skipped' : s.status
      })))
    }

    if (event.type === 'error') {
      setStatus('error')
      setResult({ error: event.message })
      setActiveStep(null)
    }
  }

  const handleReset = () => {
    setStatus('idle')
    setSteps([])
    setResult(null)
    setActiveStep(null)
  }

  return (
    <div className="app">
      <header className="header">
        <div className="header-inner">
          <div className="logo">
            <span className="logo-icon">⚡</span>
            <span className="logo-text">BugFixer<span className="logo-ai">.ai</span></span>
          </div>
          <div className="header-tag">Autonomous · LangGraph · GPT-4</div>
        </div>
      </header>

      <main className="main">
        {status === 'idle' && (
          <InputForm onSubmit={handleSubmit} />
        )}

        {(status === 'running' || status === 'done' || status === 'error') && (
          <div className="workspace">
            <Pipeline steps={steps} activeStep={activeStep} />
            {result && (
              <ResultCard result={result} status={status} onReset={handleReset} />
            )}
          </div>
        )}
      </main>

      <footer className="footer">
        <span>Built with LangGraph + FastAPI + React</span>
      </footer>
    </div>
  )
}