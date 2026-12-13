#!/usr/bin/env python3
"""Export real optical satellite imagery (ESRI World Imagery) for patches that
actually have coverage at their true coordinates.

Only a subset of footprints has imagery in the public basemap; the rest are
inside areas the basemap never covered (open water / swath edge), so no optical
image can be produced for them. Availability is reported, never faked.
"""
import argparse
import io
import json
import math
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from PIL import Image

ESRI = ("https://server.arcgisonline.com/ArcGIS/rest/services/"
        "World_Imagery/MapServer/tile/{z}/{y}/{x}")
UA = {"User-Agent": "flood-thesis/1.0 (academic)"}


def gpx(lon, lat, z):
    n = 2 ** z
    return ((lon + 180.0) / 360.0 * n,
            (1.0 - np.arcsinh(np.tan(np.radians(lat))) / np.pi) / 2.0 * n)


_CACHE = {}


def fetch(z, x, y):
    """Fetch one basemap tile; cached across patches (neighbours share tiles)."""
    import requests
    key = (z, x, y)
    if key in _CACHE:
        return _CACHE[key]
    arr = None
    try:
        r = requests.get(ESRI.format(z=z, y=y, x=x), headers=UA, timeout=8)
        r.raise_for_status()
        a = np.asarray(Image.open(io.BytesIO(r.content)).convert("RGB"))
        if a.std() > 15:
            arr = a
    except Exception:
        arr = None
    _CACHE[key] = arr
    return arr


def render(lon, lat, dx, dy, size=256, z=17):
    tx0, ty0 = gpx(lon - dx / 2, lat + dy / 2, z)
    tx1, ty1 = gpx(lon + dx / 2, lat - dy / 2, z)
    x0, x1 = int(math.floor(tx0)), int(math.ceil(tx1))
    y0, y1 = int(math.floor(ty0)), int(math.ceil(ty1))
    jobs = [(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)]
    tiles = {}
    with ThreadPoolExecutor(max_workers=8) as ex:
        for (x, y), arr in zip(jobs, ex.map(lambda p: fetch(z, p[0], p[1]), jobs)):
            if arr is not None:
                tiles[(x, y)] = arr
    if not tiles:
        return None
    W, H = (x1 - x0 + 1) * 256, (y1 - y0 + 1) * 256
    mos = np.zeros((H, W, 3), np.uint8)
    for (x, y), arr in tiles.items():
        mos[(y - y0) * 256:(y - y0 + 1) * 256, (x - x0) * 256:(x - x0 + 1) * 256] = arr
    px0 = (tx0 - x0) * 256
    px1 = (tx1 - x0) * 256
    py0 = (ty0 - y0) * 256
    py1 = (ty1 - y0) * 256
    box = (max(int(px0), 0), max(int(py0), 0), min(int(px1), W), min(int(py1), H))
    if box[2] - box[0] < 8 or box[3] - box[1] < 8:
        return None
    return np.asarray(Image.fromarray(mos).crop(box).resize((size, size), Image.LANCZOS))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="data/metadata/split_manifest.csv")
    ap.add_argument("--patches", default="data/patches")
    ap.add_argument("--out", default="dataset_flood_images/optical")
    ap.add_argument("--split-value", default="train")
    args = ap.parse_args()

    df = pd.read_csv(args.split)
    sub = df[df["split"] == args.split_value]
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    got, miss = [], []
    for _, r in sub.iterrows():
        if (out / f"{r.image_id}.png").exists():
            got.append(r.image_id)
            continue
        with rasterio.open(Path(args.patches) / r.filename) as ps:
            dx, dy = abs(ps.res[0]) * ps.width, abs(ps.res[1]) * ps.height
        arr = render(float(r.longitude), float(r.latitude), dx, dy)
        if arr is None:
            miss.append(r.image_id)
            continue
        Image.fromarray(arr, "RGB").save(out / f"{r.image_id}.png")
        got.append(r.image_id)
    Path("dataset_flood_images/optical_available.json").write_text(json.dumps(got))
    print(f"optical written {len(got)} / {len(sub)}; unavailable {len(miss)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())