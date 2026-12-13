# Penjelasan Gambar Perancangan SIBanjirSat

Seluruh diagram dan mockup tambahan berada di Bab III, setelah Gambar 3.6 peta area studi. Diagram disimpan sebagai `.drawio` yang dapat diedit; rancangan antarmuka berada di FigCraft dan hasil PNG-nya diekspor untuk laporan.

## Gambar 3.7 Use Case Sistem

Diagram merangkum interaksi pengguna dengan alur sistem yang tersedia: memilih wilayah, membaca layer SAR dan patch, mengatur filter kelas/ID/rentang ΔVV, memilih area, membagikan tampilan, mengekspor CSV/GeoJSON, mencetak ringkasan, serta menghitung ulang statistik. Basemap OSM/Esri/CARTO adalah penyedia peta konteks, bukan sumber bukti banjir. Aplikasi tidak memakai login atau peran pengguna, jadi hanya satu aktor pengguna ditampilkan.

## Gambar 3.8 Activity Diagram

Alur dimulai saat pengguna membuka aplikasi dan memilih wilayah. Frontend meminta daftar wilayah, ringkasan, layer, dan patch ke FastAPI. Pengguna menyaring atau menelusuri patch, lalu dapat membagikan URL, mengekspor CSV/GeoJSON, atau mencetak ringkasan. Diagram tidak menggambarkan proses pemrosesan citra Sentinel-1 offline.

## Gambar 3.9 Sequence Diagram

Sequence menunjukkan permintaan filter dan ekspor antara pengguna, React UI, FastAPI, manifest CSV, dan aset gambar. FastAPI membaca dan memfilter baris manifest, mengembalikan objek patch beserta URL citra, sementara frontend menampilkan peta dan galeri. Untuk ekspor, UI meminta endpoint ekspor dengan filter aktif dan menerima CSV atau GeoJSON. Aset raster/gambar dilayani sebagai file statis lokal.

## Gambar 3.10 ERD Logis

Entitas logis meliputi `REGION`, `PATCH`, `PATCH_IMAGE`, dan `MAP_LAYER`. Satu wilayah memiliki banyak patch dan layer; satu patch merujuk ke kumpulan URL citra. Relasi ini menjelaskan konsep data aplikasi. Implementasi saat ini membaca `manifest.csv`, konfigurasi layer JSON, dan file gambar. Diagram ini bukan klaim adanya DBMS relasional atau transaksi SQL.

## Gambar 3.11 Kamus Data Logis

Kamus merinci identitas wilayah/layer, identitas dan lokasi patch, kelas banjir, metrik ΔVV/fraksi, serta URL citra before, after, change, grayscale, dan optical. Sebagian metrik atau citra dapat tidak tersedia pada suatu sumber. Aplikasi tidak memiliki tabel `users`, autentikasi, atau hak akses berbasis peran.

## Gambar 3.12 UML Class Diagram

Diagram class memetakan kontrak data TypeScript (`Region`, `Patch`, `MapLayer`, `Summary`), modul pemanggil API, dan endpoint FastAPI. Diagram menggambarkan kontrak serta dependensi yang digunakan UI, bukan class layanan Python tambahan yang tidak ada di source.

## Gambar 3.13 Mockup Dashboard Desktop

Mockup desktop menunjukkan header dan pemilih wilayah, ringkasan kelas, panel layer/filter, peta sebaran patch, serta daftar patch sampel. Peta dan citra patch berasal dari aset proyek. Nilai ringkasan Demak mengikuti manifest. Tombol di mockup merupakan representasi visual, bukan kontrol interaktif.

## Gambar 3.14 Mockup Peta Mobile

Mockup peta mobile mengikuti referensi yang diberikan: merek dan filter di bagian atas, peta dominan, ringkasan jumlah patch per kelas, tindakan pilih area/layer, dan kartu patch terpilih. Peta adalah gambar statis untuk preview desain, bukan Leaflet hidup.

## Gambar 3.15 Mockup Detail Patch Mobile

Mockup menampilkan patch `dmk_06912_14208` dari manifest Demak: kelas `flooded`, koordinat, ΔVV, fraksi genangan baru, citra perubahan dan ambang air. Status label dicantumkan sebagai semi-otomatis dan belum diverifikasi lapangan.
