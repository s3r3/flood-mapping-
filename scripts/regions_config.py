"""Region AOIs + documented flood-event reference windows for candidate queries.

AOI boxes are approximate province bounds (WGS84 lon/lat: min_lon, min_lat,
max_lon, max_lat). event_ref dates are DOCUMENTED events (see reports/ for
sources); they are NOT fabricated acquisition dates — acquisitions are found
by querying the CDSE catalogue inside these windows.

verification_status = "unverified" until imagery is downloaded and visually
confirmed against pre/post pairs.
"""

REGIONS = {
    "Aceh":              {"bbox": (95.0, 2.0, 98.3, 5.9),   "events": ["2025-12-01"]},
    "North Sumatera":     {"bbox": (97.5, 1.0, 100.3, 3.8), "events": ["2025-11-28"]},
    "West Sumatera":      {"bbox": (98.5, -3.3, 101.5, 0.5),"events": ["2025-12-05"]},
    "Riau":               {"bbox": (100.0, -1.0, 104.0, 2.5),"events": ["2025-12-05"]},
    "South Sumatera":     {"bbox": (102.5, -4.8, 106.0, -1.8),"events": ["2025-12-05"]},
    "Jakarta":            {"bbox": (106.4, -6.5, 107.1, -5.9),"events": ["2025-12-10"]},
    "West Java":          {"bbox": (106.5, -7.8, 108.5, -6.0),"events": ["2025-12-10"]},
    "Central Java":       {"bbox": (108.5, -8.3, 111.5, -6.0),"events": ["2025-12-10"]},
    "South Kalimantan":   {"bbox": (114.0, -4.5, 116.5, -1.5),"events": ["2025-12-01"]},
    "South Sulawesi":     {"bbox": (119.0, -7.0, 121.5, -2.5),"events": ["2025-12-10"]},
}

# days before/after the reference event to search for both pre-flood and
# co/post-flood acquisitions
PRE_WINDOW_DAYS = 60   # look back for pre-flood baseline
POST_WINDOW_DAYS = 30  # look ahead for during/post-flood