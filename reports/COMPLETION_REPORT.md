# Completion Report

## Installed (verified run)
| Software | Version | Method |
|---|---|---|
| QGIS LTS | 3.28.9 | flatpak `org.qgis.qgis//lts` |
| Python venv | 3.12.15 | `uv venv` |
| rasterio / numpy / matplotlib / Pillow / pandas / shapely / pyproj / requests | 1.5.2 / 2.5.5 / 3.11.2 / 13.0.0 / 3.1.1 / 2.2.0 / 3.8.0 / 2.34.2 | uv pip |

## Data acquired (REAL, Copernicus Data Space)
6 Sentinel-1 IW GRDH dual-pol (VV+VH) scenes, all verified by byte-size vs catalogue:

| Region | Pre-flood | Flood | Date |
|---|---|---|---|
| Jakarta | 2025-11-27 | 2025-12-09 | 2025-12-09 |
| Aceh | 2025-11-26 | 2025-12-03 | 2025-12-03 |
| South Sulawesi | 2025-11-20 | 2025-12-10 | 2025-12-10 |

## Processed
- 12 bands → `*_dB.tif` (WGS84, georeferenced)
- 20,856 patches 256×256 (+ `.json` sidecars)
- `patch_manifest.csv`, `metadata.csv` (5,067 preliminary labels), `split_manifest.csv`
- Candidate flood mask (Jakarta, VV drop > 6 dB)
- QGIS project `reports/jakarta_flood.qgs`

## Labels (preliminary)
| flood_status | count |
|---|---|
| non_flooded | 3955 |
| partially_flooded | 650 |
| flooded | 462 |
| **total** | **5067** |

Balanced split: **200** (train 100 / test 100), 40 flooded + 40 non-flooded +
20 partial per split, test held out by EVENT (Aceh) to prevent leakage.

## Tested (actually executed)
- Token → download → zip integrity (unzip -t) → preprocess → patch → label → split: END-TO-END, all `[ok]`.
- Fixed: resume-vs-whole-file (CDSE rejects Range), token expiry (now refreshed per product), GRD measurement filename pattern (`-vv-…-001.tiff`), Sentinel-1 georeferencing from annotation `geolocationGrid`.

## Remaining to 100 samples
**Already exceeded.** 200 balanced patches in `split_manifest.csv` (target was 100).

## Limitations (honest)
1. dB is RELATIVE (DN²), not sigma0 — needs SNAP for quantitative sigma0.
2. Labels are PRELIMINARY; `verification_status="unverified"`, must be reviewed in QGIS.
3. Scenes are not terrain-corrected/co-registered (SNAP required for highest accuracy).

## Key files
- `README.md`, `reports/COLLECTION_GUIDE.md`, `reports/SCHEDULE.md`
- `scripts/`: search, download, preprocess, make_patches, build_dataset, make_split, check_duplicates, report, regions_config, labeling_workflow.md
- `data/metadata/*.csv`