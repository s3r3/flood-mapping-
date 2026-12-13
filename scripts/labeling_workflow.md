# Flood Labeling & Validation Workflow

Labels are assigned per-patch into data/metadata/metadata.csv (flood_status:
flooded | non_flooded | partially_flooded). Patches start UNLABELED.

## Procedure (manual, then semi-automatic)

1. **Pre/post pairing** — for each AOI+event, match a pre-flood scene against
   the co-flood scene (scene list: data/metadata/acquisitions.csv).
2. **Visual review in QGIS** — load both VV dB GeoTIFFs; enable a two-band
   false-color or side-by-side map view. Floodwater = smooth, very low dB
   (dark) in VV, contrast against pre-flood baseline.
3. **Rules (anti-false-positive)** — do NOT label every dark pixel as water:
   - terrain shadow / steep slopes (low backscatter, but stable pre/post)
   - permanent water (rivers, lakes, sea): stable in both dates => non_flooded
   - urban areas / roads (dark smooth surfaces can mimic water) — check shape
   - vegetation & rice paddies: may be flooded OR wet-soil; flag partially_flooded
4. **Corroboration** — confirm with independent evidence:
   - official flood reports (BNPB / BPBD / Sentinel Asia activations)
   - optical imagery (Sentinel-2) where cloud-free
   - reference maps (osm water, existing flood masks = VALIDATION ONLY, not labels)
5. **Record** — one row per patch in metadata.csv: flood_status, label_source
   ("manual_qgis" | "semi_auto_threshold+manual"), verification_status
   ("unverified" → "verified" after review).

## Threshold helper (semi-automatic, NEVER a final label)

A simple VV threshold can propose candidates; it must be manually accepted.
Candidate rule (biomasa/urban-safe): water if VV_dB < t and VV decreases
>= d vs the pre-flood scene. Start t=-18 dB, d=3 dB; tune per scene.

pip module candidates are handled in scripts/apply_threshold.py (optional).

## Separation of trainsets

Train/test split MUST group by event (or province), never random across
neighboring patches from the same scene, to avoid leakage.
