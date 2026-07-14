import { useEffect, useState } from "react";
import { api } from "./api.js";
import Sidebar from "./components/Sidebar.jsx";
import DiscoveryView from "./components/DiscoveryView.jsx";
import ConversionView from "./components/ConversionView.jsx";
import ValidationView from "./components/ValidationView.jsx";
import ReportView from "./components/ReportView.jsx";

export default function App() {
  const [providers, setProviders] = useState([]);
  const [discovery, setDiscovery] = useState(null);
  const [conversion, setConversion] = useState(null);
  const [validation, setValidation] = useState(null);
  const [report, setReport] = useState(null);
  const [approved, setApproved] = useState(false);
  const [busy, setBusy] = useState(null);
  const [error, setError] = useState(null);
  const [backendUp, setBackendUp] = useState(null);

  useEffect(() => {
    api
      .health()
      .then(() => setBackendUp(true))
      .catch(() => setBackendUp(false));
    api
      .providers()
      .then(setProviders)
      .catch(() => {});
  }, []);

  async function guarded(stage, fn) {
    setError(null);
    setBusy(stage);
    try {
      await fn();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(null);
    }
  }

  const runDiscovery = () =>
    guarded("discovery", async () => {
      const result = await api.runDiscovery();
      setDiscovery(result);
      setConversion(null);
      setValidation(null);
      setReport(null);
      setApproved(false);
    });

  const runConversion = (providerModel, feedback) =>
    guarded("conversion", async () => {
      const result = await api.runConversion({
        provider: providerModel.provider,
        model: providerModel.model,
        feedback,
      });
      setConversion(result);
      setApproved(false);
      setValidation(null);
      setReport(null);
    });

  const runValidation = () =>
    guarded("validation", async () => {
      const result = await api.runValidation();
      setValidation(result);
      setReport(null);
    });

  const runReport = () =>
    guarded("report", async () => {
      const result = await api.runReport();
      setReport(result);
    });

  const reset = () =>
    guarded("reset", async () => {
      await api.reset();
      setDiscovery(null);
      setConversion(null);
      setValidation(null);
      setReport(null);
      setApproved(false);
    });

  const done = {
    Discovery: !!discovery,
    Conversion: !!conversion,
    Validation: !!validation,
    Report: !!report,
  };

  return (
    <div className="app">
      <Sidebar done={done} status={report?.status} onReset={reset} />
      <main className="main">
        <header className="topbar">
          <h1>Harness-Driven Migration Dashboard</h1>
          {backendUp === false && (
            <span className="badge badge-down">Backend unreachable — run `npm run backend`</span>
          )}
        </header>

        {error && <div className="error-banner">{error}</div>}

        {!discovery && (
          <section className="panel landing">
            <h2>1. Discovery Agent</h2>
            <p className="panel-sub">
              Parses sample_data/vb, sample_data/cobol and sample_data/copybook — deterministic, no LLM.
            </p>
            <button className="primary-btn" disabled={busy === "discovery"} onClick={runDiscovery}>
              {busy === "discovery" ? "Analyzing…" : "Run Discovery Agent"}
            </button>
          </section>
        )}

        {discovery && <DiscoveryView discovery={discovery} />}

        {discovery && (
          <ConversionView
            providers={providers}
            conversion={conversion}
            approved={approved}
            busy={busy === "conversion"}
            onRun={runConversion}
            onApprove={() => setApproved(true)}
          />
        )}

        {approved && conversion && (
          <ValidationView validation={validation} busy={busy === "validation"} onRun={runValidation} />
        )}

        {validation && <ReportView report={report} busy={busy === "report"} onRun={runReport} />}
      </main>
    </div>
  );
}
