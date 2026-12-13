import type { FloodClass, MapLayer, Patch, PatchPage, Region, Summary } from "./types";

/**
 * Vercel menyajikan frontend sebagai berkas statis, sehingga URL relatif
 * "/api/..." akan menuju domain Vercel dan menghasilkan 404. Isi VITE_API_BASE
 * dengan origin backend saat build:
 *
 *   VITE_API_BASE=https://api.contoh.com npm run build
 *
 * Biarkan kosong untuk `run.sh` lokal, di mana API satu origin.
 */
const API_BASE = (import.meta.env.VITE_API_BASE ?? "").replace(/\/+$/, "");

function apiUrl(path: string): string {
  return `${API_BASE}${path}`;
}

/** Tambahkan origin backend ke path aset relatif (gambar patch, layer raster). */
export function assetUrl(url: string | null | undefined): string | undefined {
  if (!url) return undefined;
  return /^https?:\/\//.test(url) ? url : apiUrl(url);
}

async function getJson<T>(path: string): Promise<T> {
  const response = await fetch(apiUrl(path));
  if (!response.ok) throw new Error(`${response.status} ${response.statusText} — ${apiUrl(path)}`);
  return response.json() as Promise<T>;
}

export function fetchRegions(): Promise<Region[]> {
  return getJson<Region[]>("/api/regions");
}

export function fetchSummary(region: string): Promise<Summary> {
  return getJson<Summary>(`/api/summary?region=${encodeURIComponent(region)}`);
}

export function fetchLayers(region: string): Promise<MapLayer[]> {
  return getJson<MapLayer[]>(`/api/layers?region=${encodeURIComponent(region)}`);
}

export interface PatchQuery {
  region: string;
  className?: FloodClass | "all";
  q?: string;
  minDvv?: number | null;
  maxDvv?: number | null;
  bounds?: [number, number, number, number] | null;
  limit?: number;
  offset?: number;
}

export function fetchPatches(query: PatchQuery): Promise<PatchPage> {
  const params = new URLSearchParams({ region: query.region });
  if (query.className && query.className !== "all") params.set("class", query.className);
  if (query.q?.trim()) params.set("q", query.q.trim());
  if (query.minDvv !== null && query.minDvv !== undefined) params.set("min_dvv", String(query.minDvv));
  if (query.maxDvv !== null && query.maxDvv !== undefined) params.set("max_dvv", String(query.maxDvv));
  if (query.bounds) params.set("bounds", query.bounds.join(","));
  params.set("limit", String(query.limit ?? 100));
  params.set("offset", String(query.offset ?? 0));
  return getJson<PatchPage>(`/api/patches?${params.toString()}`);
}

export function fetchAreaSummary(query: PatchQuery & { bounds: [number, number, number, number] }): Promise<Summary> {
  const params = new URLSearchParams({ region: query.region, bounds: query.bounds.join(",") });
  if (query.className && query.className !== "all") params.set("class", query.className);
  if (query.q?.trim()) params.set("q", query.q.trim());
  if (query.minDvv !== null && query.minDvv !== undefined) params.set("min_dvv", String(query.minDvv));
  if (query.maxDvv !== null && query.maxDvv !== undefined) params.set("max_dvv", String(query.maxDvv));
  return getJson<Summary>(`/api/area-summary?${params.toString()}`);
}

export function fetchPatch(imageId: string, region: string): Promise<Patch> {
  return getJson<Patch>(`/api/patches/${encodeURIComponent(imageId)}?region=${encodeURIComponent(region)}`);
}

export function recompute(region: string): Promise<Summary & { mode: string; note: string }> {
  return fetch(apiUrl(`/api/analysis/recompute?region=${encodeURIComponent(region)}`), { method: "POST" }).then((response) => {
    if (!response.ok) throw new Error("Gagal menghitung ulang");
    return response.json();
  });
}
export function fetchComparison(): Promise<Summary[]> {
  return getJson<Summary[]>("/api/compare");
}

export function exportUrl(format: "csv" | "geojson", region: string, filters?: {
  className?: FloodClass | "all"; q?: string; minDvv?: string; maxDvv?: string;
  bounds?: [number, number, number, number] | null;
}): string {
  const params = new URLSearchParams({ format, region });
  if (filters?.className && filters.className !== "all") params.set("class", filters.className);
  if (filters?.q?.trim()) params.set("q", filters.q.trim());
  if (filters?.minDvv) params.set("min_dvv", filters.minDvv);
  if (filters?.maxDvv) params.set("max_dvv", filters.maxDvv);
  if (filters?.bounds) params.set("bounds", filters.bounds.join(","));
  return apiUrl(`/api/export?${params.toString()}`);
}
