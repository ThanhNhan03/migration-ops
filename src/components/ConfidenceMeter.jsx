export default function ConfidenceMeter({ label, value }) {
  const color = value >= 70 ? "#22c55e" : value >= 40 ? "#eab308" : "#ef4444";
  return (
    <div className="meter">
      <div className="meter-label">
        <span>{label}</span>
        <span>{value}%</span>
      </div>
      <div className="meter-track">
        <div
          className="meter-fill"
          style={{ width: `${value}%`, backgroundColor: color }}
        />
      </div>
    </div>
  );
}
