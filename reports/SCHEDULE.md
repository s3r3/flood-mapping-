# Two-Week Collection Schedule

Target: >= 100 validated patches (40 non-flooded, 40 flooded, 20 partial),
geographically/temporally diverse, leakage-safe split by event.

| Day | Task | Output |
|---|---|---|
| 1 | Register CDSE; search all regions; freeze inventory | acquisitions.csv |
| 2 | Select 3–5 event sites (pre+post pairs) | pair shortlist |
| 3 | Download first 2 scenes (max ~4 GB) | raw/sentinel1/*.zip |
| 4 | Preprocess those scenes (dB + EPSG:4326) | processed/*_dB.tif |
| 5 | QGIS visual review of pre/post; shortlist AOIs | candidate AOI list |
| 6 | Download + preprocess remaining pairs | processed/*_dB.tif |
| 7 | Crop 256×256 patches; dedup/overlap report | patches/raw + report |
| 8 | Manual labeling batch 1 (non-flooded baselines) | metadata.csv rows |
| 9 | Manual labeling batch 2 (flooded) + cross-check | metadata.csv rows |
| 10 | Label partially-flooded; optical cross-check | metadata.csv rows |
| 11 | Validation pass (reports + reference masks) | verification_status=verified |
| 12 | Fill gaps toward 100; add provinces | metadata.csv |
| 13 | Event-grouped train/test split manifest | reports/split_manifest.csv |
| 14 | Final report, QGIS layout export, freeze | reports/* |

## Believable load on this hardware
- 8 CPU / 15 GiB / 73 GiB free: process ONE scene at a time (~2–4 min each).
- Sentinel-1 IW GRDH zip ~1–2 GB; keep ≤6 scenes on disk (≈12 GB).
- ESA SNAP optional but NOT installed (heavy, GPU-unused); the dB workflow
  above is sufficient for VV/VH flood mapping.