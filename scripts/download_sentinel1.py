#!/usr/bin/env python3
"""Download Sentinel-1 GRDH products from CDSE (OData, OAuth).

Requires a Copernicus Data Space Ecosystem account. Provide credentials either
via environment variables or a local .env (NOT committed):

  export CDSE_USERNAME=you@example.com
  export CDSE_PASSWORD='...'

Usage:
  python download_sentinel1.py \
      --inventory data/metadata/acquisitions.csv \
      --out data/raw/sentinel1 \
      --max 2                 # limit number of downloads this run
"""
import argparse
import os
import sys
import time
from pathlib import Path

import pandas as pd
import requests


def load_env(project_root: Path):
    """Load .env (if present) into os.environ. Never overrides real env vars."""
    env_file = project_root / ".env"
    if not env_file.is_file():
        return
    for line in env_file.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        k, v = k.strip(), v.strip().strip("'\"")
        os.environ.setdefault(k, v)

TOKEN_URL = "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token"
DOWNLOAD = "https://download.dataspace.copernicus.eu/odata/v1/Products({uuid})/$value"


def get_token(username, password):
    resp = requests.post(
        TOKEN_URL,
        data={
            "client_id": "cdse-public",
            "username": username,
            "password": password,
            "grant_type": "password",
        },
        timeout=60,
    )
    resp.raise_for_status()
    return resp.json()["access_token"]


def download(uuid, token, out_dir, expected_size=None, retries=10):
    """Download whole product via curl, verify against expected content length.

    CDSE breaks Range/resume, so we fetch the file whole and compare the byte
    count to the catalogue ContentLength. Partial files are deleted and retried.
    """
    import subprocess

    url = DOWNLOAD.format(uuid=uuid)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{uuid}.zip"

    if out.exists() and expected_size and out.stat().st_size == expected_size:
        print(f"[skip] {out.name} complete")
        return out, False

    for attempt in range(1, retries + 1):
        if out.exists():
            out.unlink()
        try:
            cmd = [
                "curl", "-L", "--fail", "-f",
                "--retry", "5",
                "--retry-delay", "2",
                "--retry-all-errors",
                "--connect-timeout", "30",
                "--max-time", "0",          # no per-attempt cap; rely on retry+connection
                "-H", f"Authorization: Bearer {token}",
                "-o", str(out),
                url,
            ]
            print(f"[downloading] {uuid[:8]}… attempt {attempt}")
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
            size = out.stat().st_size if out.exists() else 0
            if expected_size:
                ok = (r.returncode == 0 and size == expected_size)
            else:
                ok = (r.returncode == 0 and size > 0 and _zip_ok(out))
            if ok:
                print(f"[ok] {out.name} ({size} bytes)")
                return out, True
            print(f"[size-mismatch] attempt {attempt}: got {size}, want {expected_size}", file=sys.stderr)
        except subprocess.TimeoutExpired:
            print(f"[retry {attempt}/{retries}] timeout", file=sys.stderr)
        import time as _t
        _t.sleep(5)
    if out.exists() and out.stat().st_size < (expected_size or out.stat().st_size):
        out.unlink(missing_ok=True)
    return None, False


def _zip_ok(path: Path) -> bool:
    """Cheap validity probe: zip central directory present."""
    import zipfile
    try:
        with zipfile.ZipFile(path) as z:
            bad = z.testzip()
        return bad is None
    except Exception:
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inventory", default="data/metadata/acquisitions.csv")
    ap.add_argument("--out", default="data/raw/sentinel1")
    ap.add_argument("--max", type=int, default=0, help="0 = unlimited")
    ap.add_argument("--keep-zips", action="store_true")
    args = ap.parse_args()

    load_env(Path(__file__).resolve().parent.parent)

    username = os.environ.get("CDSE_USERNAME")
    password = os.environ.get("CDSE_PASSWORD")
    if not username or not password:
        sys.exit(
            "Set CDSE_USERNAME and CDSE_PASSWORD env vars "
            "(see dataset guide: how to register at dataspace.copernicus.eu)."
        )

    df = pd.read_csv(args.inventory)
    token = get_token(username, password)
    print(f"token acquired; {len(df)} candidate products", file=sys.stderr)

    # already-downloaded uuid scan (both .zip and usable .part resume)
    done = {p.stem for p in Path(args.out).glob("*.zip")}

    n = 0
    for _, row in df.iterrows():
        uuid = row["product_uuid"]
        name = row["name"]
        if not isinstance(uuid, str) or uuid in done:
            continue
        # token expires ~30min; refresh per product so long queues never stall
        token = get_token(username, password)
        print(f"[downloading] {name}")
        expected = row.get("content_length")
        try:
            expected = int(expected) if str(expected).isdigit() else None
        except Exception:
            expected = None
        try:
            out, created = download(uuid, token, args.out, expected_size=expected)
            if created:
                n += 1
            if out is None:
                print(f"[FAIL] {name}: menyerah setelah retry", file=sys.stderr)
        except Exception as e:  # noqa: BLE001
            print(f"[FAIL] {name}: {e}", file=sys.stderr)
            continue
        if args.max and n >= args.max:
            break

    print(f"downloaded {n} new product(s) this run")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())