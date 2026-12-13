import { assetUrl } from "../api";
import type { FloodClass, Patch } from "../types";

const LABELS: Record<FloodClass, string> = {
  flooded: "Tergenang",
  partially_flooded: "Parsial",
  non_flooded: "Non-tergenang",
};

interface Props {
  patches: Patch[];
  total: number;
  loading: boolean;
  selected: Patch | null;
  onSelect: (patch: Patch) => void;
  onLoadMore: () => void;
}

export default function PatchGallery({
  patches, total, loading, selected, onSelect, onLoadMore,
}: Props) {
  return (
    <section className="panel gallery" aria-labelledby="gallery-title">
      <div className="panel-head">
        <h2 id="gallery-title">Patch dataset</h2>
        <span className="badge">{total} hasil</span>
      </div>
      {loading && <p className="muted">Memuat patch…</p>}
      {!loading && patches.length === 0 && (
        <p className="empty">Tidak ada patch yang cocok dengan filter.</p>
      )}
      <div className="grid">
        {patches.map((patch) => {
          const preview = assetUrl(
            patch.images.change ?? patch.images.after ?? patch.images.before ?? patch.images.grayscale,
          );
          return (
            <button
              key={patch.image_id}
              type="button"
              className={`card${selected?.image_id === patch.image_id ? " active" : ""}`}
              onClick={() => onSelect(patch)}
            >
              {preview ? (
                <img src={preview} alt={`Pratinjau ${patch.image_id}`} loading="lazy" />
              ) : (
                <div className="no-preview">Preview tidak tersedia</div>
              )}
              <div className="card-body">
                <span className={`pill ${patch.flood_status}`}>{LABELS[patch.flood_status]}</span>
                <strong>{patch.image_id}</strong>
                <span className="meta">{patch.darkening_db === null ? "ΔVV tidak tersedia" : `ΔVV ${patch.darkening_db.toFixed(2)} dB`}</span>
              </div>
            </button>
          );
        })}
      </div>
      {patches.length < total && (
        <button type="button" className="btn ghost" onClick={onLoadMore} disabled={loading}>
          Muat 50 lagi
        </button>
      )}
    </section>
  );
}
