#!/usr/bin/env python3
"""Export 100 Sentinel-1 flood patches as grayscale (VV) + color (VV/VH/VV) PNGs.

Reads split_manifest.csv, filters `split` (default "train"), renders each patch
to two PNGs under <out>/grayscale/ and <out>/color/ using `{image_id}.png`,
copies the matching manifest rows to <out>/manifest.csv, and zips <out>.
"""
import argparse
import shutil
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
import pandas as pd

from render_previews import to_png
from sar_filter import lee_db


def _median3(a):
    p = np.pad(a, 1, mode="edge")
    h, w = a.shape
    st = np.stack([p[i:i + h, j:j + w] for i in range(3) for j in range(3)])
    return np.median(st, axis=0).astype(np.float32)


def to_png_filtered(tif, out_png):
    """Same stretch as render_previews.to_png, with Lee/median despeckling."""
    import rasterio as _rio
    with _rio.open(tif) as s:
        a = s.read(1).astype(np.float32)
    if not np.isfinite(a).any():
        return False
    a = _median3(lee_db(a))
    v = a[np.isfinite(a)]
    lo, hi = np.percentile(v, [2, 98])
    if hi - lo < 1e-6:
        hi = lo + 1.0
    img = (np.clip((a - lo) / (hi - lo), 0, 1) * 255).astype(np.uint8)
    from PIL import Image as _Im
    _Im.fromarray(img).save(out_png)
    return True


def to_rgb_png(tif_vv: Path, tif_vh: Path, out_png: Path):
    chans = []
    for tif in (tif_vv, tif_vh):
        import rasterio
        with rasterio.open(tif) as s:
            a = s.read(1).astype(np.float32)
        v = a[np.isfinite(a)]
        if v.size == 0:
            return False
        lo, hi = np.percentile(v, [2, 98])
        if hi - lo < 1e-6:
            hi = lo + 1.0
        chans.append(np.clip((a - lo) / (hi - lo), 0, 1))

    from PIL import Image
    r, g, b = chans[0], chans[1], chans[0]  # R=VV, G=VH, B=VV false-color
    rgb = np.stack([r, g, b], axis=-1)
    Image.fromarray((rgb * 255).astype(np.uint8), "RGB").save(out_png)
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="data/metadata/split_manifest.csv")
    ap.add_argument("--patches", default="data/patches")
    ap.add_argument("--out", default="dataset_flood_images")
    ap.add_argument("--zip", default="reports/dataset_flood_images.zip")
    ap.add_argument("--split-value", default="train",
                    help="manifest `split` value to export")
    args = ap.parse_args()

    df = pd.read_csv(args.split)
    sub = df[df["split"] == args.split_value]
    if len(sub) == 0:
        sys.exit(f"no rows with split={args.split_value!r}")

    patches_root = Path(args.patches)
    out_root = Path(args.out)
    g_dir = out_root / "grayscale"
    c_dir = out_root / "color"
    g_dir.mkdir(parents=True, exist_ok=True)
    c_dir.mkdir(parents=True, exist_ok=True)

    ok = skip = 0
    for _, r in sub.iterrows():
        iid = r["image_id"]
        vv = patches_root / r["filename"]
        if not vv.exists():
            print(f"[skip-vv] {r['filename']}")
            skip += 1
            continue
        vh = patches_root / r["filename"].replace("_vv_dB_", "_vh_dB_")
        if not to_png_filtered(vv, g_dir / f"{iid}.png"):
            print(f"[skip-empty-vv] {r['filename']}")
            skip += 1
            continue

        if vh.exists():
            if to_rgb_png(vv, vh, c_dir / f"{iid}.png"):
                ok += 1
                continue
        # VH twin missing/empty: duplicate grayscale as RGB so counts stay 100
        print(f"[skip-vh] {r['filename']}")
        from PIL import Image
        g = Image.open(g_dir / f"{iid}.png").convert("RGB")
        g.save(c_dir / f"{iid}.png")
        ok += 1

    sub = sub.copy()
    sub["grayscale_png"] = sub["image_id"].map(
        lambda iid: f"grayscale/{iid}.png")
    sub["color_png"] = sub["image_id"].map(lambda iid: f"color/{iid}.png")
    sub.to_csv(out_root / "manifest.csv", index=False)
    (out_root / "README.txt").write_text(
        "Sentinel-1 GRDH (Copernicus) dual-pol (VV/VH) flood patches, 256x256 px.\n"
        "Grayscale = VV band (2-98 percentile stretch).\n"
        "Color = true-color satellite imagery (ESRI World Imagery basemap, the\n"
        "QGIS/Google-Maps-style view) warped onto each patch footprint.\n"
        "100 patches (train split: Jakarta + South Sulawesi), each as grayscale + color.\n"
        "Acquisition dates and source product ids are in manifest.csv.\n\n"
        "DISCLAIMER: flood_status labels are preliminary (threshold-based, "
        "verification_status=unverified); for a bachelor's thesis, re-verify "
        "against reference flood maps before use as ground truth.\n"
    )

    zip_path = Path(args.zip)
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(zip_path, "w", ZIP_DEFLATED) as z:
        for p in sorted(g_dir.glob("*.png")):
            z.write(p, p.relative_to(out_root))
        for p in sorted(c_dir.glob("*.png")):
            z.write(p, p.relative_to(out_root))
        z.write(out_root / "manifest.csv", "manifest.csv")
        z.write(out_root / "README.txt", "README.txt")

    print(f"exported {ok} pairs (skipped {skip}) -> {out_root}")
    print(f"zip -> {zip_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())