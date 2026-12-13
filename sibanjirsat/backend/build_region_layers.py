"""Export map-aligned Sentinel-1 rasters for the local Leaflet app.

Reprojects rotated source GeoTIFFs to EPSG:3857 before making image overlays;
this avoids stretching a rotated swath into a misleading axis-aligned rectangle.
Run: .venv/bin/python sibanjirsat/backend/build_region_layers.py
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np
import rasterio
from PIL import Image
from rasterio.transform import from_bounds
from rasterio.warp import Resampling, reproject, transform_bounds

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "assets" / "layers"
BOUNDS_FILE = Path(__file__).resolve().parent / "layer_bounds.json"

REGIONS = {
    "demak": {
        "points": ROOT / "satelit/manifest.csv",
        "province": None,
        "pad": 0.04,
        "layers": [("demak-vv", "82c31ab3-fc74-484f-b7df-aa0a5806ad03")],
    },
    "jakarta": {
        "points": ROOT / "data/metadata/metadata.csv",
        "province": "Jakarta",
        "pad": 0.02,
        "layers": [
            ("jakarta-before", "8741290d-9244-4b9b-bb06-95d26e29197b"),
            ("jakarta-after", "483b5b72-e3f7-4e6e-af47-4bc4283f1872"),
        ],
    },
    "sulawesi": {
        "points": ROOT / "data/metadata/metadata.csv",
        "province": "South Sulawesi",
        "pad": 0.04,
        "layers": [("sulawesi-before", "2cc61ad3-cf6a-46b1-905c-76d0b96f3bfa")],
    },
}


def region_bounds(config: dict) -> tuple[float, float, float, float]:
    with config["points"].open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    if config["province"]:
        rows = [row for row in rows if row["province"] == config["province"]]
    lons = [float(row["longitude"]) for row in rows]
    lats = [float(row["latitude"]) for row in rows]
    pad = config["pad"]
    return min(lons) - pad, min(lats) - pad, max(lons) + pad, max(lats) + pad


def render_layer(scene_id: str, geographic_bounds, output: Path, width: int = 1400):
    source = ROOT / "data/processed" / scene_id / f"{scene_id}_vv_dB.tif"
    left, bottom, right, top = geographic_bounds
    x0, y0, x1, y1 = transform_bounds(
        "EPSG:4326", "EPSG:3857", left, bottom, right, top, densify_pts=21)
    height = max(1, round(width * (y1 - y0) / (x1 - x0)))
    dst_transform = from_bounds(x0, y0, x1, y1, width, height)
    data = np.full((height, width), np.nan, dtype=np.float32)
    with rasterio.open(source) as src:
        reproject(
            source=rasterio.band(src, 1),
            destination=data,
            src_transform=src.transform,
            src_crs=src.crs,
            dst_transform=dst_transform,
            dst_crs="EPSG:3857",
            src_nodata=src.nodata,
            dst_nodata=np.nan,
            resampling=Resampling.bilinear,
            num_threads=2,
        )
    valid = data[np.isfinite(data)]
    if valid.size == 0:
        raise ValueError(f"no source pixels intersect the region: {source}")
    low, high = np.percentile(valid, [2, 98])
    if high - low < 1e-6:
        high = low + 1
    valid_mask = np.isfinite(data)
    pixels = np.zeros(data.shape, dtype=np.uint8)
    pixels[valid_mask] = (
        np.clip((data[valid_mask] - low) / (high - low), 0, 1) * 255
    ).astype(np.uint8)
    rgba = np.zeros((*data.shape, 4), dtype=np.uint8)
    rgba[..., 0] = pixels
    rgba[..., 1] = pixels
    rgba[..., 2] = pixels
    rgba[..., 3] = valid_mask.astype(np.uint8) * 255
    Image.fromarray(rgba, mode="RGBA").save(output)
    # ImageOverlay bounds are geographic; image rows were rendered uniformly in Web Mercator.
    return [[bottom, left], [top, right]]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    bounds_by_layer = {}
    for region, config in REGIONS.items():
        bounds = region_bounds(config)
        for layer_id, scene_id in config["layers"]:
            target = OUT / f"{layer_id}.png"
            layer_bounds = render_layer(scene_id, bounds, target)
            bounds_by_layer[layer_id] = layer_bounds
            print(layer_id, target.stat().st_size, layer_bounds)
    BOUNDS_FILE.write_text(json.dumps(bounds_by_layer, indent=2), encoding="utf-8")
    print("wrote", BOUNDS_FILE)


if __name__ == "__main__":
    main()
