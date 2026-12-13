# SIBanjirSat — Pemetaan Banjir Berbasis Citra Sentinel-1

WebGIS untuk menelusuri hasil pemetaan genangan banjir dari citra SAR Sentinel-1
(VV/VH) pada tiga wilayah Indonesia. Dibangun sebagai proyek tugas akhir Teknik
Informatika: pipeline pengolahan citra di Python, penyajian peta di React + Leaflet.

![Dashboard SIBanjirSat](sibanjirsat/screenshot-dashboard.png)

## Isi

- [Fitur](#fitur)
- [Arsitektur](#arsitektur)
- [Cakupan data](#cakupan-data)
- [Menjalankan](#menjalankan)
- [API](#api)
- [Metode klasifikasi](#metode-klasifikasi)
- [Pengujian](#pengujian)
- [Struktur repositori](#struktur-repositori)
- [Pipeline data](#pipeline-data)
- [Batasan](#batasan)
- [Deploy](#deploy)

## Fitur

| Fitur | Keterangan |
|---|---|
| Pilih wilayah | Demak–Grobogan–Kudus–Pati, Jakarta, Sulawesi Selatan |
| Peta + overlay raster | Leaflet, basemap OSM/Esri/CARTO, transparansi dan toggle layer |
| Swipe sebelum/sesudah | Pasangan raster Jakarta (27 Nov vs 9 Des 2025) |
| Filter patch | Kelas (`flooded` / `partially_flooded` / `non_flooded`), cari ID, rentang ΔVV, batas peta |
| Galeri + detail | Thumbnail before/after/change, dialog detail dengan slider pembanding |
| Statistik area | Gambar persegi di peta → hitung patch dan luasan di dalamnya |
| Banding wilayah | Tabel ringkasan tiga wilayah sekaligus |
| Ekspor & cetak | CSV, GeoJSON, ringkasan siap cetak |
| Bagikan tampilan | Seluruh state filter tersimpan di URL |
| Hitung ulang | Statistik dihitung ulang dari `manifest.csv` tanpa mengubah berkas sumber |

Antarmuka responsif sampai lebar 390 px tanpa penggulungan horizontal.

## Arsitektur

| Lapisan | Teknologi | Peran |
|---|---|---|
| Frontend | React 18 + TypeScript + Vite 5 | UI, state filter, peta Leaflet 1.9 |
| Backend | FastAPI + Uvicorn | REST API `/api/*` + penyajian berkas statis |
| Data | CSV, JSON, PNG | `manifest.csv`, `layer_bounds.json`, raster layer |

Tidak ada DBMS, tidak ada autentikasi, tidak ada operasi tulis. Backend hanya
membaca berkas; `POST /api/analysis/recompute` menghitung di memori dan tidak
menyimpan apa pun. Keputusan ini disengaja: dataset statis, satu pengguna, dan
tidak ada data pribadi yang perlu dilindungi.

> Catatan dependensi: FastAPI versi baru memanggil `opentelemetry-api` dengan
> signature yang berubah di 1.46, sehingga setiap request gagal 500. Karena itu
> `requirements.txt` memaku `opentelemetry-api<1.46`. Jangan dihapus tanpa
> menguji ulang endpoint.

## Cakupan data

| Wilayah | Patch | Kelas (tergenang/parsial/non) | Keterangan |
|---|---:|---|---|
| Demak–Grobogan–Kudus–Pati | 100 | 40 / 20 / 40 | ΔVV rata-rata 4,88 dB, ambang air 49,4 dB |
| Jakarta | 48 | — | Dua raster berpasangan (sebelum & sesudah) |
| Sulawesi Selatan | 52 | — | Raster 10 Des 2025 tidak ditampilkan (extent tidak cocok) |

Data mentah Sentinel-1 (10,9 GB) dan hasil olahan (total 56 GB) **tidak
disertakan** di repositori karena melebihi batas GitHub. Yang tersedia adalah
metadata, patch PNG, dan raster layer yang dipakai aplikasi.

## Menjalankan

Prasyarat: Python 3.12+, Node.js 18+.

```bash
cd ~/Flood-Mapping/sibanjirsat

# sekali saja
uv venv ../.venv
uv pip install --python ../.venv/bin/python -r backend/requirements.txt

# produksi lokal: build frontend, lalu sajikan lewat FastAPI
./run.sh            # http://127.0.0.1:8000

# pengembangan: API 8000 + Vite 5173 (hot reload, proxy /api)
./dev.sh            # http://127.0.0.1:5173
```

`run.sh` membangun `frontend/dist` bila belum ada, lalu menjalankan Uvicorn pada
`127.0.0.1:8000`. Backend dan frontend dilayani dari origin yang sama, sehingga
tidak ada masalah CORS pada pemakaian normal.

## API

| Endpoint | Fungsi |
|---|---|
| `GET /api/health` | Status layanan + daftar wilayah |
| `GET /api/regions` | Daftar wilayah dan jumlah patch |
| `GET /api/summary?region=` | Statistik per wilayah (kelas, ΔVV, ambang) |
| `GET /api/area-summary?region=&bounds=` | Statistik subset di dalam kotak peta |
| `GET /api/layers?region=` | Daftar raster + bounds |
| `GET /api/patches?region=&class=&q=&min_dvv=&max_dvv=&bounds=&limit=&offset=` | Daftar patch (paginasi) |
| `GET /api/patches/{image_id}?region=` | Detail satu patch |
| `GET /api/compare` | Ringkasan seluruh wilayah |
| `POST /api/analysis/recompute?region=` | Hitung ulang statistik dari manifest |
| `GET /api/export?region=&format=csv\|geojson` | Unduh data wilayah |

Kesalahan masukan dijawab `400`; paginasi di luar batas dijawab `422`.

## Metode klasifikasi

Label bersifat **semi-otomatis**, bukan hasil verifikasi lapangan:

1. Reduksi speckle: filter Lee + median 3×3.
2. ΔVV = VV<sub>sebelum</sub> − VV<sub>sesudah</sub>.
3. Piksel genangan baru: ΔVV > 3 dB **dan** VV sesudah di bawah ambang air.
   ΔVV < −3 dB ditandai sebagai `drained`.
4. Fraksi piksel genangan per patch menentukan kelas:
   ≥ 0,35 `flooded`, ≥ 0,10 `partially_flooded`, < 0,03 `non_flooded`.

Rujukan implementasi: `scripts/build_bjm_dataset.py`, `scripts/build_dataset.py`,
`scripts/make_before_after.py`. Nilai ambang yang dipakai aplikasi ikut
dikembalikan pada field `classification_method` di respons summary.

## Pengujian

Pengujian black-box terakhir (13 Des 2026): **29 kasus, seluruhnya sesuai
harapan** — 23 kasus lapisan API (status, isi, paginasi, ekspor, validasi 400/422)
dan 6 kasus antarmuka (muat awal, ganti wilayah, filter, dialog detail, unduh
CSV, responsif 390 px). Tidak ada kegagalan fungsional.

Laporan lengkap Bab 4 dibangun ulang dengan:

```bash
python scripts/build_bab4_docx.py
```

Berkas `.docx` hasil generate tidak di-commit (lihat `.gitignore`) karena dapat
dibangun ulang dari sumber di repositori.

## Struktur repositori

```
Flood-Mapping/
├── sibanjirsat/            # aplikasi WebGIS
│   ├── backend/app.py      # API FastAPI + static files
│   ├── frontend/           # React + TypeScript + Leaflet
│   ├── run.sh, dev.sh
│   └── screenshot-*.png    # tangkapan layar aplikasi berjalan
├── scripts/                # pipeline data + pembangun laporan
├── data/metadata/          # acquisitions, patch_manifest, metadata, split
├── reports/
│   ├── figures/perancangan # use case, activity, sequence, class, ERD
│   ├── presentasi/         # QGIS2Web + halaman presentasi
│   └── tabel/              # tabel hasil dalam CSV/Markdown
├── satelit/                # manifest + patch PNG (Demak)
├── dataset_flood_images_2025_jakarta_sulawesi/
└── models/                 # model CNN eksperimen (tidak dipakai aplikasi)
```

## Pipeline data

```bash
cd ~/Flood-Mapping && source .venv/bin/activate

python scripts/search_sentinel1.py --regions all          # katalog
python scripts/download_sentinel1.py --max N              # butuh .env CDSE
python scripts/preprocess_sentinel1.py                    # DN^2 -> dB, WGS84
python scripts/make_patches.py --stride 512               # 256x256
python scripts/build_dataset.py                           # label awal
python scripts/make_split.py                              # split bebas kebocoran
```

Status akuisisi: 6 scene Sentinel-1 IW GRDH (Jakarta ×2, Aceh ×2, Sulawesi ×2),
12 band terproses, 20.856 patch 256×256, 5.067 label awal, 200 patch split
berimbang dengan event-holdout.

QGIS:

```bash
flatpak run org.qgis.qgis reports/jakarta_flood.qgs
```

## Batasan

- **Label belum diverifikasi.** `verification_status = "unverified"`; wajib
  ditinjau manual di QGIS sebelum dipublikasikan. Piksel gelap bukan selalu air
  (bayangan terrain, air permanen, permukaan urban, vegetasi).
- **Backscatter relatif.** Nilai dB berasal dari 10·log₁₀ DN², bukan sigma0
  terkalibrasi; scene belum terkoreksi terrain atau terkoregistrasi. Untuk
  analisis kuantitatif, jalankan Calibration + Terrain Correction di ESA SNAP.
- **Tanpa autentikasi dan tanpa basis data.** Risiko SQL injection tidak
  berlaku karena tidak ada DB maupun operasi tulis.
- Basemap online hanya konteks geografis, bukan bukti banjir.
- Model CNN di `models/` adalah eksperimen terpisah dan tidak dipanggil aplikasi.

## Deploy

Aplikasi ini dirancang berjalan lokal. Bila frontend dipisah dari backend:

```bash
# frontend
VITE_API_BASE=https://api.example.com npm run build

# backend
SIBANJIRSAT_ALLOWED_ORIGINS=https://app.example.com uvicorn app:app --host 0.0.0.0
```

Tanpa `VITE_API_BASE`, frontend memakai URL relatif `/api/*` dan menampilkan
pesan kesalahan eksplisit bila API tidak terjangkau. Backend juga harus
menyajikan ±108 MB raster dan patch, jadi platform statis murni tidak cukup.