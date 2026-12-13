#!/usr/bin/env python3
"""Build a 100-patch flood dataset where EVERY patch has real optical imagery.

Event: Banjarmasin / South Kalimantan flood, January 2021.
  before 2021-01-01 22:08   after 2021-01-13 22:08   (same track, 12 days)

For each 256x256 cell over the AOI we compute the SAR VV delta, classify flood,
check whether the public optical basemap actually covers that cell, and keep a
class-balanced 100 cells that have optical. Outputs per patch:

  grayscale/{id}.png   VV after, despeckled
  color/before/{id}.png  SAR dual-pol before
  color/after/{id}.png   SAR dual-pol after
  color/change/{id}.png  flood class map
  optical/{id}.png       REAL optical satellite imagery (basemap crop)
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
from rasterio import Affine
from PIL import Image

from sar_filter import lee_db

ESRI = ("https://server.arcgisonline.com/ArcGIS/rest/services/"
        "World_Imagery/MapServer/tile/{z}/{y}/{x}")
UA = {"User-Agent": "flood-thesis/1.0 (academic)"}
CLASS_COLORS = {0: (60, 60, 60), 1: (200, 180, 130), 2: (20, 60, 140),
                3: (0, 190, 255), 4: (230, 140, 40)}


def median3(a):
    p = np.pad(a, 1, mode="edge")
    h, w = a.shape
    st = np.stack([p[i:i + h, j:j + w] for i in range(3) for j in range(3)])
    return np.median(st, axis=0).astype(np.float32)


def despeckle(a):
    return median3(lee_db(a))


def stretch(a):
    v = a[np.isfinite(a)]
    if v.size == 0:
        return np.zeros_like(a)
    lo, hi = np.percentile(v, [2, 98])
    if hi - lo < 1e-6:
        hi = lo + 1.0
    return np.clip((a - lo) / (hi - lo), 0, 1)


def rgb_dualpol(vv, vh):
    r, g = stretch(vv), stretch(vh)
    b = np.clip(r - 0.75 * g, 0, 1)
    out = np.stack([r, g, b], -1)
    out[~np.isfinite(vv)] = 0
    return (out * 255).astype(np.uint8)


def class_rgb(cls, vv):
    g = stretch(vv)
    base = (np.stack([g, g, g], -1) * 210).astype(np.uint8)
    out = base.copy()
    for k, col in CLASS_COLORS.items():
        sel = cls == k
        out[sel] = (0.35 * base[sel] + 0.65 * np.array(col, np.uint8)).astype(np.uint8)
    return out


def otsu(a, nbins=128):
    v = a[np.isfinite(a)]
    if v.size == 0:
        return 30.0
    lo, hi = np.percentile(v, [1, 99])
    if hi - lo < 1e-6:
        return float(lo)
    hist, edges = np.histogram(np.clip(v, lo, hi), bins=nbins, range=(lo, hi))
    p = hist / hist.sum()
    centers = (edges[:-1] + edges[1:]) / 2
    w0 = np.cumsum(p)
    w1 = 1 - w0
    m0 = np.cumsum(p * centers) / np.maximum(w0, 1e-12)
    m1 = (np.cumsum((p * centers)[::-1])[::-1])
    m1 = (m1 - np.cumsum(p * centers))
    m1 = np.cumsum((p * centers)[::-1])[::-1]
    m1 = m1 / np.maximum(w1, 1e-12)
    var = w0 * w1 * (m0 - m1) ** 2
    return float(centers[int(np.nanargmax(var))])


def gpx(lon, lat, z):
    n = 2 ** z
    return ((lon + 180.0) / 360.0 * n,
            (1.0 - np.arcsinh(np.tan(np.radians(lat))) / np.pi) / 2.0 * n)


_TILES = {}


def fetch(z, x, y):
    import requests
    if (z, x, y) in _TILES:
        return _TILES[(z, x, y)]
    arr = None
    try:
        r = requests.get(ESRI.format(z=z, y=y, x=x), headers=UA, timeout=10)
        r.raise_for_status()
        a = np.asarray(Image.open(io.BytesIO(r.content)).convert("RGB"))
        if a.std() > 18:
            arr = a
    except Exception:
        arr = None
    _TILES[(z, x, y)] = arr
    return arr


def optical_crop(lon, lat, dx, dy, size=256, z=16):
    tx0, ty0 = gpx(lon - dx / 2, lat + dy / 2, z)
    tx1, ty1 = gpx(lon + dx / 2, lat - dy / 2, z)
    x0, x1 = int(math.floor(tx0)), int(math.ceil(tx1))
    y0, y1 = int(math.floor(ty0)), int(math.ceil(ty1))
    jobs = [(x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)]
    with ThreadPoolExecutor(max_workers=6) as ex:
        tiles = dict(zip(jobs, ex.map(lambda p: fetch(z, p[0], p[1]), jobs)))
    if not any(v is not None for v in tiles.values()):
        return None
    W, H = (x1 - x0 + 1) * 256, (y1 - y0 + 1) * 256
    mos = np.zeros((H, W, 3), np.uint8)
    for (x, y), arr in tiles.items():
        if arr is not None:
            mos[(y - y0) * 256:(y - y0 + 1) * 256, (x - x0) * 256:(x - x0 + 1) * 256] = arr
    bx0, bx1 = (tx0 - x0) * 256, (tx1 - x0) * 256
    by0, by1 = (ty0 - y0) * 256, (ty1 - y0) * 256
    box = (max(int(bx0), 0), max(int(by0), 0), min(int(bx1), W), min(int(by1), H))
    if box[2] - box[0] < 16 or box[3] - box[1] < 16:
        return None
    return np.asarray(Image.fromarray(mos).crop(box).resize((size, size), Image.LANCZOS))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--before", required=True)
    ap.add_argument("--after", required=True)
    ap.add_argument("--out", default="dataset_flood_images")
    ap.add_argument("--aoi", default="")
    ap.add_argument("--prefix", default="bjm")
    ap.add_argument("--auto-frac", type=float, default=0.12,
                    help="AUTO AOI: keep blocks whose darkening fraction exceeds this")
    ap.add_argument("--stride", type=int, default=384)
    ap.add_argument("--target", type=int, default=100)
    args = ap.parse_args()

    if args.aoi:
        x0, y0, x1, y1 = [float(v) for v in args.aoi.split(",")]
    else:
        x0, y0, x1, y1 = -180, -90, 180, 90
    out = Path(args.out)
    for d in ("grayscale", "color/before", "color/after", "color/change", "optical"):
        (out / d).mkdir(parents=True, exist_ok=True)

    pre = {pol: rasterio.open(args.before.format(pol=pol)) for pol in ("vv", "vh")}
    post = {pol: rasterio.open(args.after.format(pol=pol)) for pol in ("vv", "vh")}
    S = 256

    def cell(src, col, row):
        w = rasterio.windows.Window(col, row, S, S)
        a = src.read(1, window=w).astype(np.float32)
        return a, rasterio.windows.transform(w, src.transform)

    # water threshold from a decimated overview of the post scene
    ov = post["vv"].read(1, out_shape=(512, 512)).astype(np.float32)
    thr = otsu(median3(lee_db(ov)))
    print("water threshold dB", round(thr, 2))

    if not args.aoi:
        N = 1024
        bb = pre["vv"].read(1, out_shape=(N, N)).astype(np.float32)
        aa = post["vv"].read(1, out_shape=(N, N)).astype(np.float32)
        dd = bb - aa
        bs = 32
        hh, ww = dd.shape
        fr = np.zeros((hh // bs, ww // bs), np.float32)
        for i in range(hh // bs):
            for j in range(ww // bs):
                fr[i, j] = np.nanmean(dd[i * bs:(i + 1) * bs, j * bs:(j + 1) * bs] > 3.0)
        ii, jj = np.where(fr > args.auto_frac)
        t = post["vv"].transform
        lons = t.c + (jj * bs + bs / 2) * (t.a * post["vv"].width / N)
        lats = t.f + (ii * bs + bs / 2) * (t.e * post["vv"].height / N)
        if len(lons) == 0:
            print("auto AOI found no flood cluster; widen --auto-frac")
            return 1
        pad = 0.12
        x0, x1 = float(np.nanmin(lons)) - pad, float(np.nanmax(lons)) + pad
        y0, y1 = float(np.nanmin(lats)) - pad, float(np.nanmax(lats)) + pad
        print(f"auto AOI from {len(lons)} blocks: {x0:.3f},{y0:.3f},{x1:.3f},{y1:.3f}")

    cands = []
    cols = range(0, post["vv"].width - S + 1, args.stride)
    rows = range(0, post["vv"].height - S + 1, args.stride)
    for row in rows:
        for col in cols:
            va_raw, tf = cell(post["vv"], col, row)
            lon, lat = tf.c, tf.f
            if not (x0 <= lon <= x1 and y0 <= lat <= y1):
                continue
            vb_raw, tf2 = cell(pre["vv"], col, row)
            if not (np.isfinite(va_raw).mean() > 0.95 and np.isfinite(vb_raw).mean() > 0.95):
                continue
            vb, va = despeckle(vb_raw), despeckle(va_raw)
            d = vb - va
            new_water = (d > 3.0) & (va < thr)
            frac = float(new_water.mean())
            if frac >= 0.35:
                cls = "flooded"
            elif frac >= 0.10:
                cls = "partially_flooded"
            elif frac < 0.03:
                cls = "non_flooded"
            else:
                continue
            cands.append(dict(col=col, row=row, lon=lon, lat=lat, frac=frac,
                              label=cls, dark=float(np.nanmedian(vb) - np.nanmedian(va))))
    print("candidate cells", len(cands), pd.Series([c["label"] for c in cands]).value_counts().to_dict())

    # keep spatial spread: greedily enforce min distance
    def pick(pool, n, min_deg=0.02):
        out_, taken = [], []
        for c in sorted(pool, key=lambda c: -c["frac"]):
            if all(abs(c["lon"] - t[0]) > min_deg or abs(c["lat"] - t[1]) > min_deg for t in taken):
                out_.append(c)
                taken.append((c["lon"], c["lat"]))
            if len(out_) >= n:
                break
        return out_

    by = {k: [c for c in cands if c["label"] == k] for k in ("flooded", "partially_flooded", "non_flooded")}
    quota = {"flooded": 40, "partially_flooded": 20, "non_flooded": 40}
    chosen, used_ids = [], set()
    for k, n in quota.items():
        got = pick(by[k], n)
        for c in got:
            used_ids.add((c["col"], c["row"]))
        chosen += got
    # top up from any class if a quota could not be met (reported honestly)
    if len(chosen) < args.target:
        rest = [c for k in by for c in by[k] if (c["col"], c["row"]) not in used_ids]
        chosen += pick(rest, args.target - len(chosen))
    print("selected", len(chosen),
          pd.Series([c["label"] for c in chosen]).value_counts().to_dict())

    rows_out = []
    for i, c in enumerate(chosen, 1):
        tf = rasterio.windows.transform(
            rasterio.windows.Window(c["col"], c["row"], S, S), post["vv"].transform)
        dx, dy = abs(tf.a) * S, abs(tf.e) * S
        lon, lat = c["lon"] + dx / 2, c["lat"] - dy / 2  # window top-left -> centre

        opt = optical_crop(lon, lat, dx, dy)
        if opt is None:
            print(f"[no-optical] cell {c['col']},{c['row']}")
            continue

        vb_raw, _ = cell(pre["vv"], c["col"], c["row"])
        vh_b_raw, _ = cell(pre["vh"], c["col"], c["row"])
        va_raw, _ = cell(post["vv"], c["col"], c["row"])
        vh_a_raw, _ = cell(post["vh"], c["col"], c["row"])
        vb, va = despeckle(vb_raw), despeckle(va_raw)
        hb, ha = despeckle(vh_b_raw), despeckle(vh_a_raw)

        cls_arr = np.full(va.shape, 1, np.uint8)
        d = vb - va
        cls_arr[(va < thr)] = 2
        cls_arr[(d > 3.0)] = 3
        cls_arr[(d < -3.0)] = 4

        pid = f"{args.prefix}_{c['col']:05d}_{c['row']:05d}"
        Image.fromarray(rgb_dualpol(vb, hb), "RGB").save(out / "color/before" / f"{pid}.png")
        Image.fromarray(rgb_dualpol(va, ha), "RGB").save(out / "color/after" / f"{pid}.png")
        Image.fromarray(class_rgb(cls_arr, va), "RGB").save(out / "color/change" / f"{pid}.png")
        Image.fromarray((stretch(va) * 255).astype(np.uint8), "L").save(out / "grayscale" / f"{pid}.png")
        Image.fromarray(opt, "RGB").save(out / "optical" / f"{pid}.png")

        rows_out.append(dict(image_id=pid, col=c["col"], row=c["row"],
                             longitude=round(lon, 6), latitude=round(lat, 6),
                             flood_status=c["label"],
                             new_flood_frac=round(c["frac"], 4),
                             darkening_db=round(c["dark"], 2),
                             water_threshold_db=round(thr, 2),
                             optical_png=f"optical/{pid}.png"))
        if i % 10 == 0:
            print(f"  {len(rows_out)} written")
        if len(rows_out) >= args.target:
            break

    pd.DataFrame(rows_out).to_csv(out / "manifest.csv", index=False)
    print(f"dataset written: {len(rows_out)} patches -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())