import type { MapLayer } from "../types";

interface Props {
  layers: MapLayer[];
  active: Record<string, boolean>;
  opacity: Record<string, number>;
  onToggle: (id: string) => void;
  onOpacity: (id: string, value: number) => void;
}

export default function LayerControls({ layers, active, opacity, onToggle, onOpacity }: Props) {
  return (
    <section className="panel" aria-labelledby="layers-title">
      <div className="panel-head">
        <h2 id="layers-title">Layer peta</h2>
      </div>
      <ul className="layer-list">
        {layers.map((layer) => (
          <li key={layer.id}>
            <label>
              <input
                type="checkbox"
                checked={Boolean(active[layer.id])}
                onChange={() => onToggle(layer.id)}
              />
              <span>{layer.name}</span>
            </label>
            {active[layer.id] && (
              <label className="opacity-row">
                <span>Transparansi</span>
                <input
                  type="range"
                  min="0"
                  max="100"
                  value={Math.round((opacity[layer.id] ?? layer.opacity) * 100)}
                  onChange={(event) => onOpacity(layer.id, Number(event.target.value) / 100)}
                  aria-label={`Transparansi ${layer.name}`}
                />
              </label>
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}
