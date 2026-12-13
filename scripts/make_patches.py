#!/usr/bin/env python3
"""Crop processed *_dB.tif into 256x256 patches + manifest + previews.

Strategy for reaching a well-spread 100+ patch dataset:
  - stride sampling (not sliding window) to avoid near-duplicate neighbors
  - skip patches that are mostly NaN/empty (SAR border)
  - record georef + per-patch stats in a manifest CSV
  - optional --stride to control density

Usage:
  python make_patches.py --input data/processed --out data/patches --size 256
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio


def valid_ratio(patch):
    """fraction of finite pixels (0..1)"""
    if patch.size == 0:
        return 0.0
    return float(np.isfinite(patch).mean())


def make_patches(tif: Path, out_root: Path, size=256, stride=256,
                 min_valid=0.8):
    with rasterio.open(tif) as src:
        h, w = src.height, src.width
        bands = src.count
        crs = src.crs.to_string() if src.crs else "EPSG:4326"
        transform = src.transform
        res = (src.res[0], src.res[1])

    base = tif.stem
    rows_out = []
    n = 0
    for i in range(0, h - size + 1, stride):
        for j in range(0, w - size + 1, stride):
            window = ((i, i + size), (j, j + size))
            with rasterio.open(tif) as src:
                patch = src.read(window=window)
            # patch shape (bands, size, size); use band 0 for validity
            b0 = patch[0].astype(np.float32)
            vr = valid_ratio(b0)
            if vr < min_valid:
                continue
            ulx, uly = rasterio.transform.xy(transform, i, j)
            pid = f"{base}_{i:05d}_{j:05d}"
            tif_out = out_root / f"{pid}.tif"
            profiles = {
                "driver": "GTiff", "width": size, "height": size,
                "count": bands, "dtype": patch.dtype.name, "crs": crs,
                "transform": rasterio.transform.from_origin(
                    ulx, uly, res[0], res[1]),
            }
            with rasterio.open(tif_out, "w", **profiles) as dst:
                dst.write(patch)
            meta = {
                "patch_id": pid, "source": tif.name, "size": size,
                "orig_row": i, "orig_col": j, "ulx": round(ulx, 7),
                "uly": round(uly, 7), "crs": crs, "bands": bands,
                "valid_ratio": round(vr, 4),
                "mean_dB": round(float(np.nanmean(b0)), 2),
                "std_dB": round(float(np.nanstd(b0)), 2),
            }
            (out_root / f"{pid}.json").write_text(json.dumps(meta))
            rows_out.append(meta)
            n += 1
    return rows_out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="data/processed")
    ap.add_argument("--out", default="data/patches")
    ap.add_argument("--size", type=int, default=256)
    ap.add_argument("--stride", type=int, default=256)
    ap.add_argument("--min-valid", type=float, default=0.8)
    args = ap.parse_args()

    in_root = Path(args.input)
    out_root = Path(args.out)
    out_root.mkdir(parents=True, exist_ok=True)

    # processed tifs live in per-product dirs: <uuid>/<uuid>_{vv,vh}_dB.tif
    tifs = sorted(in_root.glob("*/*_dB.tif"))
    if not tifs:
        # flat fallback
        tifs = sorted(in_root.glob("*_dB.tif"))
    if not tifs:
        print(f"No *_dB.tif under {in_root}")
        return 1

    all_rows = []
    for t in tifs:
        try:
            rows = make_patches(t, out_root, args.size, args.stride,
                                args.min_valid)
            all_rows.extend(rows)
            print(f"{t.name}: {len(rows)} patches")
        except Exception as e:  # noqa: BLE001
            print(f"[FAIL] {t.name}: {e}")

    if all_rows:
        manifest = Path("data/metadata/patch_manifest.csv")
        manifest.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(all_rows).to_csv(manifest, index=False)
        print(f"TOTAL {len(all_rows)} patches -> {out_root}")
        print(f"manifest -> {manifest}")
    else:
        print("no patches written")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())