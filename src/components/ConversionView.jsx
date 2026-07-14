import { useState } from "react";
import ProviderPicker from "./ProviderPicker.jsx";
import CodeBlock from "./CodeBlock.jsx";

const TABS = [
  { key: "controller_cs", label: "Controller", lang: "csharp" },
  { key: "view_cshtml", label: "Razor View", lang: "markup" },
  { key: "viewmodel_cs", label: "ViewModel", lang: "csharp" },
  { key: "interop_cs", label: "COBOL Interop", lang: "csharp" },
  { key: "behavioral_diff_md", label: "Behavioral Diff", lang: "markdown" },
];

export default function ConversionView({
  providers,
  conversion,
  approved,
  busy,
  onRun,
  onApprove,
  onReject,
}) {
  const [providerModel, setProviderModel] = useState({
    provider: "anthropic",
    model: providers.find((p) => p.id === "anthropic")?.default_model || "",
  });
  const [feedback, setFeedback] = useState("");
  const [activeTab, setActiveTab] = useState(TABS[0].key);

  return (
    <section className="panel">
      <h2>2. Conversion Agent</h2>
      <p className="panel-sub">
        Generates the MVC Controller, Razor View, ViewModel and COBOL interop wrapper.
      </p>

      {!conversion && (
        <div className="run-box">
          <ProviderPicker
            providers={providers}
            provider={providerModel.provider}
            model={providerModel.model}
            onChange={setProviderModel}
          />
          <button className="primary-btn" disabled={busy} onClick={() => onRun(providerModel, null)}>
            {busy ? "Generating…" : "Run Conversion Agent"}
          </button>
        </div>
      )}

      {conversion &&
        conversion.modules.map((mod) => (
          <div key={mod.form_name} className="module-block">
            <div className="module-header">
              <h3>
                {mod.form_name} → {mod.cobol_program}
              </h3>
              <span className={"pill " + (mod.generation_method === "llm" ? "pill-llm" : "pill-fallback")}>
                {mod.generation_method === "llm"
                  ? `${mod.provider} / ${mod.model}`
                  : "template fallback" + (mod.generation_error ? ` (${mod.generation_error})` : "")}
              </span>
            </div>

            <div className="tabs">
              {TABS.map((t) => (
                <button
                  key={t.key}
                  className={"tab " + (activeTab === t.key ? "tab-active" : "")}
                  onClick={() => setActiveTab(t.key)}
                  type="button"
                >
                  {t.label}
                </button>
              ))}
            </div>
            {TABS.filter((t) => t.key === activeTab).map((t) =>
              t.key === "behavioral_diff_md" ? (
                <div key={t.key} className="markdown-box">
                  <CodeBlock code={mod[t.key]} language="markdown" />
                </div>
              ) : (
                <CodeBlock key={t.key} code={mod[t.key]} language={t.lang} />
              )
            )}
          </div>
        ))}

      {conversion && !approved && (
        <div className="checkpoint">
          <h3>Human-in-the-loop checkpoint</h3>
          <p>Review the generated code above before it proceeds to Validation.</p>
          <div className="checkpoint-actions">
            <button className="primary-btn" onClick={onApprove}>
              ✅ Approve &amp; Continue
            </button>
            <div className="reject-row">
              <input
                type="text"
                placeholder="Reject with feedback (regenerates Conversion output)"
                value={feedback}
                onChange={(e) => setFeedback(e.target.value)}
              />
              <button
                className="secondary-btn"
                disabled={busy}
                onClick={() => onRun(providerModel, feedback || null)}
              >
                ↻ Reject &amp; Regenerate
              </button>
            </div>
          </div>
        </div>
      )}

      {approved && <div className="approved-banner">Approved by reviewer — proceeding to Validation.</div>}
    </section>
  );
}
