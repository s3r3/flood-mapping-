# SIBanjirSat

Sistem Informasi Pemetaan Banjir Berbasis Citra Sentinel-1.
WebGIS lokal: FastAPI (API + data) + React/TypeScript/Leaflet (UI).

## Landasan Teori dan Teknologi

| Aspek | Pilihan | Peran dan alasan |
|---|---|---|
| Backend | Python 3, FastAPI, Uvicorn | REST API baca data statis; ringan dan cepat untuk WebGIS lokal. |
| Frontend | React 18, TypeScript, Vite | UI peta, filter, swipe, perbandingan wilayah; build statis dilayani FastAPI. |
| Peta | Leaflet + OSM/Esri/CARTO | Tile dasar + overlay raster lokal; basemap online hanya konteks geografis. |
| Styling | CSS biasa | Tanpa framework UI tambahan. |
| Data | CSV manifest, JSON bounds, GeoTIFF/PNG statis | Tidak ada DBMS; API hanya membaca berkas sumber. |
| Olah raster | rasterio + NumPy | Reprojeksi GeoTIFF dan hitung bounds saat build layer. |

**Metode klasifikasi (semi-otomatis).** Citra Sentinel-1 VV direduksi speckle (Lee + median 3×3). Piksel genangan baru jika `VV_sebelum − VV_sesudah > 3 dB` dan `VV_sesudah` di bawah ambang air; pencerahan `< −3 dB` berarti drained. Di Demak, fraksi piksel genangan baru per patch menentukan kelas: `≥ 0,35` flooded, `≥ 0,10` partially_flooded, `< 0,03` non_flooded. Jakarta/Sulawesi memakai label dari pipeline metadata; peta perubahan dihitung dengan aturan ΔVV yang sama. Label belum diverifikasi lapangan.

**API.** RESTful `/api/*` (regions, health, summary, area-summary, layers, patches, compare, analysis/recompute, export CSV/GeoJSON), response JSON, CORS untuk dev Vite. Tidak ada autentikasi/JWT; model CNN di repository tidak dipakai aplikasi ini.

## Menjalankan

```bash
cd ~/Flood-Mapping/sibanjirsat
./run.sh
```

Buka `http://127.0.0.1:8000`.

Mode pengembangan (hot reload):

```bash
cd ~/Flood-Mapping/sibanjirsat
./dev.sh   # UI: http://127.0.0.1:5173
```

## Wilayah dan cakupan data

Pilih wilayah melalui dropdown **Wilayah**:

| Wilayah | Patch dengan citra before/after/change | Layer raster peta |
|---|---:|---|
| Demak–Grobogan–Kudus–Pati | 100 | VV Demak, 15 Mar 2024 |
| Jakarta | 48 | VV 27 Nov dan 9 Des 2025 |
| Sulawesi Selatan | 52 | VV 20 Nov 2025 |

Jakarta dan Sulawesi memakai sampel visual yang tersedia di `dataset_flood_images_2025_jakarta_sulawesi/manifest.csv`, bukan seluruh inventori metadata (masing-masing 1.800 dan 1.650 titik). Raster VV Sulawesi 10 Des 2025 tidak ditampilkan karena extent GeoTIFF-nya tidak cocok dengan koordinat sampel; galeri tetap menampilkan citra patch before/after/change yang tersedia. Aceh tidak dimasukkan karena paket ini belum memiliki seri preview berpasangan yang tervalidasi untuk wilayah tersebut.

## Fitur

- Basemap: Jalan (OSM), Satelit (Esri), dan Gelap (CARTO).
- Layer SAR per wilayah dengan slider transparansi.
- Pilih wilayah: Demak (100 patch), Jakarta (48), Sulawesi Selatan (52).
- Panel **Bandingkan wilayah** menampilkan kelas dan ΔVV rata-rata.
- Titik patch berwarna menurut kelas; klik titik/kartu untuk detail.
- Swipe citra sebelum/sesudah di detail patch; peta perubahan ditampilkan terpisah.
- Filter kelas, cari ID, dan rentang ΔVV.
- URL mempertahankan wilayah dan filter; **Bagikan tampilan** menyalin tautan.
- Ekspor CSV/GeoJSON mengikuti wilayah dan filter aktif.
- Hitung ulang statistik; responsif desktop/mobile.
- Label semi-otomatis ditandai jelas.

> Basemap memerlukan internet. Tanpa internet, peta tetap menampilkan layer SAR lokal.

## Sumber data

- Demak: `satelit/manifest.csv` dan `satelit/color/`.
- Jakarta/Sulawesi: `dataset_flood_images_2025_jakarta_sulawesi/manifest.csv`.
- Layer raster lokal: `backend/assets/layers/` dengan bounds di `backend/layer_bounds.json`.
- API tidak mengubah berkas sumber.

## API

| Endpoint | Fungsi |
|---|---|
| `GET /api/regions` | daftar wilayah + jumlah patch |
| `GET /api/health` | status layanan |
| `GET /api/summary?region=demak` | statistik per wilayah |
| `GET /api/layers?region=demak` | raster + bounds per wilayah |
| `GET /api/patches?region=demak&class=flooded&q=...` | filter dan pagination |
| `GET /api/patches/{image_id}?region=demak` | detail patch |
| `POST /api/analysis/recompute?region=demak` | hitung ulang statistik manifest |
| `GET /api/export?region=demak&format=csv\|geojson` | unduh data wilayah |

## Catatan

Label kelas semi-otomatis; belum diverifikasi lapangan. Basemap online bersifat konteks geografis, bukan bukti banjir.
