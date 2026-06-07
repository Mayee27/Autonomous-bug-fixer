import './Pipeline.css'

export default function Pipeline({ steps, activeStep }) {
  return (
    <div className="pipeline">
      <div className="pipeline-header">
        <span className="pipeline-title">PIPELINE</span>
        <span className="pipeline-live">
          {activeStep ? <><span className="live-dot" />LIVE</> : 'COMPLETE'}
        </span>
      </div>

      <div className="pipeline-steps">
        {steps.map((step, i) => (
          <div key={step.id} className={`p-step ${step.status}`}>

            {/* Connector line */}
            {i < steps.length - 1 && (
              <div className={`p-connector ${step.status === 'done' ? 'done' : ''}`} />
            )}

            {/* Icon */}
            <div className="p-icon-wrap">
              <div className="p-icon">
                {step.status === 'running' && <span className="p-spinner" />}
                {step.status === 'done' && '✓'}
                {step.status === 'waiting' && step.icon}
                {step.status === 'skipped' && '–'}
                {step.status === 'error' && '✕'}
              </div>
            </div>

            {/* Content */}
            <div className="p-content">
              <div className="p-label">{step.label}</div>

              {/* Step-specific data preview */}
              {step.status === 'running' && (
                <div className="p-status">Processing...</div>
              )}
              {step.data && step.status === 'done' && (
                <StepData stepId={step.id} data={step.data} />
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

function StepData({ stepId, data }) {
  if (stepId === 1 && data.title) return (
    <div className="p-data">
      <span className="p-tag">#{data.issue_number}</span>
      <span className="p-val">{data.title?.slice(0, 40)}...</span>
    </div>
  )

  if (stepId === 2 && data.relevant_files) return (
    <div className="p-data">
      {data.relevant_files.slice(0, 2).map((f, i) => (
        <span key={i} className="p-file">{f.split('/').pop()}</span>
      ))}
    </div>
  )

  if (stepId === 3 && data.buggy_file) return (
    <div className="p-data">
      <span className="p-file">{data.buggy_file}</span>
      <span className="p-tag">{data.bug_line_numbers}</span>
    </div>
  )

  if (stepId === 4) return (
    <div className="p-data">
      <span className="p-val">{data.fix_explanation?.slice(0, 50)}...</span>
    </div>
  )

  if (stepId === 5) return (
    <div className="p-data">
      <span className={`p-tag ${data.tests_passed ? 'green' : 'red'}`}>
        {data.tests_passed ? 'PASSED' : 'FAILED'}
      </span>
    </div>
  )

  if (stepId === 7) return (
    <div className="p-data">
      <span className="p-tag green">PR OPENED</span>
    </div>
  )

  return null
}