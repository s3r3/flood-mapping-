#!/usr/bin/env python3
"""Build final labeled dataset across all regions.

Labels are PRELIMINARY (semi-automatic): VV backscatter change between the
matching pre-flood & flood scene. Manual review required (labeling_workflow.md).

ΔdB = flood_mean - pre_mean  (patch-wise, same row/col, same polarization)
  ΔdB < -5        -> flooded
  -5 <= ΔdB < -3  -> partially_flooded
  else            -> non_flooded

Region/scene map is authoritative (from acquisitions.csv).

Usage:
  python build_dataset.py --manifest data/metadata/patch_manifest.csv \
      --out data/metadata/metadata.csv
"""
import argparse
from pathlib import Path

import pandas as pd

# region -> (pre_scene_uuid, flood_scene_uuid, acquisition_date_YYYY-MM-DD)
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


def label(d):
    if d < -5.0:
        return "flooded"
    if d < -3.0:
        return "partially_flooded"
    return "non_flooded"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", default="data/metadata/patch_manifest.csv")
    ap.add_argument("--out", default="data/metadata/metadata.csv")
    args = ap.parse_args()

    df = pd.read_csv(args.manifest)
    vv = df[df["source"].str.endswith("_vv_dB.tif")].copy()
    rows = []
    for region, (pre_id, flo_id, date) in PAIRS.items():
        pre = vv[vv["source"].str.startswith(pre_id)]
        flo = vv[vv["source"].str.startswith(flo_id)]
        if pre.empty or flo.empty:
            print(f"[skip] {region}: pre={len(pre)} flood={len(flo)}")
            continue
        m = pre.set_index(["orig_row", "orig_col"])[["mean_dB", "ulx", "uly"]]\
               .rename(columns={"mean_dB": "pre_dB"})
        m = m.join(flo.set_index(["orig_row", "orig_col"])[["mean_dB"]]
                   .rename(columns={"mean_dB": "flood_dB"}), how="inner")
        m = m.reset_index()
        m["delta_dB"] = m["flood_dB"] - m["pre_dB"]
        m["flood_status"] = m["delta_dB"].apply(label)
        for _, r in m.iterrows():
            rows.append({
                "image_id": f"{region.lower().replace(' ', '')}_{int(r['orig_row']):05d}_{int(r['orig_col']):05d}",
                "filename": f"{flo_id}_vv_dB_{int(r['orig_row']):05d}_{int(r['orig_col']):05d}.tif",
                "province": region,
                "district": "",
                "acquisition_date": date,
                "satellite": "Sentinel-1",
                "polarization": "VV",
                "latitude": round(r["uly"], 6),
                "longitude": round(r["ulx"], 6),
                "flood_status": r["flood_status"],
                "source_product_id": flo_id,
                "processing_method": "GRDH_DN2dB_256px_patch_VV",
                "label_source": "semi_auto_VV_delta_threshold",
                "verification_status": "unverified",
            })
    odf = pd.DataFrame(rows, columns=COLUMNS)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    odf.to_csv(out, index=False)
    print("== distribusi per region ==")
    print(odf.groupby("province")["flood_status"].value_counts().to_string())
    print("== total ==")
    print(odf["flood_status"].value_counts().to_string())
    print(f"total labeled (preliminary): {len(odf)} -> {out}")


if __name__ == "__main__":
    raise SystemExit(main())