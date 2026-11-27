import './ResultCard.css'

export default function ResultCard({ result, status, onReset }) {
  if (status === 'error') return (
    <div className="result error-card">
      <div className="result-header">
        <span className="result-icon">❌</span>
        <span className="result-title">Something went wrong</span>
      </div>
      <div className="error-msg">{result.error}</div>
      <button className="reset-btn" onClick={onReset}>← Try Again</button>
    </div>
  )

  const { pr_url, tests_passed, fix_attempts, buggy_file, bug_explanation, fix_explanation, known_failures, error } = result

  return (
    <div className="result">
      {/* Status banner */}
      <div className={`result-banner ${pr_url ? 'success' : 'partial'}`}>
        <span className="banner-icon">{pr_url ? '🎉' : '⚠️'}</span>
        <span className="banner-text">
          {pr_url ? 'Pull Request Opened Successfully!' : 'Fix complete — PR could not be opened'}
        </span>
      </div>

      {/* PR Link */}
      {pr_url && (
        <a href={pr_url} target="_blank" rel="noreferrer" className="pr-link">
          <span className="pr-link-icon">🔗</span>
          <div>
            <div className="pr-link-label">PULL REQUEST</div>
            <div className="pr-link-url">{pr_url}</div>
          </div>
          <span className="pr-link-arrow">↗</span>
        </a>
      )}

      {/* Why the PR failed */}
      {!pr_url && error && (
        <div className="explain-block">
          <div className="explain-label">⚠️ WHY THE PR COULD NOT BE OPENED</div>
          <p className="explain-text">{error}</p>
        </div>
      )}

      {/* Stats row */}
      <div className="stats-row">
        <div className="stat">
          <div className="stat-label">TESTS</div>
          <div className={`stat-val ${tests_passed ? 'green' : 'red'}`}>
            {tests_passed ? 'PASSED' : 'FAILED'}
          </div>
        </div>
        <div className="stat">
          <div className="stat-label">ATTEMPTS</div>
          <div className="stat-val">{fix_attempts}</div>
        </div>
        <div className="stat">
          <div className="stat-label">FILE FIXED</div>
          <div className="stat-val file">{buggy_file?.split('/').pop() || '—'}</div>
        </div>
      </div>

      {/* Tests that were already failing before the fix */}
      {known_failures?.length > 0 && (
        <div className="explain-block">
          <div className="explain-label">ℹ️ ALREADY FAILING BEFORE THE FIX (UNRELATED)</div>
          <p className="explain-text">{known_failures.join(', ')}</p>
        </div>
      )}

      {/* Bug explanation */}
      {bug_explanation && (
        <div className="explain-block">
          <div className="explain-label">🐛 BUG FOUND</div>
          <p className="explain-text">{bug_explanation}</p>
        </div>
      )}

      {/* Fix explanation */}
      {fix_explanation && (
        <div className="explain-block fix">
          <div className="explain-label">🔧 FIX APPLIED</div>
          <p className="explain-text">{fix_explanation}</p>
        </div>
      )}

      {/* Actions */}
      <div className="result-actions">
        <button className="reset-btn" onClick={onReset}>← Fix Another Bug</button>
        {pr_url && (
          <a href={pr_url} target="_blank" rel="noreferrer" className="view-pr-btn">
            View PR ↗
          </a>
        )}
      </div>
    </div>
  )
}