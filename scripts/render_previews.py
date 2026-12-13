#!/usr/bin/env python3
"""Render dataset patches to viewable PNGs + contact sheets.

Reads split_manifest.csv, pulls each patch GeoTIFF from data/patches/, applies a
2-98 percentile stretch, writes PNG into data/previews/{split}/{class}/, and
builds a contact-sheet grid per class.

Usage:
  python render_previews.py --split data/metadata/split_manifest.csv
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from PIL import Image


def to_png(tif: Path, out_png: Path):
    with rasterio.open(tif) as s:
        a = s.read(1).astype(np.float32)
    v = a[np.isfinite(a)]
    if v.size == 0:
        return False
    lo, hi = np.percentile(v, [2, 98])
    if hi - lo < 1e-6:
        hi = lo + 1.0
    clipped = np.clip((a - lo) / (hi - lo), 0, 1)
    img = (clipped * 255).astype(np.uint8)
    Image.fromarray(img).save(out_png)
    return True


def contact_sheet(pngs, out, cols=10, thumb=200):
    n = len(pngs)
    if n == 0:
        return
    rows = (n + cols - 1) // cols
    canvas = Image.new("L", (cols * thumb, rows * thumb), 0)
    for i, p in enumerate(pngs):
        try:
            im = Image.open(p).convert("L").resize((thumb, thumb))
        except Exception:
            continue
        canvas.paste(im, ((i % cols) * thumb, (i // cols) * thumb))
    canvas.save(out)
    print(f"contact sheet -> {out}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="data/metadata/split_manifest.csv")
    ap.add_argument("--patches", default="data/patches")
    ap.add_argument("--out", default="data/previews")
    args = ap.parse_args()

    df = pd.read_csv(args.split)
    patches_root = Path(args.patches)
    out_root = Path(args.out)

    # collect pngs per class for contact sheets
    sheets = {}
    ok = 0
    for _, r in df.iterrows():
        cls = r["flood_status"]
        split = r["split"]
        tif = patches_root / r["filename"]
        if not tif.exists():
            print(f"[skip] {r['filename']}")
            continue
        d = out_root / split / cls
        d.mkdir(parents=True, exist_ok=True)
        png = d / (Path(r["filename"]).stem + ".png")
        if to_png(tif, png):
            ok += 1
            sheets.setdefault((split, cls), []).append(png)

    print(f"rendered {ok} PNG")
    for (split, cls), pngs in sheets.items():
        contact_sheet(sorted(pngs), out_root / f"{split}_{cls}_sheet.png")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())