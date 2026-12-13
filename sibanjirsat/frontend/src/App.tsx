import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  exportUrl, fetchAreaSummary, fetchComparison, fetchLayers, fetchPatches, fetchRegions, fetchSummary, recompute,
} from "./api";
import ComparisonPanel from "./components/ComparisonPanel";
import LayerControls from "./components/LayerControls";
import MapView from "./components/MapView";
import PatchDetail from "./components/PatchDetail";
import PatchGallery from "./components/PatchGallery";
import StatsPanel from "./components/StatsPanel";
import type { AreaBounds, FloodClass, MapLayer, Patch, Region, Summary } from "./types";

const PAGE = 50;
const validClasses: Record<string, true> = {
  flooded: true,
  partially_flooded: true,
  non_flooded: true,
};
const initialParams = new URLSearchParams(window.location.search);
const initialClass = initialParams.get("class");
const initialBoundsValues = (initialParams.get("bounds") || "").split(",").map(Number);
const initialBounds: AreaBounds | null = initialBoundsValues.length === 4 && initialBoundsValues.every(Number.isFinite)
  ? [initialBoundsValues[0], initialBoundsValues[1], initialBoundsValues[2], initialBoundsValues[3]]
  : null;

export default function App() {
  const [regions, setRegions] = useState<Region[]>([]);
  const [region, setRegion] = useState(initialParams.get("region") || "demak");
  const [summary, setSummary] = useState<Summary | null>(null);
  const [comparison, setComparison] = useState<Summary[]>([]);
  const [layers, setLayers] = useState<MapLayer[]>([]);
  const [patches, setPatches] = useState<Patch[]>([]);
  const [total, setTotal] = useState(0);
  const [areaResult, setAreaResult] = useState<Summary | null>(null);
  const [activeLayers, setActiveLayers] = useState<Record<string, boolean>>({});
  const [layerOpacity, setLayerOpacity] = useState<Record<string, number>>({});
  const [activeClass, setActiveClass] = useState<FloodClass | "all">(
    initialClass && Object.prototype.hasOwnProperty.call(validClasses, initialClass)
      ? initialClass as FloodClass : "all",
  );
  const [query, setQuery] = useState(initialParams.get("q") || "");
  const [minDvv, setMinDvv] = useState(initialParams.get("min_dvv") || "");
  const [maxDvv, setMaxDvv] = useState(initialParams.get("max_dvv") || "");
  const [areaBounds, setAreaBounds] = useState<AreaBounds | null>(initialBounds);
  const [drawMode, setDrawMode] = useState(false);
  const [timeBlend, setTimeBlend] = useState(50);
  const [selected, setSelected] = useState<Patch | null>(null);
  const [loading, setLoading] = useState(true);
  const [notice, setNotice] = useState("");
  const previousRegion = useRef(region);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([fetchRegions(), fetchComparison()])
      .then(([available, stats]) => {
        setRegions(available);
        setComparison(stats);
        if (!available.some((item) => item.id === region)) setRegion(available[0]?.id ?? "demak");
      })
      .catch((err) => setError(String(err)));
  }, []);

  useEffect(() => {
    const params = new URLSearchParams();
    params.set("region", region);
    if (activeClass !== "all") params.set("class", activeClass);
    if (query.trim()) params.set("q", query.trim());
    if (minDvv) params.set("min_dvv", minDvv);
    if (maxDvv) params.set("max_dvv", maxDvv);
    if (areaBounds) params.set("bounds", areaBounds.join(","));
    window.history.replaceState(null, "", `${window.location.pathname}?${params.toString()}`);
  }, [region, activeClass, query, minDvv, maxDvv, areaBounds]);

  const loadPatches = useCallback(async (offset: number, append: boolean) => {
    setLoading(true);
    setError("");
    try {
      const queryFilters = {
        region,
        className: activeClass,
        q: query,
        minDvv: minDvv === "" ? null : Number(minDvv),
        maxDvv: maxDvv === "" ? null : Number(maxDvv),
        bounds: areaBounds,
        limit: areaBounds ? 500 : PAGE,
        offset,
      };
      const [page, area] = await Promise.all([
        fetchPatches(queryFilters),
        areaBounds ? fetchAreaSummary({ ...queryFilters, bounds: areaBounds }) : Promise.resolve(null),
      ]);
      setTotal(page.total);
      setPatches((current) => (append ? [...current, ...page.items] : page.items));
      if (!append) setAreaResult(area);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal memuat titik");
    } finally {
      setLoading(false);
    }
  }, [region, activeClass, query, minDvv, maxDvv, areaBounds]);

  useEffect(() => {
    let cancelled = false;
    const changedRegion = previousRegion.current !== region;
    previousRegion.current = region;
    setSummary(null);
    setSelected(null);
    setPatches([]);
    if (changedRegion) {
      setAreaBounds(null);
      setAreaResult(null);
    }
    setTimeBlend(50);
    Promise.all([fetchSummary(region), fetchLayers(region)])
      .then(([nextSummary, nextLayers]) => {
        if (cancelled) return;
        setSummary(nextSummary);
        setLayers(nextLayers);
        setActiveLayers(Object.fromEntries(nextLayers.map((layer, index) => [layer.id, index === 0])));
        setLayerOpacity(Object.fromEntries(nextLayers.map((layer) => [layer.id, layer.opacity])));
      })
      .catch((err) => { if (!cancelled) setError(String(err)); });
    return () => { cancelled = true; };
  }, [region]);

  useEffect(() => {
    const timer = window.setTimeout(() => { void loadPatches(0, false); }, 180);
    return () => window.clearTimeout(timer);
  }, [loadPatches]);

  const changeRegion = (next: string) => {
    setRegion(next);
    setActiveClass("all");
    setQuery("");
    setMinDvv("");
    setMaxDvv("");
    setAreaBounds(null);
    setAreaResult(null);
    setNotice("");
  };

  const toggleLayer = (id: string) => setActiveLayers((current) => ({ ...current, [id]: !current[id] }));
  const changeOpacity = (id: string, value: number) => setLayerOpacity((current) => ({ ...current, [id]: value }));

  const handleAreaSelected = useCallback((bounds: AreaBounds | null) => {
    setAreaBounds(bounds);
    setDrawMode(false);
    setNotice(bounds ? "Area dipilih; peta, galeri, dan statistik dibatasi ke area tersebut." : "Area terlalu kecil. Gambar ulang area pada peta.");
  }, []);

  const clearArea = () => {
    setAreaBounds(null);
    setAreaResult(null);
    setNotice("Filter area dihapus.");
  };

  const hasTimePair = layers.some((layer) => layer.id.endsWith("-before"))
    && layers.some((layer) => layer.id.endsWith("-after"));

  useEffect(() => {
    if (!hasTimePair) return;
    const before = layers.find((layer) => layer.id.endsWith("-before"));
    const after = layers.find((layer) => layer.id.endsWith("-after"));
    if (!before || !after) return;
    const maxOpacity = Math.max(before.opacity, after.opacity, 0.5);
    setActiveLayers((current) => ({ ...current, [before.id]: true, [after.id]: true }));
    setLayerOpacity((current) => ({
      ...current,
      [before.id]: maxOpacity * (1 - timeBlend / 100),
      [after.id]: maxOpacity * (timeBlend / 100),
    }));
  }, [hasTimePair, layers, timeBlend]);

  const areaSummary = areaResult ? {
    total: areaResult.total,
    counts: areaResult.classes,
    meanDvv: areaResult.mean_darkening_db_overall ?? null,
  } : null;

  const downloadExport = async (format: "csv" | "geojson") => {
    setError("");
    try {
      const url = exportUrl(format, region, { className: activeClass, q: query, minDvv, maxDvv, bounds: areaBounds });
      const response = await fetch(url);
      if (!response.ok) throw new Error(`Ekspor gagal: ${response.status}`);
      const blob = await response.blob();
      const objectUrl = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = objectUrl;
      anchor.download = `sibanjirsat-${region}-filter.${format}`;
      anchor.click();
      URL.revokeObjectURL(objectUrl);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Ekspor gagal");
    }
  };

  const shareCurrentView = async () => {
    setNotice("");
    try {
      await navigator.clipboard.writeText(window.location.href);
      setNotice("Tautan tampilan dengan wilayah, filter, dan area aktif sudah disalin.");
    } catch {
      setNotice(`Salin tautan ini: ${window.location.href}`);
    }
  };

  const runRecompute = async () => {
    setNotice("");
    setError("");
    try {
      const result = await recompute(region);
      setSummary(result);
      setNotice(`Statistik ${result.dataset} dihitung ulang: ${result.total} patch.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Gagal menghitung ulang");
    }
  };

  const stats = useMemo(() => summary ? [
    { label: "Patch tersedia", value: String(areaSummary?.total ?? summary.total) },
    { label: "Tergenang", value: String(areaSummary?.counts.flooded ?? summary.classes.flooded) },
    { label: "Parsial", value: String(areaSummary?.counts.partially_flooded ?? summary.classes.partially_flooded) },
    { label: "Non-tergenang", value: String(areaSummary?.counts.non_flooded ?? summary.classes.non_flooded) },
  ] : null, [summary, areaSummary]);

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand"><span className="logo" aria-hidden="true">S</span><div><h1>SIBanjirSat</h1><p>Sistem Informasi Pemetaan Banjir Berbasis Citra Sentinel-1</p></div></div>
        <div className="actions">
          <button type="button" className="btn ghost" onClick={() => window.print()}>Cetak ringkasan</button>
          <button type="button" className="btn ghost" onClick={shareCurrentView}>Bagikan tampilan</button>
          <button type="button" className="btn" onClick={runRecompute}>Hitung ulang</button>
          <button type="button" className="btn" onClick={() => void downloadExport("csv")}>Ekspor CSV</button>
          <button type="button" className="btn" onClick={() => void downloadExport("geojson")}>Ekspor GeoJSON</button>
        </div>
      </header>

      {stats && <section className="stat-strip" aria-label="Ringkasan angka">{stats.map((item) => <div key={item.label}><strong>{item.value}</strong><span>{item.label}</span></div>)}</section>}
      {notice && <p className="notice" role="status">{notice}</p>}
      {error && <p className="error" role="alert">{error}</p>}

      <main className="layout">
        <aside className="sidebar">
          <label className="panel field region-field"><span>Pilih wilayah</span><select value={region} onChange={(event) => changeRegion(event.target.value)} aria-label="Pilih wilayah">{regions.map((item) => <option key={item.id} value={item.id}>{item.label} · {item.total.toLocaleString("id-ID")}</option>)}</select></label>
          <StatsPanel summary={summary} activeClass={activeClass} onClassChange={setActiveClass} />
          <ComparisonPanel items={comparison} active={region} />
          <LayerControls layers={layers} active={activeLayers} opacity={layerOpacity} onToggle={toggleLayer} onOpacity={changeOpacity} />
          <section className="panel">
            <div className="panel-head"><h2>Filter titik</h2></div>
            <label className="field"><span>Cari ID</span><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="contoh: dmk_06912_14208" /></label>
            <div className="field-row"><label className="field"><span>ΔVV min (dB)</span><input type="number" step="0.1" value={minDvv} onChange={(event) => setMinDvv(event.target.value)} disabled={!summary?.metric_rows} /></label><label className="field"><span>ΔVV max (dB)</span><input type="number" step="0.1" value={maxDvv} onChange={(event) => setMaxDvv(event.target.value)} disabled={!summary?.metric_rows} /></label></div>
            {!summary?.metric_rows && <p className="muted">ΔVV belum tersedia untuk wilayah ini.</p>}
            <button type="button" className="btn ghost" onClick={() => { setQuery(""); setMinDvv(""); setMaxDvv(""); setActiveClass("all"); }}>Reset filter</button>
          </section>
          {areaSummary && <section className="panel area-summary"><div className="panel-head"><h2>Statistik area</h2><button type="button" className="text-button" onClick={clearArea}>Hapus</button></div><p>{areaSummary.total} titik sesuai filter area</p><p>Tergenang {areaSummary.counts.flooded} · Parsial {areaSummary.counts.partially_flooded} · Non-tergenang {areaSummary.counts.non_flooded}</p><p>ΔVV rata-rata: {areaSummary.meanDvv === null ? "tidak tersedia" : `${areaSummary.meanDvv.toFixed(2)} dB`}</p></section>}
        </aside>

        <section className="map-wrap">
          <div className="map-tools">
            <button type="button" className={drawMode ? "btn active" : "btn ghost"} onClick={() => setDrawMode((value) => !value)}>{drawMode ? "Gambar area: aktif" : "Pilih area"}</button>
            {hasTimePair && <div className="time-control"><label htmlFor="time-blend">Waktu pasangan raster</label><span>Sebelum</span><input id="time-blend" aria-label="Geser tanggal sebelum ke sesudah" type="range" min="0" max="100" value={timeBlend} onChange={(event) => setTimeBlend(Number(event.target.value))} /><span>Sesudah</span><output htmlFor="time-blend">{timeBlend === 0 ? "Sebelum" : timeBlend === 100 ? "Sesudah" : "Campuran"}</output></div>}
            {!hasTimePair && <span className="muted">Raster berpasangan tidak tersedia untuk wilayah ini; tampilan sebelum/sesudah hanya tersedia pada patch Sulawesi.</span>}
          </div>
          {drawMode && <p className="draw-hint" role="status">Tarik persegi pada peta untuk menghitung patch di area pilihan.</p>}
          <MapView layers={layers} activeLayers={activeLayers} layerOpacity={layerOpacity} patches={patches} selected={selected} center={regions.find((item) => item.id === region)?.center ?? [-7.05, 110.4]} drawMode={drawMode} areaBounds={areaBounds} onAreaSelected={handleAreaSelected} onSelect={setSelected} />
          <div className="map-legend"><span><i style={{ background: "#d64545" }} /> Tergenang</span><span><i style={{ background: "#d98a2b" }} /> Parsial</span><span><i style={{ background: "#2f8f5b" }} /> Non-tergenang</span></div>
        </section>

        <section className="content"><PatchGallery patches={patches} total={total} loading={loading} selected={selected} onSelect={setSelected} onLoadMore={() => void loadPatches(patches.length, true)} /></section>
      </main>

      <section className="print-report">
        <h1>Ringkasan SIBanjirSat</h1>
        <p>Wilayah: {summary?.dataset ?? region}. Dicetak: {new Intl.DateTimeFormat("id-ID", { dateStyle: "long", timeStyle: "short" }).format(new Date())}.</p>
        <h2>Ringkasan sampel</h2>
        <table><thead><tr><th>Metrik</th><th>Nilai</th></tr></thead><tbody>
          <tr><td>Jumlah patch</td><td>{areaSummary?.total ?? summary?.total ?? "Data belum tersedia"}</td></tr>
          <tr><td>Tergenang</td><td>{areaSummary?.counts.flooded ?? summary?.classes.flooded ?? "Tidak tersedia"}</td></tr>
          <tr><td>Parsial</td><td>{areaSummary?.counts.partially_flooded ?? summary?.classes.partially_flooded ?? "Tidak tersedia"}</td></tr>
          <tr><td>Non-tergenang</td><td>{areaSummary?.counts.non_flooded ?? summary?.classes.non_flooded ?? "Tidak tersedia"}</td></tr>
          <tr><td>ΔVV rata-rata area</td><td>{areaSummary?.meanDvv == null ? "Tidak tersedia" : `${areaSummary.meanDvv.toFixed(2)} dB`}</td></tr>
          <tr><td>ΔVV rata-rata tergenang</td><td>{summary?.mean_darkening_db.flooded == null ? "Tidak tersedia" : `${summary.mean_darkening_db.flooded.toFixed(2)} dB`}</td></tr>
        </tbody></table>
        <h2>Metode dan batasan</h2>
        <p>Data yang ditampilkan berasal dari citra Sentinel-1 GRDH VV dan dataset patch yang tersedia. Label bersifat semi-otomatis dan belum diverifikasi lapangan. Peta ini menyajikan layer dan titik sampel dua dimensi, bukan model elevasi, kedalaman genangan, atau visualisasi 3D.</p>
        <p>Statistik area mengikuti batas persegi dan filter aktif saat laporan dicetak. Tanpa area pilihan, statistik kelas memakai seluruh wilayah.</p>
      </section>
      <footer className="footer"><span>Sumber: Sentinel-1 GRDH VV; wilayah mengikuti pilihan.</span><span>Label semi-otomatis; belum diverifikasi lapangan.</span></footer>
      <PatchDetail patch={selected} onClose={() => setSelected(null)} />
    </div>
  );
}
