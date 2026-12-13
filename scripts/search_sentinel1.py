#!/usr/bin/env python3
"""Query the CDSE OData catalogue for Sentinel-1 IW GRDH downloads.

Catalogue search is PUBLIC (no token). Downloads require OAuth and are handled
by download_products.py.

Usage:
  python search_sentinel1.py --regions all --out data/metadata/acquisitions.csv
  python search_sentinel1.py --region Jakarta --days-before 60 --days-after 30
"""
import argparse
import sys
import urllib.parse as up
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from regions_config import REGIONS, PRE_WINDOW_DAYS, POST_WINDOW_DAYS  # noqa: E402

CATALOGUE = "https://catalogue.dataspace.copernicus.eu/odata/v1/Products"


def build_filter(bbox, start, end, product_type="IW_GRDH_1S"):
    """OData filter: collection + area intersect + sensing date + product type."""
    x0, y0, x1, y1 = bbox
    # polygon must be closed (repeat first point)
    poly = f"POLYGON(({x0} {y0},{x1} {y0},{x1} {y1},{x0} {y1},{x0} {y0}))"
    geo = f"OData.CSC.Intersects(area=geography'SRID=4326;{poly}')"
    f = (
        f"Collection/Name eq 'SENTINEL-1' and {geo} "
        f"and ContentDate/Start gt {start} and ContentDate/Start lt {end} "
        f"and Attributes/OData.CSC.StringAttribute/any(att:att/Name eq "
        f"'productType' and att/OData.CSC.StringAttribute/Value eq '{product_type}')"
    )
    return f


def query(bbox, start, end, product_type):
    params = {
        "$filter": build_filter(bbox, start, end, product_type),
        "$orderby": "ContentDate/Start asc",
        "$top": 1000,
    }
    r = requests.get(CATALOGUE, params=params, timeout=60)
    r.raise_for_status()
    return r.json().get("value", [])


def fmt(dt):
    return dt.replace(tzinfo=timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--regions", default="all", help="comma list or 'all'")
    ap.add_argument("--region")
    ap.add_argument("--days-before", type=int, default=PRE_WINDOW_DAYS)
    ap.add_argument("--days-after", type=int, default=POST_WINDOW_DAYS)
    ap.add_argument("--product-type", default="IW_GRDH_1S")
    ap.add_argument("--out", default="data/metadata/acquisitions.csv")
    args = ap.parse_args()

    names = list(REGIONS) if args.regions == "all" else args.regions.split(",")
    if args.region:
        names = [args.region]

    rows = []
    for name in names:
        cfg = REGIONS[name]
        bbox = cfg["bbox"]
        for ev in cfg["events"]:
            ev_dt = datetime.strptime(ev, "%Y-%m-%d").replace(tzinfo=timezone.utc)
            start = fmt(ev_dt - timedelta(days=args.days_before))
            end = fmt(ev_dt + timedelta(days=args.days_after))
            try:
                prods = query(bbox, start, end, args.product_type)
            except Exception as e:  # noqa: BLE001
                print(f"[WARN] {name} {ev}: {e}", file=sys.stderr)
                continue
            for p in prods:
                rows.append({
                    "region": name,
                    "event_ref": ev,
                    "name": p.get("Name"),
                    "product_uuid": p.get("Id"),
                    "acquisition_start": p.get("ContentDate", {}) and p["ContentDate"].get("Start"),
                    "acquisition_end": p.get("ContentDate", {}) and p["ContentDate"].get("End"),
                    "content_length": p.get("ContentLength"),
                    "s3_path": p.get("S3Path"),
                    "footprint": str(p.get("GeoFootprint"))[:200],
                })
            print(f"{name} {ev}: {len(prods)} products", file=sys.stderr)

    if not rows:
        print("No products found.", file=sys.stderr)
        return 1

    df = pd.DataFrame(rows)
    df = df.drop_duplicates(subset=["product_uuid"])
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    print(f"Wrote {len(df)} unique products -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())