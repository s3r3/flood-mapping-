| Nama Kolom         | Tipe           | Contoh Nilai                     | Deskripsi                                                               |
|--------------------|----------------|----------------------------------|-------------------------------------------------------------------------|
| image_id           | teks           | dmk_06912_14208                  | Identitas patch: dmk_<kolom>_<baris>, offset piksel di scene Sentinel-1 |
| col                | bilangan bulat | 6912                             | Kolom awal jendela patch pada scene (piksel)                            |
| row                | bilangan bulat | 14208                            | Baris awal jendela patch pada scene (piksel)                            |
| longitude          | bilangan riil  | 110.876713                       | Bujur pusat patch (derajat, WGS84)                                      |
| latitude           | bilangan riil  | -7.034253                        | Lintang pusat patch (derajat, WGS84)                                    |
| flood_status       | teks           | flooded                          | Kelas semi-otomatis: flooded / partially_flooded / non_flooded          |
| new_flood_frac     | bilangan riil  | 0.8154                           | Fraksi piksel genangan baru (VV turun > 3 dB) dalam patch               |
| darkening_db       | bilangan riil  | 10.84                            | Selisih median VV sebelum dikurangi median VV sesudah (dB)              |
| water_threshold_db | bilangan riil  | 49.4                             | Ambang air Otsu scene, dihitung dari VV tanggal sesudah (dB)            |
| optical_png        | teks           | optical/dmk_06912_14208.png      | Path relatif citra optik (basemap ESRI, konteks rupa lahan)             |
| grayscale_png      | teks           | grayscale/dmk_06912_14208.png    | Path relatif VV sesudah, terdespeckle, skala abu                        |
| before_png         | teks           | color/before/dmk_06912_14208.png | Path relatif citra warna semu VV/VH tanggal sebelum                     |
| after_png          | teks           | color/after/dmk_06912_14208.png  | Path relatif citra warna semu VV/VH tanggal sesudah                     |
| change_png         | teks           | color/change/dmk_06912_14208.png | Path relatif peta kelas perubahan                                       |
| optical_available  | boolean        | TRUE                             | True bila crop optik lolos gerbang mutu (std > 18, bukan air semata)    |
