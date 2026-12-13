#!/usr/bin/env python3
"""Render Sentinel-1 VV/VH flood patches as perceptually-colored PNGs.

Water (low backscatter, VV < ~30 dB) = dark blue; land/vegetation (mid) =
green/tan; high backscatter (urban/bright) = light yellow. Uses a fixed
per-band linear mapping onto a perceptual colormap, so the same value always
maps to the same color across all 100 patches (no per-patch stretch, unlike
the grayscale export).

Usage:
  python export_water_color.py \
      --split data/metadata/split_manifest.csv \
      --patches data/patches \
      --out dataset_flood_images/color
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from matplotlib import cm
from PIL import Image

# fixed dB -> [0,1] mapping for VV (chosen from dataset 5..95 pct ~ 28..50 dB)
VV_LO, VV_HI = 26.0, 52.0
# combine VV (dominant) and VH (texture) into a colormap index
VH_LO, VH_HI = 22.0, 46.0

# perceptual colormap: 0 = deep water blue -> 0.5 = green -> 1 = light yellow
# use "viridis" (0 dark blue -> 1 yellow); mid ~ teal/green.


def band(tif: Path):
    with rasterio.open(tif) as s:
        a = s.read(1).astype(np.float32)
    return a


def render(vv, vh):
    a = np.nan_to_num(vv, nan=8.0)  # nodata / swath edge -> very low (water-ish)
    b = np.nan_to_num(vh, nan=8.0)
    # primary index from VV; slight VH texture modulation
    t = np.clip((a - VV_LO) / (VV_HI - VV_LO), 0, 1)
    t2 = np.clip((b - VH_LO) / (VH_HI - VH_LO), 0, 1)
    idx = np.clip(0.72 * t + 0.28 * t2, 0, 1)
    # viridis: 0 dark-purple-blue, ~0.35 teal/green, 1 yellow
    rgb = (cm.viridis(idx) if hasattr(cm, "viridis") else cm.get_cmap("viridis")(idx))[..., :3]
    out = (rgb * 255).astype(np.uint8)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="data/metadata/split_manifest.csv")
    ap.add_argument("--patches", default="data/patches")
    ap.add_argument("--out", default="dataset_flood_images/color")
    ap.add_argument("--split-value", default="train")
    args = ap.parse_args()

    df = pd.read_csv(args.split)
    sub = df[df["split"] == args.split_value]
    if sub.empty:
        sys.exit(f"no rows split={args.split_value!r}")

    patches_root = Path(args.patches)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    ok = 0
    for _, r in sub.iterrows():
        vv_p = patches_root / r.filename
        vh_p = patches_root / r.filename.replace("_vv_dB_", "_vh_dB_")
        if not vv_p.exists():
            print(f"[skip] {r.filename}")
            continue
        vv = band(vv_p)
        vh = band(vh_p) if vh_p.exists() else vv.copy()
        rgb = render(vv, vh)
        out_png = out_dir / f"{r.image_id}.png"
        Image.fromarray(rgb, "RGB").save(out_png)
        ok += 1

    print(f"rendered {ok} colored PNG -> {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())