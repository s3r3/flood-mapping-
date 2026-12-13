FLOOD DATASET — Demak / Grobogan–Kudus–Pati, Jawa Tengah, March 2024
====================================================================

100 patches, 256x256 px, ~2.5 km each. EVERY patch has real optical
satellite imagery plus a Sentinel-1 before/after pair.

  before  2024-03-03 22:17   Sentinel-1A IW GRDH (same track)
  after   2024-03-15 22:17   Sentinel-1A IW GRDH 12 days later

folders
  optical/{id}.png        REAL optical satellite imagery (ESRI World Imagery
                          aerial mosaic) — genuine photo, not radar
  color/before/{id}.png   SAR dual-pol false colour, before date
  color/after/{id}.png    SAR dual-pol false colour, after date
  color/change/{id}.png   flood class map (legend below)
  grayscale/{id}.png      VV backscatter, despeckled, after date

Patch id = dmk_<column>_<row>, the pixel offset in the processed Sentinel-1
scene, so each patch can be traced back exactly.

change-map legend (legend_change_map.png)
  grey    nodata / outside swath
  tan     land / unchanged
  navy    water on the AFTER date
  cyan    NEW FLOOD  (VV dropped > 3 dB between the two dates)
  orange  drained    (VV rose > 3 dB)

Method
  SAR: 2x multi-look (20 m) -> Lee 7x7 two passes -> 3x3 median; dual-pol RGB
  is R=VV, G=VH, B=VV-VH with a 2-98% stretch. Class map uses the VV delta
  (>3 dB) with water = VV after below the Otsu threshold of the scene.
  Optical: basemap tiles cropped to the exact patch footprint at ~1.5 m/px
  and resampled to 256 px.

Verified (mean per class, n=100)
  flooded            new-flood 0.586   darkening +4.88 dB
  partially_flooded  new-flood 0.311   darkening +1.11 dB
  non_flooded        new-flood 0.028   darkening -0.53 dB
Class balance: 40 flooded / 20 partially_flooded / 40 non_flooded.
Optical quality gate: all 100 crops have std > 18 and are not water-only.

Limits
  * flood_status here is derived from the SAR VV delta, not from a field survey.
  * Radar has no true colour: color/before and color/after are false-colour.
  * The optical layer is a mosaic (mixed acquisition dates), so it is context
    for what the land looks like, not evidence of water on a specific day.
    Flood evidence is color/change.

Contact sheets: contact_before.png, contact_after.png, contact_change.png
