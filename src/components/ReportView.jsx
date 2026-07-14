import { marked } from "marked";

export default function ReportView({ report, busy, onRun }) {
  return (
    <section className="panel">
      <h2>4. Report Agent</h2>
      <p className="panel-sub">Aggregates Discovery + Conversion + Validation into a developer-facing report.</p>

      {!report && (
        <button className="primary-btn" disabled={busy} onClick={onRun}>
          {busy ? "Building report…" : "Generate Report"}
        </button>
      )}

      {report && (
        <>
          <div className="report-actions">
            <button
              className="secondary-btn"
              onClick={() => {
                const blob = new Blob([report.markdown], { type: "text/markdown" });
                const url = URL.createObjectURL(blob);
                const a = document.createElement("a");
                a.href = url;
                a.download = "migration_report.md";
                a.click();
                URL.revokeObjectURL(url);
              }}
            >
              Download migration_report.md
            </button>
          </div>
          <div
            className="markdown-render"
            dangerouslySetInnerHTML={{ __html: marked.parse(report.markdown) }}
          />
        </>
      )}
    </section>
  );
}
