# Dataset Collection Guide — Sentinel-1 Flood Mapping (Indonesia)

## 1. Register (free)

1. Open https://dataspace.copernicus.eu/ → **Register**.
2. Confirm email; log in.

## 2. Get credentials as env vars

```bash
export CDSE_USERNAME='you@example.com'
export CDSE_PASSWORD='your-password'
```
Do NOT commit these. Add a `.env` file (gitignored) or export per-session.
2FA: if enabled, the token call needs `totp=<2FA_token>`; the helper
`download_sentinel1.py` uses the password grant (no 2FA) — disable 2FA for the
collection account or extend the script.

## 3. Search (no login needed)

```bash
python scripts/search_sentinel1.py --regions all
```
Writes `data/metadata/acquisitions.csv` (region, event_ref, name, uuid, dates,
s3_path, footprint). Already run: 844 products.

## 4. Pick pairs (pre-flood + during/post-flood)

From the CSV, per region:
- `pre-flood`: an acquisition within ~1–3 months BEFORE the event.
- `during/post-flood`: closest acquisition ON/AFTER event peak.

Jakarta 2025-12-10 example (from inventory):
- pre:  S1A_IW_GRDH_1SDV_20251127T223336… (13 d before)
- post: S1A_IW_GRDH_1SDV_20251209T223335… (1 d before ~ peak)

## 5. Download (login required)

```bash
python scripts/download_sentinel1.py --inventory data/metadata/acquisitions.csv --max N
```
Products arrive as `<uuid>.zip` in `data/raw/sentinel1/`. Each IW GRDH product
is ~1–2 GB (dual-pol). For 100 patches you do NOT need 100 full scenes: ~6–10
scenes (3–5 event sites × pre+post) already yield thousands of patches.

## 6. Process → patch → label

See README quick-start and `scripts/labeling_workflow.md`.

## 7. Download-size guardrails

- Prefer only ONE covering scene per event (GRD IW covers ~250 km swath).
- Reuse the same scene for multiple AOIs when inside its footprint.
- Delete `.zip` after successful preprocessing only if disk is tight
  (`--keep-zips` flag exists; raw is never auto-deleted).

## 8. Alternatives

- Copernicus Browser: manual area + date → "Download" (uses same account).
- ASF Vertex: https://search.asf.alaska.edu/ (Earthdata login; mirrors S1 GRD,
  good fallback if CDSE quotas throttle).