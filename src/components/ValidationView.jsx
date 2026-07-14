import { useState } from "react";
import ConfidenceMeter from "./ConfidenceMeter.jsx";
import CodeBlock from "./CodeBlock.jsx";

export default function ValidationView({ validation, busy, onRun }) {
  const [showTests, setShowTests] = useState({});

  return (
    <section className="panel">
      <h2>3. Validation Agent</h2>
      <p className="panel-sub">
        Rule-based COPYBOOK/type checks, edge-case coverage, confidence scoring and a generated xUnit test.
      </p>

      {!validation && (
        <button className="primary-btn" disabled={busy} onClick={onRun}>
          {busy ? "Validating…" : "Run Validation Agent"}
        </button>
      )}

      {validation &&
        validation.modules.map((mod) => (
          <div key={mod.form_name} className="module-block">
            <div className="module-header">
              <h3>{mod.form_name}</h3>
              <span className={"pill pill-status-" + mod.status}>{mod.status.replace(/_/g, " ")}</span>
            </div>

            <div className="grid-2">
              <div>
                <h4>Field checks</h4>
                <div className="table-wrap">
                  <table>
                    <thead>
                      <tr>
                        <th>Field</th>
                        <th>Expected</th>
                        <th>Actual</th>
                        <th>Match</th>
                      </tr>
                    </thead>
                    <tbody>
                      {mod.field_checks.map((c) => (
                        <tr key={c.field}>
                          <td>{c.field}</td>
                          <td>{c.expected_type}</td>
                          <td>{c.actual_type || "missing"}</td>
                          <td>{c.match ? "✅" : "❌"}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
              <div>
                <h4>Confidence per artifact</h4>
                {Object.entries(mod.confidence_scores).map(([k, v]) => (
                  <ConfidenceMeter key={k} label={k} value={v} />
                ))}
              </div>
            </div>

            {mod.edge_case_warnings.length > 0 && (
              <div className="warnings">
                <h4>Warnings</h4>
                {mod.edge_case_warnings.map((w, i) => (
                  <div key={i} className="warning-item">
                    ⚠ {w}
                  </div>
                ))}
              </div>
            )}

            <button
              className="link-btn"
              onClick={() => setShowTests((s) => ({ ...s, [mod.form_name]: !s[mod.form_name] }))}
              type="button"
            >
              {showTests[mod.form_name] ? "Hide" : "Show"} generated xUnit test
            </button>
            {showTests[mod.form_name] && (
              <CodeBlock code={mod.generated_tests_csharp} language="csharp" />
            )}
          </div>
        ))}
    </section>
  );
}
