"""Susun BAB 4 (Implementasi dan Pengujian) SIBanjirSat menjadi DOCX.

Sumber fakta: backend/app.py (kode disalin apa adanya), manifest CSV,
spesifikasi mesin, dan hasil pengujian black-box yang dijalankan ke API hidup.
"""
from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
SIB = ROOT / "sibanjirsat"
APP = (SIB / "backend" / "app.py").read_text(encoding="utf-8")
OUT = ROOT / "BAB4_Implementasi_dan_Pengujian_SIBanjirSat.docx"

ACCENT = RGBColor(0x0F, 0x5F, 0x8A)
GREY = RGBColor(0x44, 0x44, 0x44)

# --------------------------------------------------------------------------- #
# Pengambilan potongan kode asli
# --------------------------------------------------------------------------- #
def grab(start: str, end: str) -> str:
    i = APP.index(start)
    j = APP.index(end, i)
    return APP[i:j].rstrip() + "\n"


SNIPPETS = [
    ("Kode 4.1 Agregasi statistik per wilayah (backend/app.py)",
     grab("def _summary(", "def _load_bounds(")),
    ("Kode 4.2 Penyaringan patch dan endpoint paginasi (backend/app.py)",
     grab("def _filter_rows(", "@app.get(\"/api/area-summary\")")),
    ("Kode 4.3 Ekspor CSV dan GeoJSON (backend/app.py)",
     grab("@app.get(\"/api/export\")", "if FRONTEND_DIST.exists()")),
]

# --------------------------------------------------------------------------- #
# Utilitas gaya
# --------------------------------------------------------------------------- #
def shade(cell_or_para, hex_fill: str) -> None:
    el = cell_or_para._tc if hasattr(cell_or_para, "_tc") else cell_or_para._p
    pr = el.get_or_add_tcPr() if hasattr(el, "get_or_add_tcPr") else el.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    pr.append(shd)


def add_page_number(paragraph) -> None:
    run = paragraph.add_run()
    for instr in ("begin", "instrText", "end"):
        el = OxmlElement(f"w:fldChar") if instr != "instrText" else OxmlElement("w:instrText")
        if instr == "instrText":
            el.set(qn("xml:space"), "preserve")
            el.text = " PAGE "
        else:
            el.set(qn("w:fldCharType"), instr)
        run._r.append(el)


def body(doc, text: str, first_indent: bool = True, space_after: int = 8):
    p = doc.add_paragraph(text)
    p.paragraph_format.first_line_indent = Cm(1.0) if first_indent else None
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.5
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return p


def bullet(doc, text: str):
    p = doc.add_paragraph(text, style="List Bullet")
    p.paragraph_format.line_spacing = 1.4
    p.paragraph_format.space_after = Pt(4)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return p


def heading(doc, text: str, level: int):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(16 if level == 1 else 12)
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    run.bold = True
    run.font.size = Pt(14 if level == 1 else 12 if level == 2 else 11.5)
    run.font.color.rgb = ACCENT if level <= 2 else RGBColor(0, 0, 0)
    return p


def caption(doc, text: str):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(14)
    run = p.add_run(text)
    run.italic = True
    run.font.size = Pt(10)
    run.font.color.rgb = GREY
    return p


def picture(doc, path: Path, width_cm: float, cap: str):
    doc.add_picture(str(path), width=Cm(width_cm))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.paragraphs[-1].paragraph_format.space_before = Pt(8)
    doc.paragraphs[-1].paragraph_format.space_after = Pt(0)
    caption(doc, cap)


def code_block(doc, title: str, code: str, size: float = 7.0):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(title)
    r.bold = True
    r.font.size = Pt(9.5)
    r.font.color.rgb = GREY

    for line in code.rstrip("\n").split("\n"):
        q = doc.add_paragraph()
        q.paragraph_format.space_before = Pt(0)
        q.paragraph_format.space_after = Pt(0)
        q.paragraph_format.line_spacing = 1.0
        q.paragraph_format.left_indent = Cm(0.9)
        q.paragraph_format.first_line_indent = Cm(-0.85)
        q.paragraph_format.keep_together = True
        shade(q, "F4F6F8")
        run = q.add_run(line if line else " ")
        run.font.name = "Courier New"
        run._element.rPr.rFonts.set(qn("w:eastAsia"), "Courier New")
        run.font.size = Pt(size)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def table(doc, headers, rows, widths, font_size=9, header_fill="0F5F8A",
          zebra=True, align_center=()):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.autofit = False
    # tanpa tblLayout fixed, Word/LibreOffice mengabaikan lebar kolom
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    t._tbl.tblPr.append(layout)
    tbl_w = OxmlElement("w:tblW")
    tbl_w.set(qn("w:type"), "dxa")
    tbl_w.set(qn("w:w"), str(int(sum(widths) * 567)))
    t._tbl.tblPr.append(tbl_w)
    for i, w in enumerate(widths):
        t.columns[i].width = Cm(w)
    hdr = t.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = ""
        para = hdr[i].paragraphs[0]
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        para.paragraph_format.space_after = Pt(2)
        run = para.add_run(h)
        run.bold = True
        run.font.size = Pt(font_size)
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        shade(hdr[i], header_fill)
        hdr[i].vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    for ri, row in enumerate(rows):
        new_row = t.add_row()
        no_split = OxmlElement("w:cantSplit")
        new_row._tr.get_or_add_trPr().append(no_split)
        cells = new_row.cells
        for ci, val in enumerate(row):
            cells[ci].text = ""
            para = cells[ci].paragraphs[0]
            para.paragraph_format.space_after = Pt(2)
            para.paragraph_format.line_spacing = 1.0
            para.alignment = (WD_ALIGN_PARAGRAPH.CENTER if ci in align_center
                              else WD_ALIGN_PARAGRAPH.LEFT)
            run = para.add_run(str(val))
            run.font.size = Pt(font_size)
            cells[ci].vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            if zebra and ri % 2 == 1:
                shade(cells[ci], "EEF2F5")
    for row in t.rows:
        for ci, w in enumerate(widths):
            row.cells[ci].width = Cm(w)
    # ulangi header di setiap halaman
    tr_pr = t.rows[0]._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)
    # paragraf kosong setelah tabel: tanpa ini paragraf berikutnya menempel
    # pada garis tabel dan kehilangan indentasi saat dirender
    gap = doc.add_paragraph()
    gap.paragraph_format.space_before = Pt(0)
    gap.paragraph_format.space_after = Pt(6)
    gap.paragraph_format.line_spacing = 1.0
    for r in gap.runs:
        r.font.size = Pt(2)
    return t


def spacer(doc, pt: int = 6):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(pt)
    p.paragraph_format.space_before = Pt(0)


# --------------------------------------------------------------------------- #
# Dokumen
# --------------------------------------------------------------------------- #
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
sec.top_margin, sec.bottom_margin = Cm(3.0), Cm(3.0)
sec.left_margin, sec.right_margin = Cm(3.5), Cm(3.0)

normal = doc.styles["Normal"]
normal.font.name = "Times New Roman"
normal.font.size = Pt(11)
normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")

footer_p = sec.footer.paragraphs[0]
footer_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
add_page_number(footer_p)
for r in footer_p.runs:
    r.font.size = Pt(9)
    r.font.name = "Times New Roman"

# ------------------------------- Halaman judul ----------------------------- #
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(60)
r = p.add_run("BAB IV")
r.bold = True
r.font.size = Pt(20)
r.font.color.rgb = ACCENT

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(6)
r = p.add_run("IMPLEMENTASI DAN PENGUJIAN SISTEM")
r.bold = True
r.font.size = Pt(17)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(28)
r = p.add_run("SIBanjirSat")
r.bold = True
r.font.size = Pt(15)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("Sistem Informasi Pemetaan Banjir Berbasis Citra Sentinel-1")
r.font.size = Pt(12)
r.italic = True

spacer(doc, 40)
t = doc.add_table(rows=4, cols=2)
t.alignment = 1
t.autofit = False
labels = [("Disusun oleh", "________________________"),
          ("NIM", "________________________"),
          ("Program Studi", "Teknik Informatika"),
          ("Tanggal", "13 Desember 2026")]
for i, (k, v) in enumerate(labels):
    c0, c1 = t.rows[i].cells
    c0.width, c1.width = Cm(4.0), Cm(7.0)
    for c, txt, bold in ((c0, k, True), (c1, v, False)):
        para = c.paragraphs[0]
        para.paragraph_format.space_after = Pt(4)
        run = para.add_run(txt)
        run.font.size = Pt(11)
        run.bold = bold

doc.add_page_break()

# ============================ 4.1 Lingkungan =============================== #
heading(doc, "4.1  Lingkungan Pengembangan Sistem", 1)
body(doc, "Pengembangan SIBanjirSat dilakukan pada satu mesin lokal tanpa "
          "ketergantungan layanan komputasi awan. Seluruh proses, mulai dari "
          "pra-pemrosesan citra Sentinel-1, pembangunan layer raster, kompilasi "
          "antarmuka, hingga pengujian, dijalankan pada perangkat yang sama. "
          "Spesifikasi perangkat keras yang digunakan ditunjukkan pada Tabel 4.1 "
          "dan perangkat lunak pada Tabel 4.2.")
body(doc, "Konfigurasi ini menjadi batas nyata pengembangan: pengolahan citra "
          "dilakukan satu scene pada satu waktu, dan berkas mentah Sentinel-1 "
          "berukuran sekitar 1-2 GB per scene sehingga penyimpanan menjadi "
          "kendala utama, bukan komputasi.", first_indent=True)

caption(doc, "Tabel 4.1 Spesifikasi Perangkat Keras")
table(doc,
      ["Komponen", "Spesifikasi"],
      [["Prosesor", "Intel Core i5-10310U @ 1,70 GHz (4 inti, 8 thread)"],
       ["Memori (RAM)", "15 GiB"],
       ["Penyimpanan", "SSD 166 GB (17 GB tersedia saat pengujian)"],
       ["Arsitektur", "x86_64"]],
      [4.2, 10.3], font_size=10)

caption(doc, "Tabel 4.2 Spesifikasi Perangkat Lunak")
table(doc,
      ["Perangkat Lunak", "Versi", "Peran dalam Pengembangan"],
      [["Arch Linux", "kernel 7.3.6-zen1-2-zen", "Sistem operasi"],
       ["Python", "3.12.15 (virtual environment, uv)", "Runtime backend dan skrip pengolahan"],
       ["FastAPI", "0.165.1", "Framework REST API"],
       ["Uvicorn", "0.54.0", "Server ASGI"],
       ["rasterio, NumPy", "1.5.2, 2.5.5", "Reprojeksi GeoTIFF dan pembentukan layer"],
       ["Node.js", "24.22.1", "Build frontend"],
       ["React", "18.3.1", "Antarmuka pengguna"],
       ["TypeScript", "5.6.3", "Kontrak tipe data antarmuka"],
       ["Vite", "5.4.11", "Bundler dan server pengembangan"],
       ["Leaflet", "1.9.4", "Peta interaktif"],
       ["QGIS", "3.28.9 LTS", "Verifikasi visual raster"],
       ["Git", "2.56.1", "Kendali versi"],
       ["Chromium", "headless", "Pengujian antarmuka otomatis"]],
      [4.0, 5.2, 5.3], font_size=9.5)

# ================== 4.2 Implementasi Basis Data dan Kode =================== #
heading(doc, "4.2  Implementasi Basis Data dan Kode Program Utama", 1)
body(doc, "SIBanjirSat tidak menggunakan sistem manajemen basis data relasional. "
          "Data disimpan sebagai berkas statis yang dibaca langsung oleh backend: "
          "dua berkas manifest berformat CSV sebagai katalog patch, satu berkas "
          "JSON sebagai penyimpan extent layer, serta berkas PNG untuk raster dan "
          "citra patch. Pilihan ini diambil karena data bersifat tetap, jumlahnya "
          "kecil (200 baris metadata), dan tidak ada operasi tulis dari sisi "
          "pengguna. Backend hanya membaca berkas; tidak ada satu pun endpoint yang "
          "mengubah sumber data.")
body(doc, "Konsekuensinya, istilah tabel pada laporan ini merujuk pada struktur "
          "logis berkas, bukan tabel basis data. Kunci primer direpresentasikan "
          "oleh nilai unik pada kolom image_id, sedangkan relasi antarberkas "
          "dinyatakan melalui pencocokan nilai kolom, bukan melalui foreign key "
          "yang ditegakkan oleh DBMS. Struktur penyimpanan ditunjukkan pada "
          "Tabel 4.3.")

caption(doc, "Tabel 4.3 Struktur Penyimpanan Data")
table(doc,
      ["Berkas", "Peran", "Kolom / Atribut Kunci"],
      [["satelit/manifest.csv",
        "Katalog 100 patch wilayah Demak",
        "image_id (unik), col, row, longitude, latitude, flood_status, "
        "new_flood_frac, darkening_db, water_threshold_db, lima kolom nama berkas citra"],
       ["dataset_flood_images_2025_jakarta_sulawesi/manifest.csv",
        "Katalog patch Jakarta dan Sulawesi Selatan",
        "image_id (unik), province (pembeda wilayah), split, acquisition_date, "
        "darkening_db, new_flood_frac, water_threshold_db"],
       ["backend/layer_bounds.json",
        "Extent geografis setiap layer raster",
        "kunci id layer menuju [[lintang selatan, bujur barat], [lintang utara, bujur timur]]"],
       ["backend/assets/layers/*.png",
        "Raster VV yang ditumpangkan pada peta",
        "satu berkas per layer, dipasangkan dengan entri pada layer_bounds.json"],
       ["satelit/color, grayscale, optical",
        "Citra patch 256 x 256 piksel",
        "nama berkas mengikuti image_id"]],
      [5.0, 3.4, 6.1], font_size=9)

body(doc, "Logika inti backend terpusat pada tiga bagian: agregasi statistik, "
          "penyaringan patch, dan ekspor. Ketiga potongan kode berikut disalin apa "
          "adanya dari berkas implementasi, tanpa disederhanakan, agar dapat "
          "dibandingkan langsung dengan program yang berjalan. Baris yang lebih "
          "panjang dari lebar halaman terlipat dengan indentasi lanjutan; isi dan "
          "urutan baris tidak diubah.")

for title, code in SNIPPETS:
    code_block(doc, title, code)

# ======================= 4.3 Implementasi Antarmuka ======================== #
heading(doc, "4.3  Implementasi Antarmuka Aplikasi", 1)
body(doc, "Antarmuka diimplementasikan sebagai single-page application berbasis "
          "React dan Leaflet, disajikan oleh server yang sama dengan API pada "
          "alamat http://127.0.0.1:8000. Tangkapan layar berikut diambil dari "
          "aplikasi yang benar-benar berjalan, bukan dari rancangan gambar.")

picture(doc, SIB / "screenshot-dashboard.png", 13.6,
        "Gambar 4.1 Tampilan Halaman Dashboard Utama")
body(doc, "Dashboard utama tersusun atas tiga kolom dan satu strip ringkasan. "
          "Fungsi setiap elemen dijelaskan sebagai berikut.")
bullet(doc, "Strip ringkasan (atas) menampilkan jumlah patch tersedia beserta "
            "sebaran kelas: 100 patch, 40 tergenang, 20 parsial, dan 40 "
            "non-tergenang untuk wilayah Demak. Angka berasal dari agregasi "
            "manifest, bukan nilai tetap di antarmuka.")
bullet(doc, "Panel kiri memuat pemilih wilayah, ringkasan dataset per kelas "
            "beserta nilai ΔVV rata-rata, ambang air dalam dB, kontrol layer "
            "raster dengan penggeser transparansi, dan panel filter (pencarian ID, "
            "rentang ΔVV, kelas). Panel ini juga menampilkan peringatan bahwa label "
            "bersifat semi-otomatis dan belum diverifikasi lapangan.")
bullet(doc, "Kolom tengah memuat peta sebaran patch. Tombol Pilih area "
            "mengaktifkan penggambaran persegi untuk menghitung statistik pada area "
            "tertentu; pemilih basemap menyediakan Jalan (OSM), Satelit, dan Gelap; "
            "penggeser Sebelum-Sesudah mengatur komposisi dua raster waktu.")
bullet(doc, "Kolom kanan memuat galeri patch dalam bentuk kartu berisi cuplikan "
            "citra, kelas, ID, dan nilai ΔVV. Tombol Muat 24 lagi menambah hasil "
            "berikutnya tanpa memuat ulang halaman.")
bullet(doc, "Tombol aksi di kanan atas menyediakan Cetak ringkasan, Bagikan "
            "tampilan (menyalin URL berisi keadaan filter), Hitung ulang (POST ke "
            "API), Ekspor CSV, dan Ekspor GeoJSON. Seluruh tombol ini memanggil "
            "endpoint yang benar-benar tersedia.")

picture(doc, SIB / "screenshot-detail-patch.png", 13.6,
        "Gambar 4.2 Tampilan Detail Patch")
body(doc, "Detail patch ditampilkan sebagai dialog di atas dashboard yang "
          "diredupkan, sehingga konteks wilayah tetap terlihat. Dialog memuat ID "
          "patch, koordinat, nomor baris dan kolom grid, kelas hasil klasifikasi, "
          "serta penggeser pembanding citra VV sebelum dan sesudah. Nilai turunan "
          "ditampilkan berpasangan dengan satuannya, misalnya ΔVV 10,84 dB dan "
          "ambang air 49,4 dB, disertai cuplikan perubahan dan citra optik sebagai "
          "pembanding bila tersedia.")

picture(doc, SIB / "screenshot-mobile.png", 7.6,
        "Gambar 4.3 Tampilan Antarmuka pada Layar 390 piksel")
body(doc, "Pada lebar layar 390 piksel, tata letak runtuh menjadi satu kolom: "
          "topbar dipadatkan, tombol aksi membungkus ke baris kedua, statistik "
          "menjadi kisi dua kali dua, dan pemilih wilayah melebar penuh. Pengujian "
          "menunjukkan lebar dokumen sama dengan lebar viewport (390 piksel), "
          "sehingga tidak terjadi penggulungan horizontal.")

# ========================= 4.4 Pengujian Sistem ============================ #
h44 = heading(doc, "4.4  Pengujian Sistem (Black-Box Testing)", 1)
h44.paragraph_format.page_break_before = True
body(doc, "Pengujian fungsional dilakukan dengan metode black-box testing, yaitu "
          "menguji keluaran sistem terhadap masukan tanpa memeriksa struktur kode "
          "internal. Pengujian dijalankan terhadap API dan antarmuka yang aktif "
          "pada http://127.0.0.1:8000. Setiap kasus uji menetapkan masukan, "
          "keluaran yang diharapkan, dan keluaran yang benar-benar diperoleh. "
          "Status dinyatakan Valid apabila keluaran aktual sama dengan yang "
          "diharapkan.")
body(doc, "Kasus uji TC-01 sampai TC-23 menguji lapisan API menggunakan permintaan "
          "HTTP langsung, sedangkan TC-24 sampai TC-29 menguji antarmuka melalui "
          "peramban. Hasil lengkap ditunjukkan pada Tabel 4.4.")

caption(doc, "Tabel 4.4 Hasil Pengujian Fungsional (Black-Box Testing)")
ROWS = [
    ("TC-01", "Memuat daftar wilayah", "GET /api/regions", "3 wilayah", "demak, jakarta, sulawesi", "Valid"),
    ("TC-02", "Ringkasan wilayah Demak", "region=demak", "total 100, kelas 40/20/40", "100 patch; 40/20/40; ΔVV 4,88 dB", "Valid"),
    ("TC-03", "Ringkasan wilayah Jakarta", "region=jakarta", "total 48", "48 patch", "Valid"),
    ("TC-04", "Ringkasan wilayah Sulawesi", "region=sulawesi", "total 52", "52 patch", "Valid"),
    ("TC-05", "Filter kelas tergenang", "class=flooded", "hanya kelas flooded", "40 patch, semuanya flooded", "Valid"),
    ("TC-06", "Filter kelas parsial", "class=partially_flooded", "hanya kelas parsial", "20 patch", "Valid"),
    ("TC-07", "Pencarian ID patch", "q=dmk_06912", "patch yang ID-nya memuat string", "7 patch (satu baris grid, tujuh kolom)", "Valid"),
    ("TC-08", "Filter ΔVV minimum", "min_dvv=8", "ΔVV ≥ 8 dB", "7 patch, minimum 8,01 dB", "Valid"),
    ("TC-09", "Filter rentang ΔVV", "min_dvv=3, max_dvv=5", "3 ≤ ΔVV ≤ 5 dB", "14 patch, 3,22-4,94 dB", "Valid"),
    ("TC-10", "Paginasi hasil", "limit=10, offset=20", "10 item mulai urutan ke-20", "total 100; offset 20; 10 item", "Valid"),
    ("TC-11", "Detail patch valid", "dmk_06912_14208", "data patch dan URL citra", "200; flooded; 5 jenis citra", "Valid"),
    ("TC-12", "Detail patch tidak ada", "ID tidak terdaftar", "404", "404", "Valid"),
    ("TC-13", "Kelas tidak valid", "class=banjir", "400", "400", "Valid"),
    ("TC-14", "Wilayah tidak valid", "region=aceh", "400", "400", "Valid"),
    ("TC-15", "Batas paginasi dilampaui", "limit=999", "422 validasi", "422", "Valid"),
    ("TC-16", "Ekspor CSV", "format=csv, demak", "text/csv, seluruh baris", "100 baris data, header 8 kolom", "Valid"),
    ("TC-17", "Ekspor GeoJSON", "format=geojson, jakarta", "FeatureCollection 48 titik", "48 feature", "Valid"),
    ("TC-18", "Format ekspor tidak valid", "format=xlsx", "400", "400", "Valid"),
    ("TC-19", "Perbandingan wilayah", "GET /api/compare", "tiga ringkasan", "demak=100, jakarta=48, sulawesi=52", "Valid"),
    ("TC-20", "Hitung ulang statistik", "POST recompute, demak", "200 dan ringkasan baru", "200; total 100; sensor Sentinel-1 VV", "Valid"),
    ("TC-21", "Statistik area terpilih", "bounds=110.7,-7.1,110.9,-6.95", "subset patch dalam area", "11 patch; 7 tergenang; ΔVV 4,04 dB", "Valid"),
    ("TC-22", "Format bounds salah", "bounds=abc", "400", "400", "Valid"),
    ("TC-23", "Status layanan", "GET /api/health", "ok dan daftar wilayah", "ok; tiga wilayah", "Valid"),
    ("TC-24", "Muat antarmuka utama", "buka http://127.0.0.1:8000", "dashboard dan 100 patch", "100 hasil; 50 kartu awal; tanpa galat JS", "Valid"),
    ("TC-25", "Ganti wilayah di antarmuka", "pilih Jakarta", "48 patch dan URL berubah", "48 patch; ?region=jakarta", "Valid"),
    ("TC-26", "Filter melalui chip kelas", "klik chip Parsial", "20 patch", "20 dari 100", "Valid"),
    ("TC-27", "Dialog detail patch", "klik kartu patch", "dialog dan citra pembanding", "terbuka; 3 citra; penggeser aktif", "Valid"),
    ("TC-28", "Unduh CSV dari antarmuka", "klik Ekspor CSV", "berkas terunduh", "unduhan selesai", "Valid"),
    ("TC-29", "Tampilan layar 390 piksel", "viewport 390 x 844", "tanpa gulir horizontal", "scrollWidth 390 = clientWidth 390", "Valid"),
]
table(doc,
      ["ID", "Skenario Pengujian", "Input Data", "Hasil yang Diharapkan", "Hasil Aktual", "Status"],
      [list(r) for r in ROWS],
      [1.1, 2.5, 4.3, 2.5, 2.9, 1.2],
      font_size=7.6, align_center=(0, 5))

spacer(doc, 10)
body(doc, "Dari 29 kasus uji, seluruhnya menghasilkan keluaran yang sesuai dengan "
          "yang diharapkan sehingga dinyatakan Valid. Tidak ditemukan kegagalan "
          "fungsional pada API maupun antarmuka. Pengujian juga menegaskan perilaku "
          "penanganan masukan yang salah: kelas, wilayah, format ekspor, dan format "
          "bounds yang tidak sah ditolak dengan kode 400, sedangkan nilai paginasi "
          "di luar batas ditolak dengan kode 422.")

heading(doc, "4.4.1  Batasan Pengujian", 2)
body(doc, "Pengujian di atas memverifikasi perilaku fungsional, bukan kebenaran "
          "isi citra. Tiga hal berikut belum tercakup dan perlu dinyatakan secara "
          "terbuka.")
bullet(doc, "Kebenaran klasifikasi belum diuji terhadap kebenaran lapangan. Label "
            "yang digunakan bersifat semi-otomatis dan berstatus belum "
            "diverifikasi, sehingga pengujian hanya membuktikan bahwa sistem "
            "menyajikan label tersebut secara konsisten, bukan bahwa label itu "
            "benar.")
bullet(doc, "Kualitas radiometrik belum diuji. Nilai backscatter yang dipakai "
            "bersifat relatif terhadap DN kuadrat, bukan sigma0 terkalibrasi, dan "
            "scene belum dikoreksi terrain maupun dikoregistrasi. Verifikasi visual "
            "melalui QGIS masih diperlukan sebelum hasil dipublikasikan.")
bullet(doc, "Pengujian beban dan keamanan tidak dilakukan karena sistem dirancang "
            "berjalan lokal, tanpa autentikasi, tanpa basis data, dan tanpa operasi "
            "tulis. Karena tidak ada masukan yang disimpan maupun kueri basis data, "
            "risiko SQL injection tidak berlaku pada arsitektur ini.")

doc.save(OUT)
print(f"OK -> {OUT}")
print(f"paragraf={len(doc.paragraphs)} tabel={len(doc.tables)} gambar={len(doc.inline_shapes)}")