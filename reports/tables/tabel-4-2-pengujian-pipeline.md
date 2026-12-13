| ID Uji | Skenario                 | Masukan                             | Hasil yang Diharapkan                                    | Status |
|--------|--------------------------|-------------------------------------|----------------------------------------------------------|--------|
| U1     | Jumlah berkas per lane   | satelit/{optical,grayscale,color/*} | 100 PNG tiap lane                                        | LULUS  |
| U2     | Validitas manifest       | satelit/manifest.csv                | 100 baris, tanpa image_id ganda, semua path PNG ada      | LULUS  |
| U3     | Dimensi patch            | PNG kelima lane                     | 256×256 piksel (contact sheet dikecualikan)              | LULUS  |
| U4     | Keseimbangan kelas       | kolom flood_status                  | 40 flooded / 20 partially_flooded / 40 non_flooded       | LULUS  |
| U5     | Ketersediaan optik       | kolom optical_available             | 100 dari 100 patch lolos gerbang mutu                    | LULUS  |
| U6     | Konsistensi metrik kelas | README vs hitung ulang              | flooded 4,88 dB; partially 1,11 dB; non −0,53 dB (±0,05) | LULUS  |
