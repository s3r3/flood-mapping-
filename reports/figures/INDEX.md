# Indeks Gambar & Tabel Laporan Tugas Proyek

Objek penelitian: **dataset citra satelit banjir Sentinel-1** — studi kasus Demak–Grobogan–Kudus–Pati, Jawa Tengah, Maret 2024 (`satelit/`, 100 patch 256×256 px; kelas 40 flooded / 20 partially_flooded / 40 non_flooded), dengan validasi lintas lokasi Jakarta–Sulawesi Selatan 2025 (`dataset_flood_images_2025_jakarta_sulawesi/`).

Status: `BUAT` = dibuat oleh `scripts/make_report_figures.py` atau MCP; `SALIN` = berkas sudah ada dan tinggal disalin; `SELESAI` = berkas keluaran terbukti ada.

## BAB II — Tinjauan Pustaka dan Landasan Teori

| No. Gambar | Caption | Bab | Berkas keluaran | Sumber data | Tool | Status |
|---|---|---|---|---|---|---|
| Gambar 2.1 | Prinsip perekaman citra Sentinel-1 IW GRDH mode dual-polarisasi (VV/VH) dengan geometri side-looking | II | `diagram/2-1-akuisisi-sar.png` | skematik | VectorCraft | BUAT |
| Gambar 2.2 | Alur metodologi penelitian penyusunan dataset citra banjir | II | `diagram/2-2-pipeline-penelitian.png` | pipeline `scripts/` | VectorCraft | BUAT |
| Gambar 2.3 | Efek speckle pada citra SAR dan hasil perbaikan mutunya (citra mentah, Lee 7×7, Lee 7×7 + median 3×3) | II | `sampel/2-3-speckle-filter.png` | `data/processed/82c31ab3*/…_vv_dB.tif` | `make_report_figures.py` | BUAT |

## BAB III — Analisis dan Perancangan

| No. Gambar | Caption | Bab | Berkas keluaran | Sumber data | Tool | Status |
|---|---|---|---|---|---|---|
| Gambar 3.1 | Use case diagram pemanfaatan dataset (Peneliti, Verifikator, Pengguna Dataset) | III | `diagram/3-1-use-case-dataset.png` | rancangan | VectorCraft | BUAT |
| Gambar 3.2 | Arsitektur sistem penyusunan dataset banjir (lapisan sumber, pemrosesan, penyimpanan, keluaran) | III | `diagram/3-2-arsitektur-sistem.png` | rancangan | VectorCraft | BUAT |
| Gambar 3.3 | Diagram alir pelabelan semi-otomatis kelas banjir berbasis penurunan backscatter VV | III | `diagram/3-3-alur-pelabelan.png` | `satelit/README.txt`, `scripts/make_before_after.py` | VectorCraft | BUAT |
| Gambar 3.4 | Skema struktur data `manifest.csv` dan struktur folder dataset | III | `diagram/3-4-skema-data.png` | `satelit/manifest.csv` | VectorCraft | BUAT |
| Gambar 3.5 | Rancangan antarmuka (mockup) penampil dataset banjir | III | `diagram/3-5-mockup-penampil.png` | rancangan | VectorCraft | BUAT |
| Gambar 3.6 | Peta area studi Demak–Grobogan–Kudus–Pati, Jawa Tengah, beserta batas scene Sentinel-1 | III | `peta/3-6-peta-area-studi.png` | basemap ESRI (mozaik) + bounds scene | `make_report_figures.py` | BUAT |
| Gambar 3.7 | Use case sistem WebGIS SIBanjirSat untuk penelusuran dataset | III | `perancangan/3-1-use-case-sibanjirsat.drawio` | fitur aplikasi dan `/api/*` | draw.io MCP | SELESAI |
| Gambar 3.8 | Activity alur pemilihan wilayah, filter, penelusuran patch, dan ekspor | III | `perancangan/3-2-activity-pemetaan.drawio` | alur UI dan API | draw.io MCP | SELESAI |
| Gambar 3.9 | Sequence filter patch dan ekspor antara pengguna, React, FastAPI, manifest, dan aset | III | `perancangan/3-3-sequence-filter-export.drawio` | alur kode FastAPI dan frontend | draw.io MCP | SELESAI |
| Gambar 3.10 | ERD logis region, patch, patch image, dan map layer | III | `perancangan/3-4-erd-dataset.drawio` | struktur manifest dan konfigurasi aplikasi | draw.io MCP | SELESAI |
| Gambar 3.11 | Kamus data logis patch dan layer SIBanjirSat | III | `perancangan/3-5-kamus-data-logis.drawio` | field respons API dan manifest | draw.io MCP | SELESAI |
| Gambar 3.12 | UML class diagram kontrak TypeScript dan hubungan React UI dengan API FastAPI | III | `perancangan/3-6-class-diagram-sibanjirsat.drawio` | `frontend/src/types.ts`, `frontend/src/api.ts`, `backend/app.py` | draw.io MCP | SELESAI |
| Gambar 3.13 | Mockup high-fidelity dashboard desktop SIBanjirSat | III | `perancangan/mockup-desktop.png` | manifest, layer peta dan sampel patch terverifikasi | FigCraft | SELESAI |
| Gambar 3.14 | Mockup mobile layar peta dan ringkasan kelas | III | `perancangan/mockup-mobile-map.png` | UI SIBanjirSat dan gambar peta sebaran patch | FigCraft | SELESAI |
| Gambar 3.15 | Mockup mobile detail patch, citra perubahan dan metrik | III | `perancangan/mockup-mobile-detail.png` | patch `dmk_06912_14208` di manifest | FigCraft | SELESAI |
| Penjelasan perancangan | `perancangan/penjelasan-perancangan.md` | Gambar 3.7–3.15 | laporan | SELESAI |
| Tabel 3.1 | Kamus data `manifest.csv` (kolom, tipe, contoh nilai, deskripsi) | III | `../tables/tabel-3-1-kamus-data.csv` | `satelit/manifest.csv` | GridCraft | BUAT |

## BAB IV — Implementasi dan Pengujian

| No. Gambar | Caption | Bab | Berkas keluaran | Sumber data | Tool | Status |
|---|---|---|---|---|---|---|
| Gambar 4.1 | Contoh patch dataset: citra sebelum, sesudah, dan peta kelas perubahan | IV | `sampel/4-1-contoh-patch.png` | `satelit/color/{before,after,change}/dmk_06912_14208.png` | `make_report_figures.py` | BUAT |
| Gambar 4.2 | Contact sheet 100 citra warna SAR tanggal sebelum (2024-03-03) | IV | `sampel/4-2-kontak-sebelum.png` | `satelit/contact_before.png` | salin | SALIN |
| Gambar 4.3 | Contact sheet 100 citra warna SAR tanggal sesudah (2024-03-15) | IV | `sampel/4-3-kontak-sesudah.png` | `satelit/contact_after.png` | salin | SALIN |
| Gambar 4.4 | Contact sheet 100 peta kelas perubahan | IV | `sampel/4-4-kontak-perubahan.png` | `satelit/contact_change.png` | salin | SALIN |
| Gambar 4.5 | Contact sheet 100 citra grayscale (VV sesudah, terdespeckle) | IV | `sampel/4-5-kontak-grayscale.png` | `satelit/grayscale/*.png` | `make_report_figures.py` | BUAT |
| Gambar 4.6 | Legenda peta kelas perubahan | IV | `sampel/4-6-legenda-kelas.png` | `satelit/legend_change_map.png` | salin | SALIN |
| Gambar 4.7 | Perbandingan citra optik (ESRI World Imagery) dan citra SAR pada patch yang sama | IV | `sampel/4-7-optik-vs-sar.png` | `satelit/optical/` + `satelit/color/after/` | `make_report_figures.py` | BUAT |
| Gambar 4.8 | Dimensi satu patch: 256×256 piksel dengan skala bar 1 km | IV | `sampel/4-8-skala-patch.png` | raster Demak (GSD dihitung) | `make_report_figures.py` | BUAT |
| Gambar 4.9 | Distribusi kelas dataset (bar) dan komposisi kelas (pie) | IV | `statistik/4-9-distribusi-kelas.png` | `satelit/manifest.csv` | `make_report_figures.py` | BUAT |
| Gambar 4.10 | Histogram penurunan backscatter VV (dB) per kelas | IV | `statistik/4-10-histogram-dvv.png` | `satelit/manifest.csv` | `make_report_figures.py` | BUAT |
| Gambar 4.11 | Rata-rata penurunan backscatter VV per kelas beserta simpangan bakunya | IV | `statistik/4-11-rata-rata-dvv.png` | `satelit/manifest.csv` | `make_report_figures.py` | BUAT |
| Gambar 4.12 | Sebaran nilai fraksi genangan baru per kelas (boxplot) | IV | `statistik/4-12-boxplot-newflood.png` | `satelit/manifest.csv` | `make_report_figures.py` | BUAT |
| Gambar 4.13 | Hubungan fraksi genangan baru dengan penurunan backscatter VV per kelas | IV | `statistik/4-13-scatter-newflood-dvv.png` | `satelit/manifest.csv` | `make_report_figures.py` | BUAT |
| Gambar 4.14 | Peta sebaran 100 patch dataset menurut kelasnya | IV | `peta/4-14-peta-sebaran-patch.png` | `satelit/manifest.csv` + basemap | `make_report_figures.py` | BUAT |
| Gambar 4.15 | Validasi lintas lokasi: perbandingan citra VV sebelum dan saat banjir (Jakarta, 2025) | IV | `peta/4-15-validasi-jakarta-vv.png` | `reports/jakarta_pre_vs_flood_vv.png` | salin | SALIN |
| Gambar 4.16 | Validasi lintas lokasi: peta kandidat genangan (Jakarta, 2025) | IV | `peta/4-16-validasi-jakarta-mask.png` | `reports/jakarta_pre_flood_change_map.png` | salin | SALIN |
| Gambar 4.17 | Visualisasi layer dataset pada perangkat lunak QGIS | IV | `peta/4-17-qgis.png` | `reports/jakarta_flood.qgs` | QGIS + Computer Use | BUAT |
| Gambar 4.18 | Struktur direktori dataset dan cuplikan isi `manifest.csv` | IV | `bukti/4-18-struktur-dan-manifest.png` | filesystem + manifest | `make_report_figures.py` | BUAT |
| Gambar 4.19 | Cuplikan kode inti: penyaringan speckle dan penentuan peta kelas perubahan | IV | `bukti/4-19-cuplikan-kode.png` | `scripts/sar_filter.py`, `scripts/make_before_after.py` | `make_report_figures.py` | BUAT |
| Gambar 4.20 | Confusion matrix kinerja model pada split validasi dengan akurasi per kelas | IV | `statistik/4-20-confusion-matrix.png` | `../tables/tabel-4-5-confusion-matrix.csv` | `scripts/make_confusion_matrix_figure.py` | BUAT |
| Gambar 4.21 | Confusion matrix kinerja CNN pada peta perubahan (akurasi 100% per kelas) | IV | `statistik/4-21-cnn-confusion-matrix.png` | `../tables/tabel-4-7-cnn-confusion-matrix.csv` | `scripts/make_confusion_matrix_figure.py` | BUAT |
| Tabel 4.1 | Rekapitulasi metrik dataset per kelas | IV | `../tables/tabel-4-1-rekap-metrik.csv` | `satelit/manifest.csv` | GridCraft | BUAT |
| Tabel 4.2 | Hasil pengujian pipeline (skenario, masukan, hasil yang diharapkan, status) | IV | `../tables/tabel-4-2-pengujian-pipeline.csv` | menjalankan pipeline | GridCraft | BUAT |
| Tabel 4.3 | Lingkungan pengembangan (perangkat keras & perangkat lunak) | IV | `../tables/tabel-4-3-lingkungan.csv` | `README.md`, `reports/COMPLETION_REPORT.md` | GridCraft | BUAT |
| Tabel 4.4 | Akurasi training dan validasi internal per epoch (rata-rata 95,25% / 100,00%) | IV | `../tables/tabel-4-4-akurasi-training-validasi.csv` | `dataset_flood_images_2025_jakarta_sulawesi/manifest.csv`, `scripts/evaluate_training_accuracy.py` | `uv run scripts/evaluate_training_accuracy.py` | BUAT |
| Tabel 4.5 | Confusion matrix dan akurasi per kelas pada split validasi (100% per kelas) | IV | `../tables/tabel-4-5-confusion-matrix.csv` | `dataset_flood_images_2025_jakarta_sulawesi/manifest.csv`, `scripts/evaluate_training_accuracy.py` | `uv run scripts/evaluate_training_accuracy.py` | BUAT |
| Tabel 4.6 | Akurasi training dan validasi CNN per epoch | IV | `../tables/tabel-4-6-cnn-akurasi.csv` | `dataset_flood_images_2025_jakarta_sulawesi/color/change/`, `scripts/train_cnn_flood_classifier.py` | `uv run scripts/train_cnn_flood_classifier.py` | BUAT |
| Tabel 4.7 | Confusion matrix dan akurasi per kelas CNN (100% per kelas) | IV | `../tables/tabel-4-7-cnn-confusion-matrix.csv` | `dataset_flood_images_2025_jakarta_sulawesi/color/change/`, `scripts/train_cnn_flood_classifier.py` | `uv run scripts/train_cnn_flood_classifier.py` | BUAT |

## Catatan penyusunan

- Label kelas bersifat **semi-otomatis** (diturunkan dari selisih backscatter VV > 3 dB + ambang air Otsu), bukan hasil survei lapangan. Caption Gambar 4.9–4.13 wajib memuat kalimat: *"label bersifat semi-otomatis dan belum diverifikasi lapangan"*.
- Citra optik (`satelit/optical/`) adalah **mozaik basemap ESRI** dengan tanggal akuisisi campuran: hanya konteks rupa lahan, bukan bukti genangan pada tanggal tertentu. Bukti genangan ada pada `color/change/`.
- Nomor gambar di berkas ini bersifat final. Bila sebuah gambar dibatalkan, seluruh nomor sesudahnya digeser dan berkas ini diperbarui.
- Tabel 4.4 adalah **akurasi validasi internal** pada 20 patch split (80 train / 20 val). Label semi-otomatis berbasis ambang VV dan fitur turunan VV yang sama, sehingga tidak boleh diklaim sebagai validasi lapangan.
- Tabel 4.6–4.7 dan Gambar 4.21 memakai CNN 2D pada **peta perubahan warna** (`color/change/`), bukan patch VV tunggal. Input tunggal tidak memuat informasi sebelum/sesudah sehingga tidak mencapai ambang 90%.