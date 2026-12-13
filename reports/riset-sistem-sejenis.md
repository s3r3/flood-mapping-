# Riset aplikasi/sistem sejenis & isian Bab I–II

Topik: sistem/aplikasi web pemetaan banjir berbasis citra satelit Sentinel-1.
Status research: penalaran didasarkan pada sumber yang dibaca langsung; entri yang hanya berasal dari cuplikan pencarian ditandai `(cuplikan)`.

## A. Daftar platform / aplikasi / penelitian sejenis

| # | Nama sistem / peneliti | Fitur utama | Celah / keterbatasan | Sumber |
|---|---|---|---|---|
| 1 | Global Flood Mapper v2 (2026) | Web/GEE; pilih area & tanggal; bandingkan citra sebelum/saat banjir; atur ambang Z VV/VH, masker slope/elevasi; estimasi kedalaman; ekspor GeoTIFF/shapefile/PNG; analisis dampak land cover & populasi; URL parameter-encoded | Terbatas kuota komputasi GEE; ekspor resolusi 10 m hanya ~207 km²; deteksi lemah di area urban/vegetasi; butuh browser & akun GEE untuk resolusi penuh | https://link.springer.com/article/10.1007/s11069-026-08511-0 · https://github.com/PratyushTripathy/global_flood_mapper |
| 2 | Global Flood Mapper v1 (2022) | Portal browser; deteksi anomali z-score VV/VH; gabungkan ascending/descending; masker slope & elevasi | Berhenti di peta extent; tanpa kedalaman, ekspor GeoTIFF on-demand, analisis dampak, atau tautan reproducibility | https://link.springer.com/article/10.1007/s11069-022-05428-2 |
| 3 | Copernicus GFM / GloFAS (2021–) | Monitoring global near real-time; 3 algoritma (HASARD, DLR, TUW) + consensus; 11 produk: flood extent, water extent, reference water mask, exclusion mask, uncertainty, advisory flags, metadata, footprint, schedule, affected population, land cover | Fully automatic dengan parameter tetap; ~20% event tidak terdeteksi; paling cocok untuk banjir besar; pengguna tidak bisa mengatur ambang | https://global-flood.emergency.copernicus.eu/technical-information/glofas-gfm · https://link.springer.com/article/10.1007/s11069-026-08511-0 |
| 4 | NASA OPERA DSWx-S1 | Produk global dynamic surface water extent dari Sentinel-1; tersedia sebagai layanan ArcGIS ImageServer | Threshold diturunkan dari scene (mengasumsikan cukup air); tidak semua akuisisi S1 diproses; bukan mapper interaktif | https://www.earthdata.nasa.gov/data/catalog/pocloud-opera-l3-dswx-s1-v1-1.0 · https://link.springer.com/article/10.1007/s11069-026-08511-0 |
| 5 | MultiRS Mapper (2024) | Aplikasi GEE multimodal; pengguna menentukan area & tanggal; quantile-based postprocessing | Tanpa analisis dampak; tidak mendukung unduh peta skala besar; kesulitan membedakan air banjir dari permukaan backscatter rendah | https://link.springer.com/article/10.1007/s11069-026-08511-0 |
| 6 | inaRISK (BNPB) | Platform resmi nasional; 38 provinsi, 514 kabupaten/kota, 7 jenis bahaya; WebGIS risiko; data dari instansi pemerintah | Fokus risiko agregat nasional, bukan deteksi banjir Sentinel-1 cepat; tanpa kontrol parameter deteksi; bukan open source | https://inarisk.bnpb.go.id/v4/about |
| 7 | PetaBencana.id | Peta bencana real-time; “Kirim Laporan”; Leaflet + OpenStreetMap; API publik | Berbasis laporan masyarakat/media sosial, bukan pemrosesan SAR; akurasi bergantung laporan; bukan klasifikasi otomatis | https://petabencana.id/ |
| 8 | SIG Banjir Jakarta Berbasis Web (Maulid, Aziz & Kurniawan, 2025) | Flask + Leaflet + QGIS; web scraping data banjir; polygon RW rawan banjir; bot Telegram tinggi muka air | Bergantung data ekstern/hasil scraping; tidak memproses citra Sentinel-1; tidak ada validasi akurasi deteksi | https://ejournal.ids.ac.id/index.php/sentinel/article/download/59/54 |
| 9 | Otsu Thresholding Sentinel-1, Surakarta (Handoyo et al., 2025) | Deteksi banjir dengan Otsu; recall 78,16% (68 dari 87 kejadian) terhadap data lapangan | Banjir kecil/intensitas rendah terlewat; masih berupa eksperimen, bukan aplikasi web; disarankan multitemporal + ML | https://jurnal.syntaxliterate.co.id/index.php/syntax-literate/article/view/58500 |
| 10 | WebGIS Leaflet + OSM, Jember (Aini et al., 2024) | Pemetaan kawasan rawan bencana & jalur evakuasi dengan Leaflet/OSM `(cuplikan)` | Peta deskriptif; tanpa deteksi satelit otomatis | https://prosiding.pnj.ac.id/index.php/sniv/article/view/2245 |
| 11 | SIG Pemetaan Banjir Jawa Tengah 2019–2021 (Subhan et al., 2025) | Pemetaan sebaran banjir dengan SIG `(cuplikan)` | Fokus pada peta historis; tanpa pipeline deteksi citra | https://journal.aptii.or.id/index.php/Router/article/view/718 |
| 12 | Integrasi Penginderaan Jauh & ML pada WebGIS (Andewi et al., 2025) | Menggabungkan remote sensing + machine learning dalam WebGIS `(cuplikan)` | Tidak dapat diakses penuh (403); klaim detail tidak dipakai dalam analisis | https://ejournal.undiksha.ac.id/index.php/JPTK/article/view/87455 |
| 13 | Sentinel Hub EO Browser | Browse/compare citra resolusi penuh; custom script JS; time-lapse; statistik & histogram; unduh PNG/JPG/TIFF; 3D; Pin Story Builder | Bukan aplikasi deteksi banjir khusus; tidak ada klasifikasi otomatis bawaan; beberapa fitur butuh login/trial | https://www.sentinel-hub.com/explore/eobrowser/ |
| 14 | UNOSAT Product Portal | Peta dampak banjir turunan satelit; live web map; kanal UN ASIGN, GDACS, HDX, ReliefWeb | Produk prototype/event-driven; pengguna tidak mengatur parameter deteksi; pipeline tidak open | https://unosat.org/products/ |
| 15 | QGIS + qgis2web | Ekspor project QGIS menjadi peta Leaflet/OpenLayers; offline; tanpa server-side | Alur manual; tanpa pipeline pemrosesan otomatis; butuh keahlian GIS | https://plugins.qgis.org/plugins/qgis2web/ · https://github.com/qgis2web/qgis2web |
| 16 | InaSAFE | Plugin/open-source untuk analisis dampak bahaya (banjir, gempa, tsunami) disebut dalam literatur Jakarta | Berorientasi desktop/QGIS; bukan web real-time; tidak melakukan deteksi banjir dari SAR | https://ejournal.ids.ac.id/index.php/sentinel/article/download/59/54 |

## B. Tabel perbandingan untuk Bab II.2.1 (5 sistem)

| Nama sistem / peneliti | Fitur utama | Kekurangan / celah | Inovasi proyek ini |
|---|---|---|---|
| Global Flood Mapper v2 (2026) | AOI & tanggal bebas, threshold dapat diatur, ekspor GeoTIFF, estimasi kedalaman, dampak populasi/land cover | Terikat GEE & kuota; resolusi tinggi terbatas; deteksi urban/vegetasi lemah | Pipeline lokal berbasis Python + dataset patch 256×256; tanpa kuota cloud; ambang dapat dikalibrasi per wilayah |
| Copernicus GFM (2021–) | Global near real-time, 3 algoritma + consensus, 11 produk, uncertainty & affected population | Parameter tetap, ±20% event terlewat, cocok untuk banjir besar | Fokus pada event lokal (Demak/Jakarta/Sulsel) dengan kontrol penuh atas ambang ΔVV dan filter speckle |
| PetaBencana.id | Laporan real-time, Leaflet/OSM, API publik | Bukan satelit; bergantung laporan manusia | Menggunakan Sentinel-1 VV dB + change detection sebagai bukti spasial, bukan hanya laporan |
| SIG Banjir Jakarta (Maulid et al., 2025) | Flask + Leaflet, polygon RW, web scraping, bot Telegram | Tanpa pemrosesan SAR; validasi deteksi tidak ada | Mengganti scraping dengan pipeline SAR dan menyertakan metrik validasi (ΔVV per kelas, 100 patch) |
| Otsu Sentinel-1 Surakarta (Handoyo et al., 2025) | Deteksi banjir Otsu, recall 78,16% terhadap 87 kejadian | Eksperimen lokal, banjir kecil terlewat, bukan web app | Mengintegrasikan pendekatan serupa ke dalam WebGIS interaktif + menyimpan hasil sebagai dataset berlabel |

Posisi proyek: **jembatan antara pipeline-deteksi (GFM/Otsu) dan penyajian WebGIS (Maulid/PetaBencana)**, dengan tambahan dataset patch 256×256 dan validasi lintas lokasi.

## C. Rekomendasi stack teknologi (Bab II.2.2)

1. **Backend / Pemrosesan — Python 3.12 + FastAPI.** Peran: pipeline rasterio/numpy/pandas (filter Lee, log-ratio VV dB, thresholding) dan REST API. Alasan: bahasa yang sudah dipakai project; FastAPI ringan, async, cocok untuk API geospasial. Alternatif lebih ringan untuk tugas: Flask (dipakai Maulid et al., 2025). Sumber: https://talks.osgeo.org/foss4g-europe-2024/talk/GKFH33/ , https://ejournal.ids.ac.id/index.php/sentinel/article/download/59/54
2. **Frontend — React + Leaflet atau MapLibre GL JS + Tailwind CSS.** Peran: peta interaktif, layer before/after/change, marker patch, legenda, filter. Alasan: Leaflet sudah dipakai dua sistem sejenis; MapLibre modern dan open-source. Sumber: https://talks.osgeo.org/foss4g-europe-2024/talk/GKFH33/ , https://petabencana.id/
3. **Basis data — PostgreSQL + PostGIS.** Peran: menyimpan metadata patch, geometri titik/poligon, indeks spasial. Alasan: standar stack GIS web modern. Untuk MVP lokal/offline, GeoJSON + CSV sudah memadai (digunakan pada ekspor qgis2web saat ini); PostGIS menjadi jalur naik saat multi-user. Sumber: https://talks.osgeo.org/foss4g-europe-2024/talk/GKFH33/
4. **Algoritma / API — Lee speckle filter, log-ratio backscatter VV dB, Otsu/threshold ≈49,4 dB, label 3 kelas; REST/JSON.** Alasan: sesuai literatur Otsu dan praktik CD-SAR; ambang dapat dikalibrasi. Sumber: https://jurnal.syntaxliterate.co.id/index.php/syntax-literate/article/view/58500 , https://link.springer.com/article/10.1007/s11069-024-06629-7
5. **Deployment — Docker; lokal `file://` untuk MVP, opsional Vercel/Render.** Alasan: container memudahkan reproduksi lingkungan. Sumber: https://talks.osgeo.org/foss4g-europe-2024/talk/GKFH33/
6. **Autentikasi (opsional) — JWT + RBAC** hanya jika sistem melibatkan Admin/Operator/Pengguna; tidak diwajibkan untuk MVP satu pengguna.

## D. Isian Bab I (siap pakai, disesuaikan dengan project ini)

### 1.2 Rumusan Masalah
1. Bagaimana merancang dan membangun sistem WebGIS **SIBanjirSat** untuk mengolah citra Sentinel-1 VV dB menjadi peta sebaran genangan banjir secara semi-otomatis?
2. Bagaimana mengimplementasikan pipeline filter speckle Lee, log-ratio backscatter sebelum/sesudah, dan penentuan ambang agar 100 patch 256×256 px dapat dilabeli menjadi tiga kelas (tergenang, parsial, non-tergenang) secara konsisten?
3. Bagaimana tingkat kelayakan fungsional dan penerimaan pengguna terhadap sistem melalui pengujian 100 patch, analisis ΔVV per kelas, serta uji tampilan peta interaktif?

### 1.3 Batasan Masalah
1. **Platform & target pengguna:** aplikasi web responsif; mode lokal tanpa hosting tersedia sebagai MVP. Peran: Operator/Peneliti dan Pengguna Umum; RBAC ditambahkan hanya jika diperlukan akun.
2. **Modul utama:** ingestion Sentinel-1 GRDH VV/VH, preprocessing & filter speckle, change detection log-ratio + thresholding, pelabelan 100 patch, penampil peta interaktif (layer sebelum/sesudah/perubahan, marker patch, legenda), ekspor PNG/GeoTIFF/CSV, dan ringkasan statistik.
3. **Batasan teknis:** tidak real-time; tidak estimasi kedalaman banjir; tidak verifikasi lapangan (label semi-otomatis); fokus pada patch 256×256 px di Demak–Grobogan–Kudus–Pati dengan validasi lintas lokasi Jakarta–Sulawesi Selatan; ambang ≈49,4 dB dapat dikalibrasi ulang.

### 1.4 Tujuan Proyek
1. Menghasilkan perangkat lunak **SIBanjirSat** yang mampu mengubah citra Sentinel-1 menjadi peta dan dataset patch banjir berlabel secara semi-otomatis.
2. Meminimalkan kesalahan interpretasi manual dan mempercepat akses informasi sebaran banjir melalui peta interaktif.
3. Menerapkan rekayasa perangkat lunak, basis data spasial, dan pemrograman Python/JavaScript yang dipelajari pada mata kuliah terkait.

### 1.5 Manfaat Proyek
1. **Bagi pengguna/mitra studi kasus:** menyediakan peta sebaran genangan, ringkasan statistik, dan dataset yang dapat dipakai ulang untuk analisis bencana.
2. **Bagi mahasiswa/tim pengembang:** melatih analisis kebutuhan, perancangan arsitektur, pipeline pemrosesan citra, kolaborasi Git, dan pengujian perangkat lunak.

## E. Isian Bab II.2.3 — Metode Pengembangan

Metode: **Prototyping dengan tahapan Waterfall** (prototipe dibuat awal untuk validasi tampilan, kemudian tahap berikutnya dijalankan berurutan). Sumber: ICAI SDLC chapter https://pqc.icai.org/assets/ISACourse2.0DVD/5.0_System_Development_acquisition_and_maintenance/Chapter4/Background%20Material/Chapter%204%20Different%20Models%20and%20Methods%20for%20SDLC.pdf

1. **Analisis kebutuhan:** studi literatur platform sejenis, identifikasi peran pengguna, dan definisi modul (ingestion, deteksi, penampil, ekspor).
2. **Perancangan sistem:** use case, diagram alur pelabelan, kamus data `manifest.csv`, rancangan arsitektur client–server, dan mockup antarmuka.
3. **Implementasi:** pipeline Python (rasterio, numpy, pandas), API FastAPI/Flask, penyimpanan GeoJSON/PostGIS, antarmuka React + Leaflet/MapLibre.
4. **Pengujian:** uji pipeline pada 100 patch, pengecekan duplikat `image_id`, verifikasi komposisi kelas 40/20/40, uji browser untuk layer/legenda/ekspor.
5. **Deployment/evaluasi:** dijalankan lokal (`file://`) sebagai MVP; evaluasi menggunakan metrik statistik (ΔVV per kelas) dan umpan balik pengguna terhadap kemudahan navigasi peta.

## F. Referensi tambahan
- Agrawal & Tripathy (2026), Global Flood Mapper v2 — https://link.springer.com/article/10.1007/s11069-026-08511-0
- Tripathy & Malladi (2022), Global Flood Mapper v1 — https://link.springer.com/article/10.1007/s11069-022-05428-2
- Wagner et al. (2026), fully-automatic Sentinel-1 GFM — https://www.sciencedirect.com/science/article/pii/S0034425725005127
- Copernicus GFM technical information — https://global-flood.emergency.copernicus.eu/technical-information/glofas-gfm
- Risling et al. (2024), comparison of global flood models with CD-SAR — https://link.springer.com/article/10.1007/s11069-024-06629-7
- Maulid et al. (2025), SIG Banjir Jakarta Berbasis Web — https://ejournal.ids.ac.id/index.php/sentinel/article/download/59/54
- Handoyo et al. (2025), Otsu Thresholding Sentinel-1 Surakarta — https://jurnal.syntaxliterate.co.id/index.php/syntax-literate/article/view/58500
- inaRISK BNPB — https://inarisk.bnpb.go.id/v4/about
- PetaBencana.id — https://petabencana.id/
- Sentinel Hub EO Browser — https://www.sentinel-hub.com/explore/eobrowser/
- UNOSAT products — https://unosat.org/products/
- qgis2web — https://plugins.qgis.org/plugins/qgis2web/
- FOSS4G Europe 2024, modern GIS web stack — https://talks.osgeo.org/foss4g-europe-2024/talk/GKFH33/
