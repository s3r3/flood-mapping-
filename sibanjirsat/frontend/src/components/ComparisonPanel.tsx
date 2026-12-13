import type { FloodClass, Summary } from "../types";

const LABELS: Record<FloodClass, string> = {
  flooded: "Genangan",
  partially_flooded: "Parsial",
  non_flooded: "Non-genangan",
};

interface Props {
  items: Summary[];
  active: string;
}

export default function ComparisonPanel({ items, active }: Props) {
  if (!items.length) return null;
  return (
    <details className="comparison panel">
      <summary>Bandingkan wilayah <span>{items.length} wilayah</span></summary>
      <div className="comparison-grid">
        {items.map((item) => (
          <article className={item.region === active ? "comparison-card active" : "comparison-card"} key={item.region}>
            <div className="comparison-title">
              <strong>{item.dataset}</strong>
              {item.region === active && <span className="badge">Dipilih</span>}
            </div>
            <span className="comparison-total">{item.total.toLocaleString("id-ID")} <small>sampel</small></span>
            <div className="comparison-classes">
              {(Object.keys(item.classes) as FloodClass[]).map((key) => (
                <span key={key}><i style={{ background: item.class_colors[key] }} />{LABELS[key]} {item.classes[key]}</span>
              ))}
            </div>
            <div className="comparison-metric">
              ΔVV tergenang: <b>{item.mean_darkening_db.flooded === null ? "—" : `${item.mean_darkening_db.flooded.toFixed(2)} dB`}</b>
              <small>{item.metric_rows} patch punya metrik ΔVV</small>
            </div>
          </article>
        ))}
      </div>
    </details>
  );
}
