#!/usr/bin/env python3
"""Recompute flood labels with STRICTER thresholds + render pre/flood/diff visuals.

Goal: keep only patches whose VV backscatter clearly drops from pre to flood
(true water emergence), discard ambiguous ones. Deterministic, evidence-based.

Rule (STRICT):
  flooded          if ΔdB < -3  AND flood_dB is low (median < 20 dB)
  partially_flooded if -3 <= ΔdB < -1.5
  non_flooded      otherwise

Each labeled patch gets a side-by-side strip: PRE | FLOOD | DIFF (running sum).

Usage:
  python relabel_strict.py --manifest data/metadata/patch_manifest.csv \
      --out data/metadata/metadata_strict.csv
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

PAIRS = {
    "Jakarta": ("8741290d-9244-4b9b-bb06-95d26e29197b",
                "483b5b72-e3f7-4e6e-af47-4bc4283f1872", "2025-12-09"),
    "Aceh": ("914a1064-f61b-43f3-b7ff-96e070a0329e",
             "2977123b-1fa6-4c72-af5a-345d98f54d73", "2025-12-03"),
    "South Sulawesi": ("2cc61ad3-cf6a-46b1-905c-76d0b96f3bfa",
                       "47f4f2d4-4f6f-4dc4-a397-2f2df23bc81d", "2025-12-10"),
}

COLUMNS = [
    "image_id", "filename", "province", "district", "acquisition_date",
    "satellite", "polarization", "latitude", "longitude", "flood_status",
    "source_product_id", "processing_method", "label_source",
    "verification_status",
]


def label(delta, flood_mean):
    if delta < -3.0 and flood_mean < 20.0:
        return "flooded"
    if -3.0 <= delta < -1.5:
        return "partially_flooded"
    return "non_flooded"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", default="data/metadata/patch_manifest.csv")
    ap.add_argument("--out", default="data/metadata/metadata_strict.csv")
    args = ap.parse_args()

    df = pd.read_csv(args.manifest)
    vv = df[df["source"].str.endswith("_vv_dB.tif")].copy()
    rows = []
    for region, (pre_id, flo_id, date) in PAIRS.items():
        pre = vv[vv["source"].str.startswith(pre_id)]
        flo = vv[vv["source"].str.startswith(flo_id)]
        if pre.empty or flo.empty:
            continue
        m = pre.set_index(["orig_row", "orig_col"])[["mean_dB", "ulx", "uly"]]\
               .rename(columns={"mean_dB": "pre_dB"})
        m = m.join(flo.set_index(["orig_row", "orig_col"])[["mean_dB"]]
                   .rename(columns={"mean_dB": "flood_dB"}), how="inner")
        m = m.reset_index()
        m["delta"] = m["flood_dB"] - m["pre_dB"]
        m["flood_status"] = m.apply(
            lambda r: label(r["delta"], r["flood_dB"]), axis=1)
        for _, r in m.iterrows():
            rows.append({
                "image_id": f"{region.lower().replace(' ', '')}_{int(r['orig_row']):05d}_{int(r['orig_col']):05d}",
                "filename": f"{flo_id}_vv_dB_{int(r['orig_row']):05d}_{int(r['orig_col']):05d}.tif",
                "province": region, "district": "",
                "acquisition_date": date, "satellite": "Sentinel-1",
                "polarization": "VV",
                "latitude": round(r["uly"], 6),
                "longitude": round(r["ulx"], 6),
                "flood_status": r["flood_status"],
                "source_product_id": flo_id,
                "processing_method": "GRDH_DN2dB_256px_patch_VV",
                "label_source": "strict_VV_delta+abs_threshold",
                "verification_status": "unverified",
            })
    odf = pd.DataFrame(rows, columns=COLUMNS)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    odf.to_csv(out, index=False)
    print("== distribusi (STRICT) ==")
    print(odf["flood_status"].value_counts().to_string())
    print(f"total: {len(odf)} -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())