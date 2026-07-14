export default function ProviderPicker({ providers, provider, model, onChange }) {
  const current = providers.find((p) => p.id === provider);

  return (
    <div className="provider-picker">
      <div className="field">
        <label>LLM Provider</label>
        <select
          value={provider}
          onChange={(e) => {
            const next = providers.find((p) => p.id === e.target.value);
            onChange({ provider: e.target.value, model: next?.default_model || "" });
          }}
        >
          {providers.map((p) => (
            <option key={p.id} value={p.id}>
              {p.available ? "● " : "○ "}
              {p.label}
            </option>
          ))}
        </select>
      </div>
      <div className="field">
        <label>Model</label>
        <input
          type="text"
          value={model}
          onChange={(e) => onChange({ provider, model: e.target.value })}
        />
      </div>
      {current && (
        <div className={"provider-status " + (current.available ? "ok" : "warn")}>
          {current.available ? "Ready" : "Not available"} — {current.detail}
          {!current.available && (
            <span className="provider-fallback-note"> · will use the template fallback</span>
          )}
        </div>
      )}
    </div>
  );
}
