"""Siapkan layer ringan (GeoTIFF + GeoJSON) untuk ekspor qgis2web.

Sumber: raster Demak/Jakarta di data/processed dan titik label di manifest.csv /
metadata.csv. Output dipangkas & diturunkan resolusinya agar ekspor cepat.
"""
import csv
import json
from pathlib import Path

import numpy as np
import rasterio
from rasterio.warp import Resampling

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "reports/presentasi/qgis2web_data"
OUT.mkdir(parents=True, exist_ok=True)

DEMAK = ROOT / "data/processed/82c31ab3-fc74-484f-b7df-aa0a5806ad03/82c31ab3-fc74-484f-b7df-aa0a5806ad03_vv_dB.tif"
JAKARTA_PRE = ROOT / "data/processed/8741290d-9244-4b9b-bb06-95d26e29197b/8741290d-9244-4b9b-bb06-95d26e29197b_vv_dB.tif"
JAKARTA_POST = ROOT / "data/processed/483b5b72-e3f7-4e6e-af47-4bc4283f1872/483b5b72-e3f7-4e6e-af47-4bc4283f1872_vv_dB.tif"
JAKARTA_MASK = ROOT / "data/processed/jakarta_candidate_flood.tif"


def bounds_from_csv(path, lon_col, lat_col, pad=0.04):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    lons = [float(r[lon_col]) for r in rows if r.get(lon_col)]
    lats = [float(r[lat_col]) for r in rows if r.get(lat_col)]
    return (min(lons) - pad, min(lats) - pad, max(lons) + pad, max(lats) + pad)


def crop_to_tif(src_path, dst_name, bounds, size=1024):
    with rasterio.open(src_path) as src:
        # Transform raster tidak north-up (b/d != 0): hitung window dari
        # inverse affine keempat sudut bbox, lalu gabungkan rentangnya.
        inv = ~src.transform
        l, b, r, t = bounds
        corners = [inv * (x, y) for x, y in
                   ((l, b), (l, t), (r, b), (r, t))]
        cols = [c for c, _ in corners]
        rows = [rr for _, rr in corners]
        c0 = max(0, int(np.floor(min(cols))))
        c1 = min(src.width - 1, int(np.ceil(max(cols))))
        r0 = max(0, int(np.floor(min(rows))))
        r1 = min(src.height - 1, int(np.ceil(max(rows))))
        window = rasterio.windows.Window(
            c0, r0, max(c1 - c0 + 1, 1), max(r1 - r0 + 1, 1))
        data = src.read(1, window=window, out_shape=(size, size),
                        resampling=Resampling.bilinear)
        transform = src.window_transform(window) * rasterio.Affine.scale(
            window.width / size, window.height / size)
        profile = src.profile.copy()
        profile.update(width=size, height=size, transform=transform,
                       dtype="float32", nodata=np.nan, count=1, compress="deflate")
        with rasterio.open(OUT / dst_name, "w", **profile) as dst:
            dst.write(data.astype("float32"), 1)
    print("tif", dst_name)


def points_geojson(csv_path, out_name, props, limit=None):
    with open(csv_path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if limit:
        rows = rows[::max(1, len(rows) // limit)]
    feats = []
    for r in rows:
        try:
            lon, lat = float(r["longitude"]), float(r["latitude"])
        except (KeyError, ValueError, TypeError):
            continue
        feats.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [lon, lat]},
            "properties": {k: r.get(k, "") for k in props},
        })
    with open(OUT / out_name, "w", encoding="utf-8") as f:
        json.dump({"type": "FeatureCollection", "features": feats}, f)
    print("geojson", out_name, len(feats))


demak_bounds = bounds_from_csv(
    ROOT / "satelit/manifest.csv", "longitude", "latitude", pad=0.04)
jakarta_bounds = (106.70, -6.35, 106.95, -6.08)
crop_to_tif(DEMAK, "demak_vv_2024_03_15.tif", demak_bounds)
crop_to_tif(JAKARTA_PRE, "jakarta_vv_2025_11_27.tif", jakarta_bounds)
crop_to_tif(JAKARTA_POST, "jakarta_vv_2025_12_09.tif", jakarta_bounds)
crop_to_tif(JAKARTA_MASK, "jakarta_flood_mask.tif", jakarta_bounds)
points_geojson(ROOT / "satelit/manifest.csv", "demak_patch_points.geojson",
               ["image_id", "flood_status", "darkening_db", "new_flood_frac"])
points_geojson(ROOT / "data/metadata/metadata.csv", "jakarta_patch_points.geojson",
               ["image_id", "flood_status", "acquisition_date", "verification_status"], limit=100)
print("done", OUT)
