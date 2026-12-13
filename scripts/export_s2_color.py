#!/usr/bin/env python3
"""Render Sentinel-2 true-color (visual/TCI) over each flood patch footprint.

Geometry: for each patch raster (EPSG:4326) we compute its bounding box, pick
the lowest-cloud Sentinel-2 L2A COG from AWS (no auth, via GDAL range reads)
whose footprint covers it, and window-read the 10 m TCI + bilinear resample to
256x256. Output dataset_flood_images/s2_color/{image_id}.png.

Usage:
  python export_s2_color.py \
      --inventory /tmp/s2_inventory.json \
      --split data/metadata/split_manifest.csv \
      --patches data/patches \
      --out dataset_flood_images/s2_color
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import rasterio
import rasterio.warp
from rasterio.windows import from_bounds

import pandas as pd
from PIL import Image


def load_inventory(path):
    rows = json.loads(Path(path).read_text())
    # keep only rows with a TCI href
    return [r for r in rows if r.get("tci")]


def footprint(r, patches_root):
    with rasterio.open(patches_root / r.filename) as s:
        b = s.bounds
        return b.left, b.bottom, b.right, b.top


def covers(box, tile_bbox):
    """True if tile_bbox intersects box."""
    tl, tb, tr, tt = tile_bbox
    l, b, r, t = box
    return not (tr < l or tl > r or tt < b or tb > t)


def pick_tile(box, inv):
    cands = [r for r in inv if covers(box, r["bbox"])]
    if not cands:
        return None
    def ckey(r):
        c = r.get("cloud")
        return (c is None, float(c) if c is not None else 999.0)
    cands.sort(key=ckey)
    return cands[0]


def render(tci_href, box, out_png, size=256):
    import os
    os.environ.setdefault("AWS_NO_SIGN_REQUEST", "YES")
    with rasterio.open(tci_href) as s:
        if s.crs and str(s.crs).upper().startswith("EPSG:") and str(s.crs).upper() != "EPSG:4326":
            box_crs = rasterio.warp.transform_bounds("EPSG:4326", s.crs, *box)
        else:
            box_crs = box
        try:
            win = from_bounds(*box_crs, s.transform)
        except Exception:
            win = from_bounds(*box, s.transform)
        win = win.round_offsets().round_lengths()
        w, h = int(win.width), int(win.height)
        if w < 1 or h < 1:
            return False
        arr = s.read([1, 2, 3], window=win, out_shape=(3, size, size))
    rgb = arr.transpose(1, 2, 0).astype(np.uint8)
    Image.fromarray(rgb, "RGB").save(out_png)
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inventory", default="/tmp/s2_inventory.json")
    ap.add_argument("--split", default="data/metadata/split_manifest.csv")
    ap.add_argument("--patches", default="data/patches")
    ap.add_argument("--out", default="dataset_flood_images/s2_color")
    ap.add_argument("--split-value", default="train")
    args = ap.parse_args()

    inv = load_inventory(args.inventory)
    if not inv:
        sys.exit("empty inventory")
    df = pd.read_csv(args.split)
    sub = df[df["split"] == args.split_value]
    patches_root = Path(args.patches)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    ok = skip = 0
    for _, r in sub.iterrows():
        box = footprint(r, patches_root)
        tile = pick_tile(box, inv)
        if tile is None:
            print(f"[no-tile] {r.image_id} {r.province}")
            skip += 1
            continue
        out_png = out_dir / f"{r.image_id}.png"
        try:
            if render(tile["tci"], box, out_png):
                ok += 1
            else:
                print(f"[empty] {r.image_id}")
                skip += 1
        except Exception as e:
            print(f"[fail] {r.image_id}: {type(e).__name__} {str(e)[:80]}")
            skip += 1

    print(f"rendered {ok} S2 color PNG (skip {skip}) -> {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())