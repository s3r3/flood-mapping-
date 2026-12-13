#!/usr/bin/env python3
"""Generate dataset inventory + preview montage from processed GeoTIFFs.

Usage:
  python report.py --input data/processed --out data/metadata/inventory_report.csv
  python report.py --preview data/processed --out reports/previews.png
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio


def summarize_tifs(root: Path):
    rows = []
    for t in sorted(root.glob("*_dB.tif")):
        with rasterio.open(t) as src:
            rows.append({
                "file": t.name,
                "width": src.width,
                "height": src.height,
                "bands": src.count,
                "crs": src.crs.to_string(),
                "resolution_x": round(src.transform.a, 4),
                "resolution_y": round(abs(src.transform.e), 4),
                "dtype": src.dtypes[0],
                "nodata": src.nodata,
            })
    return pd.DataFrame(rows)


def montage(root: Path, out: Path, cols=4):
    from PIL import Image
    tifs = sorted(root.glob("*_vv_preview.png"))
    if not tifs:
        raise SystemExit("no *_vv_preview.png; run preprocess first")
    imgs = [Image.open(t) for t in tifs]
    w, h = imgs[0].size
    n = len(imgs)
    rows = (n + cols - 1) // cols
    canvas = Image.new("L", (cols * w, rows * h), 0)
    for i, im in enumerate(imgs):
        canvas.paste(im, ((i % cols) * w, (i // cols) * h))
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out)
    print(f"montage -> {out}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="data/processed")
    ap.add_argument("--out", default="data/metadata/inventory_report.csv")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--preview-out", default="reports/previews.png")
    args = ap.parse_args()

    root = Path(args.input)
    if args.preview:
        montage(root, Path(args.preview_out))
        return 0

    df = summarize_tifs(root)
    if df.empty:
        print("no processed tifs")
        return 1
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    print(df.to_string())
    print(f"-> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())