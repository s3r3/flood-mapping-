#!/usr/bin/env python3
"""Sentinel-1 GRDH preprocessing: unpack -> VV/VH -> dB -> GeoTIFF + PNG preview.

Keeps each band in its NATIVE CRS (fast, low-memory on modest hardware).
Reprojection to EPSG:4326 is left to QGIS or a later optional step.

Never modifies the raw .zip/.SAFE. Output goes to data/processed/.

Usage:
  python preprocess_sentinel1.py --input data/raw/sentinel1 --out data/processed
"""
import argparse
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
import rasterio
from PIL import Image

# measurement name examples:
#   s1a-iw-grd-vv-20251127t223401-...-001.tiff
#   s1a-iw-grd-vh-20251127t223401-...-002.tiff
POL_RE = re.compile(r"-gr[ds]-(vv|vh)-", re.IGNORECASE)


def to_db(arr: np.ndarray) -> np.ndarray:
    """Squared intensity (DN^2) -> dB. Relative backscatter, NOT absolute sigma0.

    Used for pre/post visual comparison and flood delineation (water = low dB).
    For absolute sigma0, apply SNAP's Calibration operator (see README).
    """
    with np.errstate(divide="ignore", invalid="ignore"):
        db = 10.0 * np.log10(np.clip(arr.astype(np.float32) ** 2, 1.0, None))
    return db


def georeference_from_xml(xml_bytes: bytes):
    """Fit WGS84 affine (col,row)->(lon,lat) from the geolocation grid.

    Sentinel-1 GRD internal tiffs carry no geotransform; the annotation XML
    holds a geolocationGrid that maps pixel/line to lon/lat. We least-squares
    fit a linear affine — accurate for a small AOI (city scale); full terrain
    correction would use SNAP. Returns (Affine, "EPSG:4326").
    """
    import xml.etree.ElementTree as ET
    from rasterio.transform import Affine

    root = ET.fromstring(xml_bytes)
    lst = root.find(".//geolocationGridPointList")
    pts = lst.findall("geolocationGridPoint")
    cols, rows, xs, ys = [], [], [], []
    for pt in pts:
        pix = float(pt.findtext("pixel"))
        line = float(pt.findtext("line"))
        lon = float(pt.findtext("longitude"))
        lat = float(pt.findtext("latitude"))
        cols.append(pix); rows.append(line); xs.append(lon); ys.append(lat)
    n = len(cols)
    A = np.column_stack([cols, rows, np.ones(n)])
    # x = a*col + b*row + c ; y = d*col + e*row + f
    (a, b, c), *_ = np.linalg.lstsq(A, np.array(xs), rcond=None)
    (d, e, f), *_ = np.linalg.lstsq(A, np.array(ys), rcond=None)
    return Affine(a, b, c, d, e, f), "EPSG:4326"


def find_xml(names, pol):
    """Locate annotation/s1a-iw-grd-{pol}-...-001.xml arcname for georef."""
    pattern = re.compile(rf"/annotation/s1a-iw-grd-{pol}-.*\.xml$", re.I)
    for n in names:
        if pattern.search(n):
            return n
    return None


def find_calibration_xml(names, pol):
    pattern = re.compile(rf"/annotation/calibration/calibration-s1a-iw-grd-{pol}-.*\.xml$", re.I)
    for n in names:
        if pattern.search(n):
            return n
    return None


def calibration_lut(xml_bytes: bytes):
    """Parse sigmaNought LUT -> list of (line, cols[], vals[])."""
    import xml.etree.ElementTree as ET
    root = ET.fromstring(xml_bytes)
    vecs = root.findall(".//calibrationVector")
    out = []
    for v in vecs:
        pix = v.find("pixel")
        sn = v.find("sigmaNought")
        line = v.find("line")
        if pix is None or sn is None or line is None:
            continue
        pixels = [float(x) for x in pix.text.split()]
        sigma = [float(x) for x in sn.text.split()]
        out.append((float(line.text), np.asarray(pixels), np.asarray(sigma)))
    return out if out else None


def apply_calibration(dn: np.ndarray, vectors):
    """DN (amplitude) -> sigma0 linear. Nearest vector by line; nearest LUT by col."""
    lines = np.array([v[0] for v in vectors])
    # nearest vector index per output row
    row_anchor = np.abs(lines[:, None] - np.arange(dn.shape[0])[None, :]).argmin(axis=0)
    sigma0 = np.empty_like(dn, dtype=np.float32)
    col_idx = np.arange(dn.shape[1], dtype=np.float32)
    for vi, (_, cols, vals) in enumerate(vectors):
        rows = np.where(row_anchor == vi)[0]
        if rows.size == 0:
            continue
        idx = np.abs(cols[:, None] - col_idx[None, :]).argmin(axis=0)
        cal = vals[idx].astype(np.float32)
        sigma0[rows] = (dn[rows].astype(np.float32) ** 2) * cal[None, :]
    return sigma0


def find_bands(names):
    """Map pol -> arcname for measurement tiffs (VV, VH)."""
    bands = {}
    for n in names:
        if "/measurement/" not in n or not n.endswith(".tiff"):
            continue
        base = n.rsplit("/", 1)[-1]
        m = POL_RE.search(base)
        if m:
            bands.setdefault(m.group(1).lower(), n)
    return bands


def preview(src_path: Path, out_png: Path, max_side=1200):
    """Downsampled 8-bit VV dB preview."""
    with rasterio.open(src_path) as src:
        h, w = src.height, src.width
        factor = max(1, max(h, w) // max_side)
        out_shape = (h // factor, w // factor)
        arr = src.read(1, out_shape=out_shape)  # can be NaN
    valid = arr[np.isfinite(arr)]
    if valid.size == 0:
        return
    lo, hi = np.percentile(valid, [2, 98])
    lo, hi = float(lo), float(hi)
    if hi - lo < 1e-6:
        hi = lo + 1.0
    clipped = np.clip((arr - lo) / (hi - lo), 0, 1)
    img = (clipped * 255).astype(np.uint8)
    Image.fromarray(img).save(out_png)


def process_product(zip_path: Path, out_root: Path):
    base = zip_path.stem
    out_dir = out_root / base
    out_dir.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(zip_path) as z:
        names = z.namelist()
        bands = find_bands(names)
        if not bands:
            print(f"[skip] {base}: no VV/VH measurement found", file=sys.stderr)
            return None

        outs = {}
        for pol, arcname in sorted(bands.items()):
            tif_path = out_dir / f"{base}_{pol}_dB.tif"
            # georeference from matching annotation xml
            xml_arc = find_xml(names, pol)
            transform, crs = None, None
            if xml_arc:
                try:
                    transform, crs = georeference_from_xml(z.read(xml_arc))
                except Exception as e:  # noqa: BLE001
                    print(f"[warn] georef {pol}: {e}", file=sys.stderr)
            with z.open(arcname) as src_f, rasterio.open(src_f) as src:
                kwargs = src.profile.copy()
                kwargs.update(dtype="float32", count=1, nodata=np.nan)
                if transform is not None:
                    kwargs["transform"] = transform
                    kwargs["crs"] = crs
                dn = src.read(1)
                db = to_db(dn)
                with rasterio.open(tif_path, "w", **kwargs) as dst:
                    dst.write(db, 1)
            outs[pol] = tif_path

        vv = outs.get("vv") or next(iter(outs.values()))
        png = out_dir / f"{base}_vv_preview.png"
        preview(vv, png)
        # single-band preview too if no VV
        if "vh" in outs:
            preview(outs["vh"], out_dir / f"{base}_vh_preview.png")
    return outs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="data/raw/sentinel1")
    ap.add_argument("--out", default="data/processed")
    args = ap.parse_args()

    zips = sorted(Path(args.input).glob("*.zip"))
    if not zips:
        print(f"No .zip in {args.input}. Download first.")
        return 1
    ok = 0
    for z in zips:
        try:
            r = process_product(z, Path(args.out))
            if r:
                ok += 1
                print(f"[ok] {z.stem} -> {sorted(r)}")
        except Exception as e:  # noqa: BLE001
            print(f"[FAIL] {z.name}: {e}", file=sys.stderr)
    print(f"processed {ok}/{len(zips)} product(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())