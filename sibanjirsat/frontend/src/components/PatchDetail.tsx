import { useEffect, useState } from "react";
import { assetUrl } from "../api";
import type { FloodClass, Patch } from "../types";

const LABELS: Record<FloodClass, string> = {
  flooded: "Tergenang",
  partially_flooded: "Parsial",
  non_flooded: "Non-tergenang",
};

interface Props {
  patch: Patch | null;
  onClose: () => void;
}

export default function PatchDetail({ patch, onClose }: Props) {
  const [swipe, setSwipe] = useState(50);

  useEffect(() => {
    if (!patch) return;
    setSwipe(50);
    const handler = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [patch, onClose]);

  if (!patch) return null;
  const paired = Boolean(patch.images.before && patch.images.after);
  const standalone: [string, string][] = [];
  if (paired && patch.images.change) standalone.push(["Perubahan", patch.images.change]);
  if (!paired && patch.images.after) standalone.push(["VV scene", patch.images.after]);
  if (!paired && !patch.images.after && patch.images.grayscale) standalone.push(["Grayscale", patch.images.grayscale]);
  if (patch.images.change && !paired) standalone.push(["Perubahan", patch.images.change]);

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-label={`Detail ${patch.image_id}`}>
      <div className="modal">
        <div className="modal-head">
          <div>
            <h2>{patch.image_id}</h2>
            <p className="muted">{patch.province} · {patch.latitude.toFixed(5)}, {patch.longitude.toFixed(5)} · baris {patch.row}, kolom {patch.col}</p>
          </div>
          <button type="button" className="btn icon" onClick={onClose} aria-label="Tutup">×</button>
        </div>
        {paired && (
          <figure className="swipe-figure">
            <div className="swipe-stage">
              <img className="swipe-after" src={assetUrl(patch.images.after)} alt="Sesudah banjir" />
              <img className="swipe-before" src={assetUrl(patch.images.before)} alt="Sebelum banjir" style={{ clipPath: `inset(0 ${100 - swipe}% 0 0)` }} />
              <span className="swipe-tag before">Sebelum</span>
              <span className="swipe-tag after">Sesudah</span>
              <i className="swipe-divider" style={{ left: `${swipe}%` }} />
            </div>
            <figcaption className="swipe-caption">
              <span>Sebelum</span>
              <input type="range" min="0" max="100" value={swipe} onChange={(event) => setSwipe(Number(event.target.value))} aria-label="Geser perbandingan sebelum dan sesudah" />
              <span>Sesudah</span>
            </figcaption>
          </figure>
        )}
        <div className={`modal-grid${standalone.length === 1 ? " single" : ""}`}>
          {standalone.map(([label, src]) => (
            <figure key={label}><img src={assetUrl(src)} alt={`${label} ${patch.image_id}`} /><figcaption>{label}</figcaption></figure>
          ))}
          {!paired && standalone.length === 0 && <p className="empty">Preview citra belum tersedia untuk titik ini.</p>}
        </div>
        <dl className="kv">
          <div><dt>Kelas</dt><dd><span className={`pill ${patch.flood_status}`}>{LABELS[patch.flood_status]}</span></dd></div>
          <div><dt>ΔVV</dt><dd>{patch.darkening_db === null ? "tidak tersedia" : `${patch.darkening_db.toFixed(2)} dB`}</dd></div>
          <div><dt>Ambang air</dt><dd>{patch.water_threshold_db === null ? "tidak tersedia" : `${patch.water_threshold_db.toFixed(1)} dB`}</dd></div>
          <div><dt>Fraksi genangan baru</dt><dd>{patch.new_flood_frac === null ? "tidak tersedia" : `${(patch.new_flood_frac * 100).toFixed(1)}%`}</dd></div>
          <div><dt>Citra optik</dt><dd>{patch.optical_available ? "tersedia" : "tidak tersedia"}</dd></div>
        </dl>
        <p className="disclaimer">Label semi-otomatis, belum diverifikasi lapangan.</p>
      </div>
    </div>
  );
}
