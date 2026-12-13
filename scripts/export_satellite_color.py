#!/usr/bin/env python3
"""Render true-color (ESRI World Imagery) PNGs over each train patch footprint.

Why ESRI: this is the QGIS/Google-Maps "satellite" basemap look. Sentinel-2
true-color needs ~10 L2A granules and >90% cloud cover in the flood window;
the ESRI basemap is cached aerial/satellite mosaic. For a thesis the imagery is
a visual aid; ground-truth bands remain the Sentinel-1 VV/VH patches.

Usage:
  python export_satellite_color.py \
      --split data/metadata/split_manifest.csv \
      --patches data/patches \
      --out dataset_flood_images/color \
      --cache data/raw/esri_tiles \
      --zoom 16
"""
import argparse
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from PIL import Image

ESRI = (
    "https://server.arcgisonline.com/ArcGIS/rest/services/"
    "World_Imagery/MapServer/tile/{z}/{y}/{x}"
)
UA = {"User-Agent": "flood-thesis-viz/1.0 (academic)"}


def _geo_to_tilepx(lon, lat, z):
    """Fractional Web-Mercator tile coords (x,y in tile units)."""
    lon = np.asarray(lon, dtype=np.float64)
    lat = np.asarray(lat, dtype=np.float64)
    n = 2 ** z
    x = (lon + 180.0) / 360.0 * n
    y = (1.0 - np.arcsinh(np.tan(np.radians(lat))) / np.pi) / 2.0 * n
    return x, y


def _tile_valid(data: bytes) -> bool:
    """Reject ESRI placeholder tiles: real imagery is ~20-60 KB, placeholders ~2.5 KB."""
    if len(data) < 8000:
        return False
    try:
        from PIL import Image
        import io
        a = np.asarray(Image.open(io.BytesIO(data)).convert("RGB"))
    except Exception:
        return False
    return float(a.std()) > 8.0


def fetch_tile(z, x, y, cache: Path):
    p = cache / str(z) / str(x) / f"{y}.jpg"
    if p.exists():
        data = p.read_bytes()
        if _tile_valid(data):
            return p
        p.unlink(missing_ok=True)
    import requests
    p.parent.mkdir(parents=True, exist_ok=True)
    last = None
    for _ in range(5):
        r = requests.get(ESRI.format(z=z, y=y, x=x), headers=UA, timeout=30)
        r.raise_for_status()
        data = r.content
        if _tile_valid(data):
            p.write_bytes(data)
            return p
        last = data
        import time
        time.sleep(0.4)
    # keep last as fallback even if invalid (better than black)
    if last:
        p.write_bytes(last)
        return p
    return None


def render_patch(r, patches_root: Path, z: int, cache: Path, out_png: Path):
    import rasterio
    with rasterio.open(patches_root / r.filename) as s:
        gt = s.transform
        W, H = s.width, s.height
    a, b, c = gt.a, gt.b, gt.c
    d, e, f = gt.d, gt.e, gt.f  # noqa: F841 (d unused; =0)

    # target pixel centers -> lon/lat (affine; b=d=0 for this dataset)
    px = np.arange(W)
    py = np.arange(H)
    lons = c + a * px  # (W,)
    lats = f + e * py  # (H,)

    lon_grid = np.broadcast_to(lons[None, :], (H, W))
    lat_grid = np.broadcast_to(lats[:, None], (H, W))

    tx, ty = _geo_to_tilepx(lon_grid, lat_grid, z)  # fractional tile (H,W)
    gpx = tx * 256.0
    gpy = ty * 256.0

    x0 = int(np.floor(tx.min())) - 1
    x1 = int(np.ceil(tx.max())) + 1
    y0 = int(np.floor(ty.min())) - 1
    y1 = int(np.ceil(ty.max())) + 1

    n = 2 ** z
    x0, x1 = max(0, x0), min(n - 1, x1)
    y0, y1 = max(0, y0), min(n - 1, y1)

    # grab tiles (concurrent, cached)
    jobs = [(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)]
    tiles = {}
    with ThreadPoolExecutor(max_workers=12) as ex:
        futs = {ex.submit(fetch_tile, z, x, y, cache): (x, y) for x, y in jobs}
        for fu in futs:
            x, y = futs[fu]
            try:
                path = fu.result()
            except Exception:
                path = None
            if path:
                tiles[(x, y)] = np.asarray(Image.open(path).convert("RGB"))

    if not tiles:
        return False

    # mosaic in global-pixel space
    Wm = (x1 - x0 + 1) * 256
    Hm = (y1 - y0 + 1) * 256
    mosaic = np.zeros((Hm, Wm, 3), np.uint8)
    for (x, y), img in tiles.items():
        ox = (x - x0) * 256
        oy = (y - y0) * 256
        mosaic[oy:oy + 256, ox:ox + 256] = img

    # bilinear sample at (gpx, gpy) -> local mosaic coords
    sx = gpx - x0 * 256.0
    sy = gpy - y0 * 256.0
    xL = np.floor(sx).astype(int)
    yL = np.floor(sy).astype(int)
    fx = sx - xL
    fy = sy - yL
    xLc = np.clip(xL, 0, Wm - 2)
    yLc = np.clip(yL, 0, Hm - 2)

    def gather(xx, yy):
        return mosaic[yy, xx].astype(np.float32)

    c00 = gather(xLc, yLc)
    c10 = gather(xLc + 1, yLc)
    c01 = gather(xLc, yLc + 1)
    c11 = gather(xLc + 1, yLc + 1)
    fxx = fx[..., None]
    fyy = fy[..., None]
    top = c00 * (1 - fxx) + c10 * fxx
    bot = c01 * (1 - fxx) + c11 * fxx
    rgb = (top * (1 - fyy) + bot * fyy).astype(np.uint8)

    # tiles lacking imagery (edge, nodata) -> fill near-black
    valid = (xL >= 0) & (xL < Wm - 1) & (yL >= 0) & (yL < Hm - 1)
    out = np.zeros((H, W, 3), np.uint8)
    out[valid] = rgb[valid]

    Image.fromarray(out, "RGB").save(out_png)
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="data/metadata/split_manifest.csv")
    ap.add_argument("--patches", default="data/patches")
    ap.add_argument("--out", default="dataset_flood_images/color")
    ap.add_argument("--cache", default="data/raw/esri_tiles")
    ap.add_argument("--split-value", default="train")
    ap.add_argument("--zoom", type=int, default=16)
    args = ap.parse_args()

    df = pd.read_csv(args.split)
    sub = df[df["split"] == args.split_value]
    if sub.empty:
        sys.exit(f"no rows split={args.split_value!r}")

    patches_root = Path(args.patches)
    cache = Path(args.cache)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    ok = fail = 0
    for i, (_, r) in enumerate(sub.iterrows(), 1):
        outp = out_dir / f"{r.image_id}.png"
        try:
            good = render_patch(r, patches_root, args.zoom, cache, outp)
        except Exception as e:
            good = False
            print(f"[fail] {r.image_id}: {e}", file=sys.stderr)
        if good:
            ok += 1
        else:
            fail += 1
        if i % 10 == 0 or i == len(sub):
            print(f"  {i}/{len(sub)} ok={ok} fail={fail}")

    print(f"rendered {ok} true-color PNG (fail {fail}) -> {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())