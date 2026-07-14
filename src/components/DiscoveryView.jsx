import DependencyGraph from "./DependencyGraph.jsx";

function Table({ columns, rows }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            {columns.map((c) => (
              <th key={c.key}>{c.label}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={i}>
              {columns.map((c) => (
                <td key={c.key}>{c.render ? c.render(row) : String(row[c.key] ?? "")}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function DiscoveryView({ discovery }) {
  const form = discovery.vb_forms[0];
  const copybook = discovery.copybooks[0];

  return (
    <section className="panel">
      <h2>1. Discovery Agent</h2>
      <p className="panel-sub">
        Deterministic parsing of VB forms, COBOL programs and copybooks — no LLM involved.
      </p>

      <h3>Suggested Migration Order</h3>
      <DependencyGraph migrationOrder={discovery.migration_order} />

      <div className="grid-2">
        <div>
          <h3>VB Form — {form.form_name}</h3>
          <div className="stat-row">
            <span>{form.controls.length} controls</span>
            <span>{form.events.length} events</span>
            <span>{form.loc} LOC</span>
          </div>
          <Table
            columns={[
              { key: "name", label: "Control" },
              { key: "type", label: "Type" },
              { key: "caption", label: "Caption" },
            ]}
            rows={form.controls}
          />
          <Table
            columns={[
              { key: "name", label: "Event" },
              { key: "loc", label: "LOC" },
              {
                key: "calls_cobol",
                label: "Calls COBOL",
                render: (r) => r.calls_cobol.join(", ") || "—",
              },
            ]}
            rows={form.events}
          />
        </div>

        <div>
          <h3>COBOL Programs</h3>
          <Table
            columns={[
              { key: "program_id", label: "Program" },
              { key: "cyclomatic_complexity", label: "Complexity" },
              { key: "loc", label: "LOC" },
              {
                key: "calls_external",
                label: "Depends on",
                render: (r) => r.calls_external.join(", ") || "—",
              },
            ]}
            rows={discovery.cobol_programs}
          />

          <h3>Risk Assessment</h3>
          <Table
            columns={[
              { key: "program_id", label: "Program" },
              {
                key: "risk_level",
                label: "Risk",
                render: (r) => <span className={"pill pill-" + r.risk_level.toLowerCase()}>{r.risk_level}</span>,
              },
              { key: "risk_score", label: "Score" },
            ]}
            rows={discovery.risk_assessment}
          />
        </div>
      </div>

      <h3>Copybook — {copybook.record_name}</h3>
      <Table
        columns={[
          { key: "name", label: "Field" },
          { key: "pic", label: "PIC" },
          { key: "usage", label: "Usage", render: (r) => r.usage || "—" },
          { key: "dotnet_type", label: ".NET Type" },
          { key: "size", label: "Size" },
          {
            key: "flags",
            label: "Edge cases",
            render: (r) => {
              const flags = [];
              if (r.redefines) flags.push("REDEFINES " + r.redefines);
              if (r.condition_names?.length) flags.push("88-level");
              if (r.usage) flags.push(r.usage);
              return flags.length ? (
                <span className="pill pill-edge">{flags.join(", ")}</span>
              ) : (
                "—"
              );
            },
          },
        ]}
        rows={copybook.fields}
      />

      <h3>VB → COBOL Mapping</h3>
      <Table
        columns={[
          { key: "vb_form", label: "VB Form" },
          { key: "vb_event", label: "Event" },
          { key: "cobol_program", label: "COBOL Program" },
          { key: "confidence", label: "Confidence" },
        ]}
        rows={discovery.vb_to_cobol_mapping}
      />
    </section>
  );
}
