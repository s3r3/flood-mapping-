| Kelas aktual | flooded | partially_flooded | non_flooded | n | Akurasi (%) |
|--------------|---------|-------------------|-------------|---|--------------|
| flooded      | 8       | 0                 | 0           | 8 | 100.00       |
| partially_flooded | 0   | 4                 | 0           | 4 | 100.00       |
| non_flooded  | 0       | 0                 | 8           | 8 | 100.00       |
| rata-rata    |         |                   |             | 20 | 100.00       |

Baris = kelas aktual, kolom = kelas prediksi. Diagonal = prediksi benar. Akurasi per kelas = diagonal / n kelas. Split validasi: 20 patch (8 flooded, 4 partially_flooded, 8 non_flooded). Label semi-otomatis; validasi internal, bukan lapangan.
