import { useState } from 'react'
import './InputForm.css'

export default function InputForm({ onSubmit }) {
  const [issueUrl, setIssueUrl] = useState('')
  const [githubToken, setGithubToken] = useState('')
  const [showToken, setShowToken] = useState(false)

  const handleSubmit = (e) => {
    e.preventDefault()
    if (!issueUrl.trim() || !githubToken.trim()) return
    onSubmit({ issueUrl: issueUrl.trim(), githubToken: githubToken.trim() })
  }

  const isValid = issueUrl.includes('github.com') && githubToken.length > 10

  return (
    <div className="form-wrap">
      <div className="form-hero">
        <div className="form-badge">AI-POWERED</div>
        <h1 className="form-title">
          Fix bugs.<br />
          <span className="form-title-accent">Automatically.</span>
        </h1>
        <p className="form-sub">
          Paste a GitHub issue → the agent reads the code,
          finds the bug, writes a fix, runs tests, and opens a PR.
        </p>
      </div>

      <form className="form-card" onSubmit={handleSubmit}>
        <div className="form-grid">

          {/* Issue URL */}
          <div className="field">
            <label className="field-label">
              <span className="field-num">01</span>
              GitHub Issue URL
            </label>
            <input
              className="field-input"
              type="url"
              placeholder="https://github.com/owner/repo/issues/42"
              value={issueUrl}
              onChange={e => setIssueUrl(e.target.value)}
              required
            />
          </div>

          {/* GitHub Token */}
          <div className="field">
            <label className="field-label">
              <span className="field-num">02</span>
              GitHub Token
              <a
                href="https://github.com/settings/tokens"
                target="_blank"
                rel="noreferrer"
                className="field-link"
              >get token ↗</a>
            </label>
            <div className="field-input-wrap">
              <input
                className="field-input"
                type={showToken ? 'text' : 'password'}
                placeholder="ghp_xxxxxxxxxxxxxxxxxxxx"
                value={githubToken}
                onChange={e => setGithubToken(e.target.value)}
                required
              />
              <button
                type="button"
                className="field-toggle"
                onClick={() => setShowToken(v => !v)}
              >
                {showToken ? '🙈' : '👁️'}
              </button>
            </div>
            <p className="field-hint">Needs <code>repo</code> scope. Never stored.</p>
          </div>

        </div>

        <button
          className={`submit-btn ${isValid ? 'active' : ''}`}
          type="submit"
          disabled={!isValid}
        >
          <span className="submit-icon">⚡</span>
          Start Autonomous Fix
        </button>
      </form>

      {/* How it works */}
      <div className="how-it-works">
        <div className="how-title">HOW IT WORKS</div>
        <div className="how-steps">
          {[
            ['📋', 'Reads issue'],
            ['🔍', 'Explores code'],
            ['🎯', 'Finds bug'],
            ['🔧', 'Writes fix'],
            ['🧪', 'Runs tests'],
            ['🔄', 'Self-corrects'],
            ['🚀', 'Opens PR'],
          ].map(([icon, label], i) => (
            <div key={i} className="how-step">
              <span>{icon}</span>
              <span>{label}</span>
              {i < 6 && <span className="how-arrow">→</span>}
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}