"""Buat halaman presentasi lokal dari INDEN gambar + CSV tabel + peta qgis2web."""
import csv
import html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PRES = ROOT / "reports/presentasi"
INDEX = ROOT / "reports/figures/INDEX.md"
OUT = PRES / "index.html"

rows = []
for raw in INDEX.read_text(encoding="utf-8").splitlines():
    if not raw.startswith("|"):
        continue
    cells = [c.strip() for c in raw.strip("|").split("|")]
    if len(cells) < 6 or not re.match(r"^(Gambar|Tabel)\s", cells[0]):
        continue
    number, caption, chapter, filecell = cells[0], cells[1], cells[2], cells[3]
    match = re.search(r"`([^`]+)`", filecell)
    if not match:
        continue
    rows.append((number, caption, chapter, match.group(1)))

parts = []
for number, caption, chapter, path in rows:
    if number.startswith("Gambar"):
        src = "../figures/" + path.lstrip("./")
        parts.append(
            f'<figure><img src="{html.escape(src)}" alt="{html.escape(caption)}" loading="lazy">'
            f'<figcaption><strong>{html.escape(number)}.</strong> {html.escape(caption)}</figcaption></figure>')
    else:
        csv_path = (ROOT / "reports/figures" / path).resolve()
        with open(csv_path, newline="", encoding="utf-8") as f:
            data = list(csv.reader(f))
        if not data:
            continue
        head, body = data[0], data[1:]
        th = "".join(f"<th>{html.escape(c)}</th>" for c in head)
        trs = "".join("<tr>" + "".join(f"<td>{html.escape(c)}</td>" for c in r) + "</tr>"
                      for r in body)
        parts.append(
            f'<h3 class="table-title">{html.escape(number)}. {html.escape(caption)}</h3>'
            f'<div class="table-wrap"><table><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table></div>')

figures_html = "\n".join(parts)

doc = f"""<!doctype html>
<html lang="id">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Presentasi Project — Pemetaan Banjir Satelit</title>
<style>
:root {{ --fg:#1b2430; --muted:#5b6775; --line:#d9dee5; --accent:#175fa8; --bg:#f6f8fa; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; font:16px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; color:var(--fg); background:var(--bg); }}
header,main,footer {{ max-width:1040px; margin:0 auto; padding:0 20px; }}
header {{ padding:36px 20px 20px; border-bottom:1px solid var(--line); background:#fff; }}
h1 {{ font-size:1.9rem; margin:0 0 8px; }}
h2 {{ margin-top:38px; padding-bottom:6px; border-bottom:2px solid var(--accent); font-size:1.3rem; }}
h3 {{ margin-top:26px; }}
p,li {{ color:var(--fg); }}
.meta {{ color:var(--muted); }}
a {{ color:var(--accent); }}
nav {{ display:flex; flex-wrap:wrap; gap:8px 18px; margin:16px 0; }}
.map {{ width:100%; height:620px; border:1px solid var(--line); background:#fff; }}
figure {{ margin:22px 0; padding:14px; background:#fff; border:1px solid var(--line); border-radius:8px; }}
figure img {{ display:block; max-width:100%; height:auto; margin:0 auto; }}
figcaption {{ margin-top:10px; color:var(--muted); font-size:.92rem; }}
.table-wrap {{ overflow-x:auto; background:#fff; border:1px solid var(--line); }}
table {{ border-collapse:collapse; width:100%; font-size:.88rem; }}
th,td {{ border:1px solid var(--line); padding:7px 9px; text-align:left; }}
th {{ background:#eef3f8; }}
footer {{ padding:28px 20px 44px; color:var(--muted); }}
@media (max-width:640px) {{ .map {{ height:440px; }} }}
</style>
</head>
<body>
<header>
  <h1>Pemetaan Banjir Berbasis Citra Satelit Sentinel-1</h1>
  <p class="meta">Dataset 100 patch 256×256 px — Demak–Grobogan–Kudus–Pati, Maret 2024; validasi lintas lokasi Jakarta–Sulawesi Selatan 2025.</p>
  <p>Metode: filter speckle Lee, log-ratio backscatter VV dB sebelum/sesudah, ambang ≈49,4 dB, pelabelan semi-otomatis (belum diverifikasi lapangan). Kelas: 40 tergenang, 20 parsial, 40 non-tergenang.</p>
  <nav>
    <a href="#peta">Peta interaktif</a> ·
    <a href="#bab2">Bab II</a> ·
    <a href="#bab3">Bab III</a> ·
    <a href="#bab4">Bab IV</a> ·
    <a href="#tabel">Tabel</a> ·
    <a href="#referensi">Referensi</a>
  </nav>
  <p><a href="qgis2web/peta-interaktif/index.html">Buka peta interaktif (halaman penuh)</a></p>
</header>
<main>
<h2 id="peta">Peta interaktif (qgis2web / Leaflet)</h2>
<p class="meta">Layer: VV Demak 15 Mar 2024 + 100 titik patch; VV Jakarta sebelum/sesudah + masker genangan + titik patch. Klik checkbox pada panel layer untuk menampilkan/menyembunyikan.</p>
<iframe class="map" src="qgis2web/peta-interaktif/index.html" title="Peta interaktif pemetaan banjir"></iframe>
<h2 id="bab2">Bab II — Tinjauan Pustaka</h2>
{''.join(p for p in parts if '>Gambar 2' in p or '>Gambar 3' in p and False)}
<h2 id="bab3">Bab III — Analisis dan Perancangan</h2>
{''.join(p for p in parts if '>Gambar 3' in p)}
<h2 id="bab4">Bab IV — Implementasi dan Pengujian</h2>
{''.join(p for p in parts if '>Gambar 4' in p)}
<h2 id="tabel">Tabel</h2>
{''.join(p for p in parts if '<h3 class="table-title">' in p)}
<h2 id="referensi">Referensi jurnal</h2>
<ol>
<li>An uncertainty-aware framework for flood extent and depth mapping from Sentinel-1 SAR — IOPscience (2026). https://iopscience.iop.org/article/10.1088/2515-7620/ae88de</li>
<li>Multi-temporal flood mapping and dynamics in Nepal's Terai (2019–2024) using Sentinel-1 SAR — Remote Sensing Applications: Society and Environment (2026). https://www.sciencedirect.com/science/article/pii/S2352938525004136</li>
<li>Coherent and incoherent change detection for improved flood mapping — Remote Sensing Applications: Society and Environment (2026). https://www.sciencedirect.com/science/article/pii/S2352938526000947</li>
<li>The fully-automatic Sentinel-1 Global Flood Monitoring service — Remote Sensing of Environment (2025). https://www.sciencedirect.com/science/article/pii/S0034425725005127</li>
<li>Evaluasi Komparatif Thresholding dan Machine Learning Pemetaan Banjir Sentinel-1 — JGEL (2026). https://journal.uhamka.ac.id/index.php/jgel/article/view/21675</li>
<li>Rapid Flood Mapping in Surabaya and Gresik using SAR and Optical Satellites — JWL Undip (2026). https://ejournal2.undip.ac.id/index.php/jwl/article/download/26490/pdf</li>
<li>Sentinel-1 Estimated Maximum Flood Extent for Makassar City — JGEET (2026). https://journal.uir.ac.id/index.php/JGEET/article/download/29691/10298</li>
<li>Integrated SAR and Optical Approach for Multi-Temporal Flood Mapping in Bandar Lampung — JES-GI ITERA (2026). https://journal.itera.ac.id/index.php/JES-GI/article/download/2691/784</li>
</ol>
</main>
<footer>
  <p>Buka file ini langsung di browser (file://). Tidak memerlukan server atau internet; peta dan seluruh aset tersimpan lokal.</p>
  <p>Sumber gambar/tabel: <a href="../figures/INDEX.md">reports/figures/INDEX.md</a>. Ekspor peta: qgis2web 5.0 (Leaflet).Label semi-otomatis belum diverifikasi lapangan.</p>
</footer>
</body>
</html>
"""
OUT.write_text(doc, encoding="utf-8")
print("written", OUT, len(rows), "entries")
