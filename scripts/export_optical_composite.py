#!/usr/bin/env python3
"""Cloud-free true-colour Sentinel-2 composite for every patch footprint.

Method (standard in the literature: Earthscale SCL composite, STURM-Flood,
global S2 cloud-free composites):
  1. query all Sentinel-2 L2A scenes over the footprint for a 24-month window,
  2. read the True-Colour Image (TCI) and the Scene Classification Layer (SCL),
  3. drop pixels whose SCL class is cloud / shadow / snow / saturated,
  4. take the per-pixel MEDIAN of the remaining observations.

A median over many dates removes clouds even where no single scene is clear,
which is why this gives usable imagery for footprints where one-date rendering
failed. Output: dataset_flood_images/optical/{image_id}.png
"""
import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
import requests
from rasterio.warp import transform_bounds
from rasterio.windows import from_bounds
from PIL import Image

STAC = "https://earth-search.aws.element84.com/v1/search"
BAD_SCL = {0, 1, 3, 8, 9, 10, 11}   # nodata, saturated, shadow, clouds, snow
START = "2024-06-01T00:00:00Z"
END = "2025-12-31T00:00:00Z"


def search(lon, lat, d=0.02, max_cloud=70, limit=80):
    p = {
        "collections": ["sentinel-2-l2a"],
        "bbox": [lon - d, lat - d, lon + d, lat + d],
        "datetime": f"{START}/{END}",
        "query": {"eo:cloud_cover": {"lt": max_cloud}},
        "limit": limit,
        "sortby": [{"field": "properties.eo:cloud_cover"}],
    }
    try:
        r = requests.post(STAC, json=p, timeout=60)
        return r.json().get("features", [])
    except Exception:
        return []


def read_win(url, lon, lat, dx, dy, size=256):
    with rasterio.open(url) as s:
        b = transform_bounds("EPSG:4326", s.crs,
                             lon - dx / 2, lat - dy / 2, lon + dx / 2, lat + dy / 2)
        w = from_bounds(*b, s.transform).round_offsets().round_lengths()
        if w.width < 1 or w.height < 1:
            return None
        return s.read(window=w, out_shape=(s.count, size, size))


def one_scene(lon, lat, dx, dy, feature):
    assets = feature["assets"]
    tci = assets.get("visual", {}).get("href")
    scl = assets.get("scl", {}).get("href")
    if not tci or not scl:
        return None
    try:
        rgb = read_win(tci, lon, lat, dx, dy)
        cls = read_win(scl, lon, lat, dx, dy)
    except Exception:
        return None
    if rgb is None or cls is None or rgb.shape[0] < 3:
        return None
    return rgb[:3].transpose(1, 2, 0), cls[0]


def composite(scenes):
    stack, masks = [], []
    for s in scenes:
        if s is None:
            continue
        rgb, cls = s
        ok = ~np.isin(cls, list(BAD_SCL)) & (rgb.max(axis=2) > 0)
        stack.append(rgb)
        masks.append(ok)
    if not stack:
        return None, 0.0
    st = np.stack(stack).astype(np.float32)
    mk = np.stack(masks)
    st[~mk] = np.nan
    valid = np.isfinite(st[..., 0]).mean()
    if valid == 0:
        return None, 0.0
    out = np.nanmedian(st, axis=0)
    out = np.nan_to_num(out, nan=0.0)
    return np.clip(out, 0, 255).astype(np.uint8), float(valid)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="data/metadata/split_manifest.csv")
    ap.add_argument("--patches", default="data/patches")
    ap.add_argument("--out", default="dataset_flood_images/optical")
    ap.add_argument("--split-value", default="train")
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--scenes", type=int, default=40)
    args = ap.parse_args()

    df = pd.read_csv(args.split)
    sub = df[df["split"] == args.split_value]
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    ok, rows = 0, []
    for i, (_, r) in enumerate(sub.iterrows(), 1):
        with rasterio.open(Path(args.patches) / r.filename) as ps:
            dx = abs(ps.res[0]) * ps.width
            dy = abs(ps.res[1]) * ps.height
        lon, lat = float(r.longitude), float(r.latitude)
        feats = search(lon, lat)[: args.scenes]
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            scenes = list(ex.map(lambda f: one_scene(lon, lat, dx, dy, f), feats))
        img, valid = composite(scenes)
        if img is None or valid < 0.25:
            print(f"[low] {r.image_id} valid={valid:.2f} scenes={len(feats)}")
            rows.append(dict(image_id=r.image_id, valid_frac=round(valid, 3),
                             scenes=len(feats), written=False))
            continue
        Image.fromarray(img, "RGB").save(out / f"{r.image_id}.png")
        rows.append(dict(image_id=r.image_id, valid_frac=round(valid, 3),
                         scenes=len(feats), written=True))
        ok += 1
        if i % 10 == 0:
            print(f"  {i}/{len(sub)} ok={ok}")

    pd.DataFrame(rows).to_csv("dataset_flood_images/optical_composite_metrics.csv", index=False)
    print(f"composites {ok}/{len(sub)} -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())