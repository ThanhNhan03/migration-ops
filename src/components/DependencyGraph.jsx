const NODE_W = 170;
const NODE_H = 56;
const GAP_X = 70;
const TOP = 40;

function shortLabel(name) {
  return name.startsWith("UI:") ? name.slice(3) : name;
}

export default function DependencyGraph({ migrationOrder }) {
  if (!migrationOrder || migrationOrder.length === 0) return null;

  const positions = {};
  migrationOrder.forEach((step, i) => {
    positions[step.module] = { x: i * (NODE_W + GAP_X) + 20, y: TOP };
  });

  const width = migrationOrder.length * (NODE_W + GAP_X) + 20;
  const height = TOP + NODE_H + 60;

  const edges = [];
  migrationOrder.forEach((step) => {
    (step.depends_on || []).forEach((dep) => {
      if (positions[dep]) {
        edges.push({ from: dep, to: step.module });
      }
    });
  });

  return (
    <div className="graph-scroll">
      <svg width={width} height={height}>
        <defs>
          <marker
            id="arrow"
            viewBox="0 0 10 10"
            refX="9"
            refY="5"
            markerWidth="7"
            markerHeight="7"
            orient="auto-start-reverse"
          >
            <path d="M 0 0 L 10 5 L 0 10 z" fill="var(--accent)" />
          </marker>
        </defs>
        {edges.map((e, i) => {
          const from = positions[e.from];
          const to = positions[e.to];
          const x1 = from.x + NODE_W;
          const y1 = from.y + NODE_H / 2;
          const x2 = to.x;
          const y2 = to.y + NODE_H / 2;
          const midX = (x1 + x2) / 2;
          return (
            <path
              key={i}
              d={`M ${x1} ${y1} C ${midX} ${y1}, ${midX} ${y2}, ${x2 - 8} ${y2}`}
              fill="none"
              stroke="var(--accent)"
              strokeWidth="2"
              markerEnd="url(#arrow)"
              opacity="0.7"
            />
          );
        })}
        {migrationOrder.map((step, i) => {
          const pos = positions[step.module];
          const isUi = step.module.startsWith("UI:");
          return (
            <g key={step.module} transform={`translate(${pos.x}, ${pos.y})`}>
              <rect
                width={NODE_W}
                height={NODE_H}
                rx="10"
                fill={isUi ? "var(--node-ui)" : "var(--node-cobol)"}
                stroke="var(--border)"
              />
              <text x={NODE_W / 2} y={22} textAnchor="middle" className="graph-node-title">
                {shortLabel(step.module)}
              </text>
              <text x={NODE_W / 2} y={40} textAnchor="middle" className="graph-node-sub">
                step {i + 1} · complexity {step.complexity}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}
