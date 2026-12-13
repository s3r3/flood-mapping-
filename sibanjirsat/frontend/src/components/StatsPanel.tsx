import type { FloodClass, Summary } from "../types";

const LABELS: Record<FloodClass, string> = {
  flooded: "Tergenang",
  partially_flooded: "Parsial",
  non_flooded: "Non-tergenang",
};

interface Props {
  summary: Summary | null;
  activeClass: FloodClass | "all";
  onClassChange: (value: FloodClass | "all") => void;
}

export default function StatsPanel({ summary, activeClass, onClassChange }: Props) {
  if (!summary) {
    return <div className="panel muted">Memuat statistik…</div>;
  }
  const total = summary.total || 1;
  return (
    <section className="panel" aria-labelledby="stats-title">
      <div className="panel-head">
        <h2 id="stats-title">Ringkasan dataset</h2>
        <span className="badge">{summary.total} patch</span>
      </div>
      <p className="dataset-name">{summary.dataset}</p>
      <div className="class-list">
        {(Object.keys(summary.classes) as FloodClass[]).map((key) => {
          const count = summary.classes[key];
          const pct = Math.round((count / total) * 100);
          const mean = summary.mean_darkening_db[key];
          return (
            <button
              key={key}
              type="button"
              className={`class-row${activeClass === key ? " active" : ""}`}
              onClick={() => onClassChange(activeClass === key ? "all" : key)}
            >
              <span className="class-dot" style={{ background: summary.class_colors[key] }} />
              <span className="class-label">{LABELS[key]}</span>
              <span className="class-count">{count}</span>
              <span className="class-bar">
                <i style={{ width: `${pct}%`, background: summary.class_colors[key] }} />
              </span>
              <span className="class-mean">{mean === null ? "—" : `${mean.toFixed(2)} dB`}</span>
            </button>
          );
        })}
      </div>
      <dl className="kv">
        <div>
          <dt>Ambang air</dt>
          <dd>{summary.water_threshold_db === null ? "tidak tersedia" : Array.isArray(summary.water_threshold_db) ? summary.water_threshold_db.join(" / ") : summary.water_threshold_db} {summary.water_threshold_db === null ? "" : "dB"}</dd>
        </div>
        <div>
          <dt>ΔVV rata-rata</dt>
          <dd>{summary.mean_darkening_db.flooded?.toFixed(2) ?? "—"} dB (tergenang)</dd>
        </div>
      </dl>
      <p className="disclaimer">{summary.label_status}</p>
    </section>
  );
}
