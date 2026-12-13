#!/usr/bin/env python3
"""Balanced, leakage-safe train/test split + sample selection.

- Split TRAIN/TEST by EVENT (province), so neighboring patches from the same
  flood event never straddle the split (prevents spatial leakage).
- Within each split, optionally draw a balanced subsample (target counts per
  class), since raw labels are heavily non-flood dominant.

Usage:
  python make_split.py --metadata data/metadata/metadata.csv \
      --target-flooded 40 --target-partial 20 --target-nonflooded 40 \
      --out data/metadata/split_manifest.csv
"""
import argparse
from pathlib import Path

import pandas as pd


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--metadata", default="data/metadata/metadata.csv")
    ap.add_argument("--target-flooded", type=int, default=40)
    ap.add_argument("--target-partial", type=int, default=20)
    ap.add_argument("--target-nonflooded", type=int, default=40)
    ap.add_argument("--out", default="data/metadata/split_manifest.csv")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    df = pd.read_csv(args.metadata)

    # event-grouped split: hold out whole provinces for test
    provinces = sorted(df["province"].unique())
    # deterministic: last 1/3 of provinces (by name) -> test
    test_provs = set(provinces[::3]) if len(provinces) >= 3 else set()

    def assign(p):
        return "test" if p in test_provs else "train"

    df["split"] = df["province"].apply(assign)

    out_rows = []
    for split, g in df.groupby("split"):
        for cls, target in [("flooded", args.target_flooded),
                            ("partially_flooded", args.target_partial),
                            ("non_flooded", args.target_nonflooded)]:
            pool = g[g["flood_status"] == cls]
            n = min(target, len(pool))
            sample = pool.sample(n=n, random_state=args.seed)
            sample = sample.copy()
            sample["split"] = split
            out_rows.append(sample)

    bal = pd.concat(out_rows, ignore_index=True)
    order = ["image_id", "filename", "province", "flood_status", "split",
             "acquisition_date", "latitude", "longitude", "source_product_id"]
    bal = bal[order]
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    bal.to_csv(out, index=False)

    print("== balanced sample per split ==")
    print(bal.groupby(["split", "flood_status"]).size().to_string())
    print(f"total sampled: {len(bal)} -> {out}")
    print(f"test provinces (event-holdout): {sorted(test_provs)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())