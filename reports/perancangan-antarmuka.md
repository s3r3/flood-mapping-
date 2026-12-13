## Perancangan Antarmuka Pengguna (Mockup High-Fidelity)

Antarmuka SIBanjirSat dirancang sebagai *single-page application* dengan tiga layar kunci. High-fidelity mockup dibuat di FigCraft menggunakan token desain yang sama dengan implementasi React, sehingga rancangan dan kode tidak menyimpang. Tidak ada halaman login, karena sistem tidak memiliki autentikasi; sebagai gantinya, layar kunci yang dirancang adalah dashboard utama, detail patch, dan tampilan mobile.

| Token | Nilai | Pemakaian |
|---|---|---|
| Latar aplikasi | `#F3F5F7` | Kanvas di balik kartu |
| Permukaan | `#FFFFFF` | Kartu, topbar, panel |
| Teks utama | `#18222D` | Judul dan nilai |
| Teks sekunder | `#64717F` | Label, keterangan |
| Garis | `#D8DEE5` | Batas kartu dan pemisah |
| Aksen | `#0F5F8A` | Tombol utama, kontrol aktif |
| Tergenang | `#D64545` | Kelas flooded, titik peta |
| Parsial | `#D98A2B` | Kelas partially flooded |
| Non-tergenang | `#2F8F5B` | Kelas non-flooded |
| Radius / font | 10 px / Inter 10–20 px | Semua komponen |

**[Sisipkan Gambar 3.7 — `../sibanjirsat/mockup-dashboard.png`]**

**Gambar 3.7** Mockup dashboard utama SIBanjirSat (1440×900).

Dashboard disusun dalam tiga kolom. Panel kiri memuat konteks wilayah (nama, sensor, tanggal), rekap jumlah patch per kelas dengan penanda warna, nilai ΔVV rata-rata, kontrol layer beserta slider opasitas, dan kotak peringatan bahwa label belum diverifikasi lapangan. Kolom tengah menampilkan peta sebaran patch dengan legenda tiga kelas serta toolbar untuk memilih area, mengganti basemap, dan menggeser pembanding sebelum–sesudah. Kolom kanan adalah galeri patch berupa kartu yang memuat kelas, ID patch, dan nilai ΔVV, dengan tombol "Muat 24 lagi" untuk paginasi. Di atas ketiga kolom terdapat strip statistik (100 patch, 40 tergenang, 20 parsial, 40 non-tergenang, ΔVV 4,88 dB) dan tiga aksi global: Bagikan, Cetak, dan Ekspor.

**[Sisipkan Gambar 3.8 — `../sibanjirsat/mockup-detail-patch.png`]**

**Gambar 3.8** Mockup detail patch dengan pembanding sebelum–sesudah.

Detail patch ditampilkan sebagai dialog di atas dashboard yang diredupkan, sehingga pengguna tidak kehilangan konteks wilayah. Bagian atas memuat ID patch, lencana kelas, serta metadata wilayah, tanggal, dan sensor. Area utama adalah *swipe* citra VV sebelum dan sesudah dengan garis pemisah yang dapat digeser melalui slider di bawahnya. Delapan nilai kunci ditampilkan dalam dua baris: ΔVV, fraksi genangan baru, ambang air, split, lintang, bujur, jumlah piksel banjir, dan kelas. Dua aksi penutup disediakan, yaitu Tutup dan Ekspor GeoJSON.

**[Sisipkan Gambar 3.9 — `../sibanjirsat/mockup-mobile.png`]**

**Gambar 3.9** Mockup tampilan mobile SIBanjirSat (390×844).

Tampilan mobile mengubah tata letak tiga kolom menjadi satu kolom vertikal. Topbar dipadatkan, pemilih wilayah melebar penuh, dan strip statistik dipecah menjadi kisi 2×2 agar angka tetap terbaca. Peta menempati lebar penuh dengan tinggi yang disesuaikan, disusul baris chip filter (Semua, Tergenang, Parsial) dan daftar patch vertikal. Breakpoint yang dipakai adalah 720 px: di bawah nilai tersebut kisi tiga kolom runtuh menjadi satu kolom, dan kartu galeri tetap dapat digulir tanpa menyebabkan *overflow* horizontal.

### Keputusan Perancangan

Hierarki visual dibangun dengan satu aksen tunggal (`#0F5F8A`) untuk aksi utama, sedangkan warna kelas hanya dipakai pada data, bukan pada elemen navigasi; dengan begitu warna merah, jingga, dan hijau selalu berarti kelas banjir. Setiap layar menyatakan status data secara eksplisit melalui kotak peringatan dan keterangan "belum diverifikasi lapangan", sehingga pengguna tidak menyimpulkan bahwa hasil klasifikasi bersifat final. Kontrol yang tidak memiliki fungsi pada sistem tidak digambar: tidak ada tombol hapus, unggah, atau pengaturan pengguna. Seluruh target sentuh pada tampilan mobile berukuran minimal 28 px, dan setiap kontrol aktif memiliki warna aksen yang kontras terhadap permukaan putih.