#!/usr/bin/env python3
"""BEFORE / AFTER / FLOOD-CLASS images from Sentinel-1 pairs (speckle-filtered).

Pairs already on disk (same footprints, different dates):
  Jakarta         before 8741290d (2025-11-27 22:34)  after 483b5b72 (2025-12-09 22:34)
  South Sulawesi  before 2cc61ad3 (2025-11-20 10:17)  after 47f4f2d4 (2025-12-10 21:35)

Single-look SAR is pure speckle, so every band is boxcar-filtered (5x5) before
rendering. Outputs per patch:

  color/before/{id}.png  dual-pol SAR colour, pre-event (contrast-stretched)
  color/after/{id}.png   dual-pol SAR colour, post-event (same mapping)
  color/change/{id}.png  flood class map, directly readable:
                           grey   nodata
                           tan    land (both dates)
                           navy   permanent water
                           cyan   NEW FLOOD  (land -> water)
                           orange water -> land (receded)

Water threshold = Otsu on the smoothed post-event VV histogram.

Usage: python make_before_after.py
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio import Affine
from rasterio.warp import Resampling, reproject
from rasterio.windows import Window
from PIL import Image

from sar_filter import lee_db

PRE = {
    "Jakarta": "data/processed/8741290d-9244-4b9b-bb06-95d26e29197b/8741290d-9244-4b9b-bb06-95d26e29197b_{pol}_dB.tif",
    "South Sulawesi": "data/processed/2cc61ad3-cf6a-46b1-905c-76d0b96f3bfa/2cc61ad3-cf6a-46b1-905c-76d0b96f3bfa_{pol}_dB.tif",
}

CLASS_COLORS = {
    0: (60, 60, 60),      # nodata
    1: (200, 180, 130),   # land
    2: (20, 60, 140),     # permanent water
    3: (0, 190, 255),     # new flood
    4: (230, 140, 40),    # drained
}


def boxcar(a, k=5):
    """NaN-aware boxcar mean via summed-area table."""
    m = np.isfinite(a)
    v = np.where(m, a, 0.0).astype(np.float64)
    w = m.astype(np.float64)
    pad = k // 2
    cs = lambda x: np.pad(x.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    V, W = cs(v), cs(w)
    h, wd = v.shape
    i0 = np.clip(np.arange(h) - pad, 0, h)
    i1 = np.clip(np.arange(h) + pad + 1, 0, h)
    j0 = np.clip(np.arange(wd) - pad, 0, wd)
    j1 = np.clip(np.arange(wd) + pad + 1, 0, wd)
    s = V[np.ix_(i1, j1)] - V[np.ix_(i0, j1)] - V[np.ix_(i1, j0)] + V[np.ix_(i0, j0)]
    n = W[np.ix_(i1, j1)] - W[np.ix_(i0, j1)] - W[np.ix_(i1, j0)] + W[np.ix_(i0, j0)]
    out = np.divide(s, n, out=np.full_like(s, np.nan), where=n > 0)
    return out.astype(np.float32)


def median3(a):
    p = np.pad(a, 1, mode="edge")
    h, w = a.shape
    st = np.stack([p[i:i + h, j:j + w] for i in range(3) for j in range(3)])
    return np.median(st, axis=0).astype(np.float32)


def otsu(a, nbins=128):
    v = a[np.isfinite(a)]
    if v.size == 0:
        return 30.0
    lo, hi = np.percentile(v, [1, 99])
    if hi - lo < 1e-6:
        return float(lo)
    hist, edges = np.histogram(np.clip(v, lo, hi), bins=nbins, range=(lo, hi))
    p = hist.astype(np.float64) / hist.sum()
    w0 = np.cumsum(p)
    w1 = 1 - w0
    centers = (edges[:-1] + edges[1:]) / 2
    mu0 = np.cumsum(p * centers) / np.maximum(w0, 1e-12)
    mu1 = (np.cumsum((p * centers)[::-1])[::-1] - 0)[::-1]
    total = (p * centers).sum()
    mu1 = (total - np.cumsum(p * centers)) / np.maximum(w1, 1e-12)
    var = w0 * w1 * (mu0 - mu1) ** 2
    return float(centers[int(np.nanargmax(var))])


def stretch(a, lo_p=2, hi_p=98):
    v = a[np.isfinite(a)]
    if v.size == 0:
        return np.zeros_like(a)
    lo, hi = np.percentile(v, [lo_p, hi_p])
    if hi - lo < 1e-6:
        hi = lo + 1.0
    return np.clip((a - lo) / (hi - lo), 0, 1)


def rgb_dualpol(vv, vh):
    r = stretch(vv)
    g = stretch(vh)
    b = np.clip(r - 0.75 * g, 0, 1)
    rgb = np.stack([r, g, b], -1)
    rgb[~np.isfinite(vv)] = 0
    return (rgb * 255).astype(np.uint8)


def class_map(vv_b, vv_a, thr, delta=3.0):
    """Flood classes from the VV delta (matches the repo label definition)."""
    out = np.full(vv_a.shape, 0, np.uint8)
    ok = np.isfinite(vv_b) & np.isfinite(vv_a)
    d = np.nan_to_num(vv_b - vv_a, nan=0.0)
    out[ok] = 1                                    # unchanged land
    out[ok & (vv_a < thr)] = 2                     # water on the after date
    out[ok & (d > delta)] = 3                      # darkened -> NEW FLOOD
    out[ok & (d < -delta)] = 4                     # brightened -> drained
    return out


def to_rgb(classes, vv_a):
    """Grey terrain background with flood classes tinted on top."""
    g = stretch(vv_a)
    base = (np.stack([g, g, g], -1) * 210).astype(np.uint8)
    lut = {k: np.array(v, np.uint8) for k, v in CLASS_COLORS.items()}
    out = base.copy()
    for k in (2, 3, 4, 0):
        sel = classes == k
        out[sel] = (0.35 * base[sel] + 0.65 * lut[k]).astype(np.uint8)
    return out


def cut(src, tf, bbox, size=256, margin=2):
    inv = ~src.transform
    l, b, r, t = bbox
    cols, rows = [], []
    for lon, lat in ((l, b), (r, b), (r, t), (l, t)):
        c, rw = inv * (lon, lat)
        cols.append(c)
        rows.append(rw)
    c0 = max(int(np.floor(min(cols))) - margin, 0)
    r0 = max(int(np.floor(min(rows))) - margin, 0)
    c1 = min(int(np.ceil(max(cols))) + margin, src.width)
    r1 = min(int(np.ceil(max(rows))) + margin, src.height)
    if c1 <= c0 or r1 <= r0:
        return None
    win = Window(c0, r0, c1 - c0, r1 - r0)
    arr = src.read(1, window=win).astype(np.float32)
    wt = rasterio.windows.transform(win, src.transform)
    dst = np.full((size, size), np.nan, np.float32)
    reproject(arr, dst, src_transform=wt, src_crs=src.crs,
              dst_transform=tf, dst_crs="EPSG:4326",
              resampling=Resampling.bilinear, src_nodata=np.nan, dst_nodata=np.nan)
    return dst


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="data/metadata/split_manifest.csv")
    ap.add_argument("--patches", default="data/patches")
    ap.add_argument("--out", default="dataset_flood_images/color")
    ap.add_argument("--split-value", default="train")
    ap.add_argument("--metrics", default="dataset_flood_images/before_after_metrics.csv")
    ap.add_argument("--multilook", type=int, default=2,
                    help="2 = 20 m pixels (4x averaged), 1 = native 10 m")
    ap.add_argument("--water-db", type=float, default=35.0,
                    help="VV dB below this counts as water")
    args = ap.parse_args()

    df = pd.read_csv(args.split)
    sub = df[df["split"] == args.split_value]
    if sub.empty:
        sys.exit(f"no rows split={args.split_value!r}")

    for k in ("before", "after", "change"):
        (Path(args.out) / k).mkdir(parents=True, exist_ok=True)

    srcs = {p: {pol: rasterio.open(PRE[p].format(pol=pol)) for pol in ("vv", "vh")}
            for p in PRE}

    rows = []
    for i, (_, r) in enumerate(sub.iterrows(), 1):
        prov = r["province"]
        if prov not in srcs:
            print(f"[skip-prov] {r.image_id} {prov}")
            continue
        with rasterio.open(Path(args.patches) / r.filename) as ps:
            res, wpx, hpx = ps.res, ps.width, ps.height
        # patch affine for South Sulawesi is offset (~6 deg): metadata is the truth
        dx, dy = abs(res[0]) * wpx, abs(res[1]) * hpx
        lon, lat = float(r.longitude), float(r.latitude)
        bbox = [lon - dx / 2, lat - dy / 2, lon + dx / 2, lat + dy / 2]
        n = 256 // max(1, args.multilook)
        tf = Affine(dx / n, 0, bbox[0], 0, -dy / n, bbox[3])

        vv_b = cut(srcs[prov]["vv"], tf, bbox, size=n)
        vh_b = cut(srcs[prov]["vh"], tf, bbox, size=n)
        # the after patch already IS this footprint: just block-average to n x n
        # (its own affine is unreliable, so no georeferencing here)
        def _resize(arr):
            if n == arr.shape[0]:
                return arr.astype(np.float32)
            return np.asarray(Image.fromarray(arr.astype(np.float32), "F").resize(
                (n, n), Image.BOX), dtype=np.float32)
        with rasterio.open(Path(args.patches) / r.filename) as ps:
            vv_a = _resize(ps.read(1))
        with rasterio.open(Path(args.patches) / r.filename.replace("_vv_dB_", "_vh_dB_")) as vs:
            vh_a = _resize(vs.read(1))
        if vv_b is None or vh_b is None or vv_a is None:
            print(f"[no-pre] {r.image_id}")
            continue

        # speckle reduction: Lee (edge preserving) + 3x3 median for residual dots
        vb = median3(lee_db(vv_b)); va = median3(lee_db(vv_a))
        hb = median3(lee_db(vh_b)); ha = median3(lee_db(vh_a))
        thr = args.water_db
        cls = class_map(vb, va, thr)

        up = lambda im, resample: im.resize((256, 256), resample)
        up(Image.fromarray(rgb_dualpol(vb, hb), "RGB"), Image.LANCZOS).save(
            Path(args.out) / "before" / f"{r.image_id}.png")
        up(Image.fromarray(rgb_dualpol(va, ha), "RGB"), Image.LANCZOS).save(
            Path(args.out) / "after" / f"{r.image_id}.png")
        up(Image.fromarray(to_rgb(cls, va), "RGB"), Image.NEAREST).save(
            Path(args.out) / "change" / f"{r.image_id}.png")

        tot = cls.size
        rows.append(dict(
            image_id=r.image_id, province=prov, flood_status=r.flood_status,
            pre_finite=round(float(np.isfinite(vv_b).mean()), 3),
            water_threshold_db=round(thr, 2),
            vv_before_med=round(float(np.nanmedian(vb)), 2),
            vv_after_med=round(float(np.nanmedian(va)), 2),
            darkening_db=round(float(np.nanmedian(vb) - np.nanmedian(va)), 2),
            land_frac=round(float((cls == 1).mean()), 4),
            permanent_water_frac=round(float((cls == 2).mean()), 4),
            new_flood_frac=round(float((cls == 3).mean()), 4),
            drained_frac=round(float((cls == 4).mean()), 4),
            nodata_frac=round(float((cls == 0).mean()), 4),
            new_flood_px=int((cls == 3).sum()),
        ))
        if i % 20 == 0:
            print(f"  {i}/{len(sub)}")

    for d in srcs.values():
        for s in d.values():
            s.close()
    pd.DataFrame(rows).to_csv(args.metrics, index=False)
    print(f"wrote {len(rows)} triples -> {args.out}  metrics -> {args.metrics}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())