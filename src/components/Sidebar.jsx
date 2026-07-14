const STAGES = ["Discovery", "Conversion", "Validation", "Report"];

export default function Sidebar({ done, status, onReset }) {
  return (
    <aside className="sidebar">
      <div className="brand">
        <div className="brand-mark">MO</div>
        <div>
          <div className="brand-title">MigrationOps</div>
          <div className="brand-sub">VB4 + COBOL → ASP.NET MVC</div>
        </div>
      </div>

      <div className="stepper">
        {STAGES.map((s) => (
          <div key={s} className={"step " + (done[s] ? "step-done" : "")}>
            <span className="step-dot">{done[s] ? "✓" : ""}</span>
            <span>{s}</span>
          </div>
        ))}
      </div>

      {status && (
        <div className="metrics">
          <div className="metric">
            <div className="metric-value">{status.modules_processed}</div>
            <div className="metric-label">Modules processed</div>
          </div>
          <div className="metric">
            <div className="metric-value">{Math.round(status.success_rate * 100)}%</div>
            <div className="metric-label">Success rate</div>
          </div>
          <div className="metric">
            <div className="metric-value">{status.failures}</div>
            <div className="metric-label">Failures</div>
          </div>
          <div className="metric">
            <div className="metric-value">{status.warnings}</div>
            <div className="metric-label">Warnings</div>
          </div>
        </div>
      )}

      <button className="reset-btn" onClick={onReset} type="button">
        Reset run
      </button>
    </aside>
  );
}
