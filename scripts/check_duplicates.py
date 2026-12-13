#!/usr/bin/env python3
"""Detect duplicate and overlapping patches across the whole patch set.

Two patches are 'overlapping' if their georeferenced footprints intersect
(beyond a tolerance). Duplicates = identical source + origin.

Usage:
  python check_duplicates.py --patches data/patches --out data/metadata/overlap_report.csv
"""
import argparse
import json
from pathlib import Path

import pandas as pd
from shapely.geometry import box


def load_geoms(patches_root: Path, suffix=".tif"):
    metas = []
    for jf in patches_root.glob("*.json"):
        m = json.loads(jf.read_text())
        # skip non-sidecar
        if "ulx" not in m:
            continue
        res = m.get("res") or [10, 10]
        footprint = box(m["ulx"], m["uly"] - 256 * res[1],
                        m["ulx"] + 256 * res[0], m["uly"])
        metas.append({
            "patch_id": m["patch_id"],
            "source": m["source"],
            "orig_row": m["orig_row"],
            "orig_col": m["orig_col"],
            "footprint": footprint,
        })
    return metas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--patches", default="data/patches/raw")
    ap.add_argument("--out", default="data/metadata/overlap_report.csv")
    args = ap.parse_args()

    metas = load_geoms(Path(args.patches))
    if not metas:
        print("no patch sidecars found")
        return 1

    df = pd.DataFrame(metas)
    # duplicates: same source + origin
    dup = df.duplicated(subset=["source", "orig_row", "orig_col"], keep=False)
    print(f"patches={len(df)} duplicates={int(dup.sum())}")

    # overlapping pairs (all-pairs; fine for <~50k patches)
    rows = []
    n = len(metas)
    for i in range(n):
        for j in range(i + 1, n):
            a, b = metas[i], metas[j]
            if a["footprint"].intersects(b["footprint"]):
                inter = a["footprint"].intersection(b["footprint"]).area
                if inter > 0:
                    rows.append({
                        "patch_a": a["patch_id"], "patch_b": b["patch_id"],
                        "source_a": a["source"], "source_b": b["source"],
                        "overlap_area": round(inter, 2),
                    })
    odf = pd.DataFrame(rows)
    if odf.empty:
        odf = pd.DataFrame(columns=["patch_a","patch_b","source_a","source_b","overlap_area"])
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    odf.to_csv(out, index=False)
    print(f"overlapping pairs={len(odf)} -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())