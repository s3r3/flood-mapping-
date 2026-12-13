#!/usr/bin/env python3
"""Semi-automatic VV-threshold flood candidate (helper, NOT a final label).

Rule: candidate water where VV_dB < threshold AND drops >= delta vs the
co-registered pre-flood scene. Output is a candidate mask/GeoJSON for human
acceptance in QGIS; labels are only recorded after manual review.

Requires paired pre-flood and flood GeoTIFFs from preprocess_sentinel1.py
(same AOI, reprojected to EPSG:4326).

Usage:
  python apply_threshold.py --pre PRE.tif --flood FLOOD.tif \
      --threshold -18 --delta 3 --out data/processed/candidates.geojson
"""
import argparse
from pathlib import Path

import numpy as np
import rasterio
from rasterio.features import shapes
from shapely.geometry import shape, mapping


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pre", required=True)
    ap.add_argument("--flood", required=True)
    ap.add_argument("--threshold", type=float, default=-18.0)
    ap.add_argument("--delta", type=float, default=3.0)
    ap.add_argument("--out", default="data/processed/candidates.geojson")
    args = ap.parse_args()

    with rasterio.open(args.pre) as pre, rasterio.open(args.flood) as fl:
        band = fl.indexes[0]
        pre_arr = pre.read(band).astype(np.float32)
        fl_arr = fl.read(band).astype(np.float32)
        # candidate: flood dark enough, and dropped vs baseline
        mask = (fl_arr < args.threshold) & ((pre_arr - fl_arr) > args.delta)
        transform = fl.transform

    # polygonize connected candidate pixels
    geoms = (
        shape(g) for g, v in shapes(mask.astype(np.uint8), mask=mask,
                                    transform=transform)
    )
    feats = [{"type": "Feature", "properties": {"class": "candidate_flood"},
              "geometry": mapping(g)} for g in geoms if g.area > 1e-6]
    import json
    gj = {"type": "FeatureCollection", "features": feats}
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(gj))
    print(f"{len(feats)} candidate polygons -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())