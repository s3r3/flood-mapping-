## Perancangan Basis Data (ERD & Kamus Data)

### Gambaran Umum

SIBanjirSat tidak menggunakan sistem manajemen basis data (DBMS). Seluruh data yang ditampilkan berasal dari berkas statis yang disusun pada tahap pengolahan: `manifest.csv` sebagai katalog patch, `layer_bounds.json` sebagai penentu letak layer raster, serta berkas citra PNG dan GeoTIFF sebagai aset visual. Pemilihan ini disengaja karena data bersifat *read-only* dan dihasilkan sekali dari pipeline pengolahan Sentinel-1; tidak ada operasi penambahan, perubahan, maupun penghapusan data pada saat aplikasi berjalan. Dengan demikian, kebutuhan transaksi dan konkurensi yang menjadi alasan utama penggunaan DBMS tidak muncul pada sistem ini.

Konsekuensinya, perancangan basis data pada penelitian ini disajikan sebagai **model data logis**, bukan skema fisik. Model logis tetap diperlukan karena berfungsi sebagai kontrak struktur data antara lapisan pengolahan (skrip Python), lapisan API (FastAPI), dan lapisan antarmuka (React/TypeScript). Istilah "tabel" pada penjelasan berikut merujuk pada entitas logis; implementasinya berupa himpunan baris pada berkas CSV, bukan tabel pada DBMS relasional.

### Entity Relationship Diagram (ERD)

**[Sisipkan Gambar 3.4 — Entity Relationship Diagram (ERD) logis SIBanjirSat]**

**Gambar 3.4** Entity Relationship Diagram (ERD) logis SIBanjirSat.

Gambar 3.4 memperlihatkan empat entitas yang membentuk model data SIBanjirSat beserta kardinalitasnya. Entitas `REGION` merepresentasikan wilayah kajian dan berelasi satu-ke-banyak terhadap `PATCH` serta `MAP_LAYER`, karena satu wilayah memiliki banyak patch dan dapat memiliki lebih dari satu layer raster (sebagai contoh, wilayah Jakarta memiliki layer sebelum dan sesudah). Entitas `PATCH` berelasi satu-ke-banyak terhadap `PATCH_IMAGE`, karena setiap patch memiliki beberapa citra turunan dengan jenis yang berbeda, yaitu `before`, `after`, `change`, `grayscale`, dan `optical`. Kunci asing `region_id` pada `PATCH` dan `MAP_LAYER`, serta `patch_id` pada `PATCH_IMAGE`, berfungsi menjaga integritas relasi antarentitas. Pada implementasinya, relasi tersebut tidak ditegakkan oleh mesin basis data, melainkan oleh aturan pada tahap pembentukan dataset dan oleh validasi di lapisan API.

### Kamus Data

Kamus data berikut menjabarkan struktur setiap entitas beserta tipe data, kunci, dan keterangannya. Kolom **Panjang** pada template tidak diisi karena berkas CSV tidak membatasi panjang medan; nilai pada kolom tersebut ditandai dengan tanda "—". Tipe data mengikuti tipe yang dipakai saat pembacaan di Python dan saat serialisasi JSON, yaitu `string`, `float`, `integer`, dan `boolean`.

**Tabel 3.1 Struktur Entitas `REGION`**

| Nama Kolom | Tipe Data | Panjang | Keterangan / Constraint | Deskripsi |
|---|---|---|---|---|
| `id` | string | — | PRIMARY KEY | Kode wilayah: `demak`, `jakarta`, `sulawesi` |
| `label` | string | — | NOT NULL | Nama tampilan wilayah |
| `province` | string | — | NOT NULL | Nama provinsi untuk penyaringan baris manifest |
| `patch_count` | integer | — | NOT NULL, ≥ 0 | Jumlah patch; dihitung saat permintaan, bukan disimpan |

Catatan: entitas `REGION` didefinisikan secara statis pada konfigurasi aplikasi (`REGIONS` di `backend/app.py`), sedangkan `patch_count` dihitung dari jumlah baris `manifest.csv` yang bersesuaian. Nilai terverifikasi: Demak 100, Jakarta 48, Sulawesi Selatan 52.

**Tabel 3.2 Struktur Entitas `PATCH`**

| Nama Kolom | Tipe Data | Panjang | Keterangan / Constraint | Deskripsi |
|---|---|---|---|---|
| `image_id` | string | — | PRIMARY KEY | Identitas unik patch, pola `<wilayah>_<baris>_<kolom>` |
| `region_id` | string | — | FOREIGN KEY → `REGION.id` | Wilayah asal patch |
| `filename` | string | — | NOT NULL | Nama berkas sumber patch |
| `flood_status` | string | — | NOT NULL; `flooded` \| `partially_flooded` \| `non_flooded` | Kelas hasil klasifikasi semi-otomatis |
| `split` | string | — | `train` \| `test` | Keanggotaan split, dipisah per event banjir |
| `acquisition_date` | string | — | Format `YYYY-MM-DD` | Tanggal akuisisi citra sesudah |
| `latitude` | float | — | −90 ≤ nilai ≤ 90 | Lintang pusat patch (WGS84) |
| `longitude` | float | — | −180 ≤ nilai ≤ 180 | Bujur pusat patch (WGS84) |
| `source_product_id` | string | — | NOT NULL | Identitas produk Sentinel-1 asal |
| `darkening_db` | float | — | NOT NULL | ΔVV, yaitu selisih balik hambur VV sebelum dan sesudah (dB) |
| `water_threshold_db` | float | — | NOT NULL | Ambang air yang diturunkan dari overview scene sesudah |
| `vv_before_med` | float | — | NOT NULL | Median VV sebelum (dB) |
| `vv_after_med` | float | — | NOT NULL | Median VV sesudah (dB) |
| `new_flood_frac` | float | — | 0 ≤ nilai ≤ 1 | Fraksi piksel genangan baru |
| `land_frac` | float | — | 0 ≤ nilai ≤ 1 | Fraksi piksel daratan tetap |
| `permanent_water_frac` | float | — | 0 ≤ nilai ≤ 1 | Fraksi perairan permanen |
| `drained_frac` | float | — | 0 ≤ nilai ≤ 1 | Fraksi piksel yang mengering |
| `nodata_frac` | float | — | 0 ≤ nilai ≤ 1 | Fraksi piksel tanpa data |
| `new_flood_px` | integer | — | ≥ 0 | Jumlah piksel genangan baru |
| `col`, `row` | integer | — | NOT NULL (khusus Demak) | Indeks sel pada grid citra asal |
| `optical_available` | boolean | — | `true` \| `false` | Ketersediaan citra optik pendamping |

**Tabel 3.3 Struktur Entitas `MAP_LAYER`**

| Nama Kolom | Tipe Data | Panjang | Keterangan / Constraint | Deskripsi |
|---|---|---|---|---|
| `id` | string | — | PRIMARY KEY | Identitas layer, misalnya `jakarta-before` |
| `region_id` | string | — | FOREIGN KEY → `REGION.id` | Wilayah pemilik layer |
| `label` | string | — | NOT NULL | Keterangan waktu dan sensor, misalnya "VV Jakarta 27 Nov 2025" |
| `url` | string | — | NOT NULL | Lokasi berkas raster pada direktori aset |
| `opacity` | float | — | 0 ≤ nilai ≤ 1 | Nilai transparansi awal layer |

Catatan: nilai `url` dan `opacity` bersumber dari `layer_bounds.json` dan konfigurasi wilayah; keduanya dipakai langsung oleh pustaka Leaflet di sisi klien.

**Tabel 3.4 Struktur Entitas `PATCH_IMAGE`**

| Nama Kolom | Tipe Data | Panjang | Keterangan / Constraint | Deskripsi |
|---|---|---|---|---|
| `patch_id` | string | — | FOREIGN KEY → `PATCH.image_id` | Patch pemilik citra |
| `kind` | string | — | `before` \| `after` \| `change` \| `grayscale` \| `optical` | Jenis citra turunan |
| `url` | string | — | NOT NULL | Lokasi berkas citra |

### Relasi dan Normalisasi

Model logis pada Gambar 3.4 disusun hingga bentuk normal ketiga (3NF). Setiap entitas memiliki kunci utama yang tunggal dan sederhana, yaitu `id` pada `REGION` dan `MAP_LAYER` serta `image_id` pada `PATCH`. Seluruh atribut non-kunci bergantung sepenuhnya pada kunci utama entitasnya, sehingga tidak terdapat dependensi parsial maupun transitif. Data wilayah tidak disalin ke setiap baris patch, melainkan dihubungkan melalui `region_id`; demikian pula informasi citra tidak disatukan ke dalam entitas `PATCH`, melainkan dipisahkan ke `PATCH_IMAGE` agar satu patch dapat memiliki beberapa jenis citra tanpa pengulangan atribut. Normalisasi ini yang memungkinkan penambahan jenis citra baru hanya dengan menambah baris pada `PATCH_IMAGE`, tanpa mengubah struktur `PATCH`.

### Catatan Implementasi

Karena tidak menggunakan DBMS, tidak terdapat indeks basis data, transaksi, maupun kendala (*constraint*) yang ditegakkan oleh mesin. Penyaringan data dilakukan di memori setelah `manifest.csv` dibaca, dan parameter permintaan divalidasi pada lapisan API: nilai `region` yang tidak dikenal menghasilkan kode 400, nilai `class` di luar tiga kelas yang sah juga menghasilkan kode 400, serta parameter `bounds` dan `min_dvv`/`max_dvv` divalidasi sebelum digunakan. Integritas data dijaga pada dua titik, yaitu saat pembentukan dataset dan saat pembacaan manifest.

Konsekuensi lain adalah berkas sumber tidak pernah ditulis oleh aplikasi. Operasi `POST /api/analysis/recompute` hanya menghitung ulang statistik di memori dan mengembalikan hasilnya kepada klien, tanpa mengubah `manifest.csv` maupun aset citra. Sifat *read-only* inilah yang membuat sistem aman dijalankan tanpa lapisan autentikasi, sekaligus menjadi batas yang harus dinyatakan secara eksplisit: sistem ini tidak dirancang untuk menerima masukan data baru dari pengguna.