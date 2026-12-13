#!/usr/bin/env python3
"""Figur laporan dari dataset banjir (satelit/) + raster Demak.

Menulis 14 berkas ke reports/figures/{sampel,statistik,peta,bukti}.
Diagram vektor (7 buah) dan tabel (4 buah) dibuat di luar skrip ini.
Kode keluar 0 hanya bila ke-14 figur benar-benar tertulis.
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import rasterio
from matplotlib import patheffects, patches
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

SATELLIT = ROOT / "satelit"
OUT = ROOT / "reports" / "figures"
MANIFEST = SATELLIT / "manifest.csv"
DEMAK_VV = (ROOT / "data/processed/82c31ab3-fc74-484f-b7df-aa0a5806ad03"
            / "82c31ab3-fc74-484f-b7df-aa0a5806ad03_vv_dB.tif")

CLASS_ORDER = ["flooded", "partially_flooded", "non_flooded"]
CLASS_COLORS = {"flooded": "#1f6feb",
                "partially_flooded": "#e08a1e",
                "non_flooded": "#4b5563"}
CLASS_LABEL = {"flooded": "Banjir",
               "partially_flooded": "Banjir sebagian",
               "non_flooded": "Tidak banjir"}

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.unicode_minus": False,
    "axes.edgecolor": "#374151",
    "axes.labelcolor": "#111827",
    "text.color": "#111827",
    "xtick.color": "#111827",
    "ytick.color": "#111827",
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "savefig.facecolor": "white",
})

WRITTEN: list[str] = []


def _save(fig, rel: str) -> Path:
    path = OUT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"[ok] {path.relative_to(ROOT)}")
    WRITTEN.append(rel)
    return path


def _stretch(a: np.ndarray, lo_p=2, hi_p=98) -> np.ndarray:
    v = a[np.isfinite(a)]
    if v.size == 0:
        return np.zeros_like(a)
    lo, hi = np.percentile(v, [lo_p, hi_p])
    if hi - lo < 1e-6:
        hi = lo + 1.0
    return np.clip((a - lo) / (hi - lo), 0, 1)


def _median3(a: np.ndarray) -> np.ndarray:
    p = np.pad(a, 1, mode="edge")
    h, w = a.shape
    st = np.stack([p[i:i + h, j:j + w] for i in range(3) for j in range(3)])
    return np.median(st, axis=0).astype(np.float32)


def _demak_meta() -> dict:
    """Bounds + GSD raster Demak (satu-satunya sumber skala)."""
    with rasterio.open(DEMAK_VV) as src:
        b, w, h = src.bounds, src.width, src.height
    lat_c = (b.top + b.bottom) / 2.0
    km_per_deg_lon = 111.320 * np.cos(np.radians(lat_c))
    gsd = (b.right - b.left) * km_per_deg_lon * 1000.0 / w
    return {"bounds": b, "width": w, "height": h, "lat_c": lat_c,
            "km_per_deg_lon": km_per_deg_lon, "gsd": gsd}


def _scale_bar(ax, px: int, gsd: float, color="white"):
    """Skala bar sepanjang `px` piksel citra."""
    metres = px * gsd
    label = f"{metres / 1000:.1f} km" if metres >= 1000 else f"{metres:.0f} m"
    x0, x1 = 0.06, 0.06 + 0.32
    y = 0.12
    ax.plot([x0, x1], [y, y], transform=ax.transAxes, lw=3, color=color,
            solid_capstyle="butt")
    ax.text((x0 + x1) / 2, y + 0.035, label, transform=ax.transAxes,
            ha="center", va="bottom", fontsize=9, color=color)


def _load(rel: str) -> np.ndarray:
    return np.asarray(Image.open(SATELLIT / rel).convert("RGB"))


# --------------------------------------------------------------------------- 2.3
def fig_speckle():
    from sar_filter import lee_db

    meta = _demak_meta()
    with rasterio.open(DEMAK_VV) as src:
        win = rasterio.windows.Window(12000, 12000, 256, 256)
        raw = src.read(1, window=win).astype(np.float32)
    lee = lee_db(raw, 7, 1)
    lee_med = _median3(lee)

    fig, axes = plt.subplots(1, 3, figsize=(12, 4.4))
    for ax, arr, sub in zip(axes, (raw, lee, lee_med),
                            ("Citra mentah", "Lee 7×7",
                             "Lee 7×7 + median 3×3")):
        ax.imshow(_stretch(arr), cmap="gray", vmin=0, vmax=1)
        ax.set_title(sub, fontsize=12)
        ax.set_xticks([])
        ax.set_yticks([])
        _scale_bar(ax, 100, meta["gsd"])
    fig.tight_layout()
    _save(fig, "sampel/2-3-speckle-filter.png")


# --------------------------------------------------------------------------- 4.1
def fig_sample_panel():
    df = pd.read_csv(MANIFEST)
    row = df.iloc[0]
    img_id = row["image_id"]
    panels = [(f"color/before/{img_id}.png", "Sebelum (2024-03-03)"),
              (f"color/after/{img_id}.png", "Sesudah (2024-03-15)"),
              (f"color/change/{img_id}.png", "Peta kelas perubahan")]

    fig, axes = plt.subplots(1, 3, figsize=(12, 4.6))
    for ax, (rel, sub) in zip(axes, panels):
        ax.imshow(_load(rel))
        ax.set_title(sub, fontsize=12)
        ax.set_xticks([])
        ax.set_yticks([])
    cls_label = CLASS_LABEL.get(row["flood_status"], row["flood_status"])
    fig.text(0.5, -0.02,
             f"{img_id} — kelas: {cls_label} ({row['flood_status']}), "
             f"new_flood_frac = {row['new_flood_frac']:.4f}, "
             f"darkening_db = {row['darkening_db']:.2f} dB",
             ha="center", fontsize=10, color="#374151")
    fig.tight_layout()
    _save(fig, "sampel/4-1-contoh-patch.png")


# --------------------------------------------------------------------------- 4.5
def fig_contact_grayscale():
    files = sorted((SATELLIT / "grayscale").glob("*.png"))
    if not files:
        raise FileNotFoundError("satelit/grayscale kosong")
    if len(files) != 100:
        raise ValueError(f"grayscale berisi {len(files)} berkas, harus 100")
    thumb, gap, cols = 128, 2, 10
    rows = (len(files) + cols - 1) // cols
    side = cols * thumb + (cols - 1) * gap
    tall = rows * thumb + (rows - 1) * gap
    sheet = Image.new("RGB", (side, tall), (20, 20, 20))
    for i, f in enumerate(files):
        im = Image.open(f).convert("L").resize((thumb, thumb), Image.LANCZOS)
        x = (i % cols) * (thumb + gap)
        y = (i // cols) * (thumb + gap)
        sheet.paste(im.convert("RGB"), (x, y))
    path = OUT / "sampel/4-5-kontak-grayscale.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path)
    print(f"[ok] {path.relative_to(ROOT)} {sheet.size}")
    WRITTEN.append("sampel/4-5-kontak-grayscale.png")


# --------------------------------------------------------------------------- 4.7
def fig_optical_vs_sar():
    df = pd.read_csv(MANIFEST)
    cand = df[(df["optical_available"].astype(bool))
              & df["optical_png"].map(lambda p: (SATELLIT / p).exists())
              & df["after_png"].map(lambda p: (SATELLIT / p).exists())]
    if cand.empty:
        raise FileNotFoundError("tidak ada patch dengan optik + SAR tersedia")
    row = cand.iloc[0]

    fig, axes = plt.subplots(1, 2, figsize=(9, 4.8))
    for ax, rel, sub in zip(
            axes, (row["optical_png"], row["after_png"]),
            ("Citra optik (ESRI World Imagery)",
             "Citra SAR (VV/VH, warna semu)")):
        ax.imshow(_load(rel))
        ax.set_title(sub, fontsize=12)
        ax.set_xticks([])
        ax.set_yticks([])
    fig.text(0.5, -0.02, f"Patch {row['image_id']} — citra optik adalah mozaik "
             "basemap (tanggal campuran), hanya konteks rupa lahan.",
             ha="center", fontsize=9, color="#6b7280")
    fig.tight_layout()
    _save(fig, "sampel/4-7-optik-vs-sar.png")


# --------------------------------------------------------------------------- 4.8
def fig_scale_bar():
    meta = _demak_meta()
    gsd = meta["gsd"]
    px_per_km = 1000.0 / gsd
    img = np.asarray(Image.open(sorted((SATELLIT / "grayscale").glob("*.png"))[0])
                     .convert("L"), np.float32)
    total_km = img.shape[1] * gsd / 1000.0

    fig, ax = plt.subplots(figsize=(7.2, 7.6))
    ax.imshow(img, cmap="gray", vmin=np.percentile(img, 2),
              vmax=np.percentile(img, 98))
    ax.set_xticks([])
    ax.set_yticks([])
    bar_px = px_per_km  # skala bar satu kilometer
    x0 = 0.6 * img.shape[1] - bar_px / 2
    y0 = 0.90 * img.shape[0]
    ax.plot([x0, x0 + bar_px], [y0, y0], lw=5, color="#e08a1e",
            solid_capstyle="butt")
    ax.text(x0 + bar_px / 2, y0 - img.shape[0] * 0.035, "1 km",
            ha="center", va="bottom", fontsize=12, color="#e08a1e",
            path_effects=[patheffects.withStroke(linewidth=3,
                                                 foreground="#111827")])
    ax.set_xlim(-2, img.shape[1] + 2)
    ax.set_ylim(img.shape[0] + 2, -2)
    note = (f"Patch 256×256 piksel — GSD ≈ {gsd:.1f} m/piksel, "
            f"1 km ≈ {px_per_km:.0f} piksel, lebar patch ≈ {total_km:.2f} km")
    if abs(256 * gsd / 1000.0 - 2.5) < 0.5:
        note += " (≈ 2,5 km)"
    fig.text(0.5, -0.01, note, ha="center", fontsize=9, color="#374151")
    fig.tight_layout()
    _save(fig, "sampel/4-8-skala-patch.png")


# --------------------------------------------------------------------------- 4.9
def fig_class_distribution():
    df = pd.read_csv(MANIFEST)
    counts = df["flood_status"].value_counts().reindex(CLASS_ORDER).fillna(0)
    colors = [CLASS_COLORS[c] for c in CLASS_ORDER]
    labels = [CLASS_LABEL[c] for c in CLASS_ORDER]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.6))
    bars = ax1.bar(labels, counts.values, color=colors, edgecolor="white")
    for b, v in zip(bars, counts.values):
        ax1.text(b.get_x() + b.get_width() / 2, v + 0.8, f"{int(v)}",
                 ha="center", fontsize=11)
    ax1.set_ylabel("Jumlah patch")
    ax1.set_ylim(0, max(counts.values) * 1.18)
    ax1.set_title("Distribusi kelas", fontsize=12)
    for s in ("top", "right"):
        ax1.spines[s].set_visible(False)

    ax2.pie(counts.values, labels=labels, colors=colors, autopct="%1.0f%%",
            startangle=90, textprops={"fontsize": 10},
            wedgeprops={"edgecolor": "white", "linewidth": 1.5})
    ax2.set_title("Komposisi kelas", fontsize=12)
    fig.text(0.5, -0.02, f"n = {len(df)} patch; label bersifat semi-otomatis "
             "dan belum diverifikasi lapangan.", ha="center", fontsize=9,
             color="#6b7280")
    fig.tight_layout()
    _save(fig, "statistik/4-9-distribusi-kelas.png")


# -------------------------------------------------------------------------- 4.10
def fig_darkening_hist():
    df = pd.read_csv(MANIFEST)
    fig, ax = plt.subplots(figsize=(9, 5))
    for cls in CLASS_ORDER:
        v = df.loc[df["flood_status"] == cls, "darkening_db"].dropna()
        ax.hist(v, bins=15, range=(-2, 12), alpha=0.6,
                edgecolor="white", color=CLASS_COLORS[cls],
                label=f"{CLASS_LABEL[cls]} (n={len(v)})")
    ax.axvline(3, ls="--", lw=1.4, color="#c0392b")
    ax.annotate("ambang 3 dB (kriteria genangan baru)", xy=(3, 0.92),
                xycoords=("data", "axes fraction"), xytext=(6, 0),
                textcoords="offset points", fontsize=9, color="#c0392b")
    ax.set_xlabel("Penurunan backscatter VV, ΔVV (dB)")
    ax.set_ylabel("Jumlah patch")
    ax.set_xlim(-2, 12)
    ax.legend(frameon=False)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.text(0.5, -0.02, "Label kelas semi-otomatis (ΔVV + ambang air Otsu), "
             "belum diverifikasi lapangan.", ha="center", fontsize=9,
             color="#6b7280")
    fig.tight_layout()
    _save(fig, "statistik/4-10-histogram-dvv.png")


# -------------------------------------------------------------------------- 4.11
def fig_darkening_bar():
    df = pd.read_csv(MANIFEST)
    stats = []
    for cls in CLASS_ORDER:
        v = df.loc[df["flood_status"] == cls, "darkening_db"].dropna()
        stats.append((cls, v.mean(), v.std(ddof=1), len(v)))
        print(f"[mean] {cls}: {v.mean():.2f} ± {v.std(ddof=1):.2f} dB (n={len(v)})")

    fig, ax = plt.subplots(figsize=(8, 5))
    xs = np.arange(len(stats))
    means = [s[1] for s in stats]
    stds = [s[2] for s in stats]
    ax.bar(xs, means, yerr=stds, capsize=6,
           color=[CLASS_COLORS[s[0]] for s in stats], edgecolor="white",
           error_kw={"ecolor": "#374151", "lw": 1.2})
    for x, (_, m, sd, n) in zip(xs, stats):
        ax.text(x, m + sd + 0.25, f"{m:+.2f} ± {sd:.2f} dB\n(n={n})",
                ha="center", fontsize=9)
    ax.axhline(0, lw=1, color="#374151")
    ax.set_xticks(xs)
    ax.set_xticklabels([CLASS_LABEL[s[0]] for s in stats])
    ax.set_ylabel("Rata-rata ΔVV (dB)")
    ax.set_ylim(min(0, min(means) - 2), max(means) + 3)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    _save(fig, "statistik/4-11-rata-rata-dvv.png")


# -------------------------------------------------------------------------- 4.12
def fig_newflood_box():
    df = pd.read_csv(MANIFEST)
    data = [df.loc[df["flood_status"] == c, "new_flood_frac"].dropna().values
            for c in CLASS_ORDER]
    fig, ax = plt.subplots(figsize=(8, 5))
    bp = ax.boxplot(data, patch_artist=True, widths=0.5,
                    medianprops={"color": "#111827", "lw": 1.6},
                    flierprops={"marker": "o", "markersize": 3,
                                "markerfacecolor": "#6b7280",
                                "markeredgecolor": "#6b7280"})
    for patch, cls in zip(bp["boxes"], CLASS_ORDER):
        patch.set_facecolor(CLASS_COLORS[cls])
        patch.set_alpha(0.55)
    rng = np.random.default_rng(7)
    for i, vals in enumerate(data, start=1):
        ax.scatter(i + rng.uniform(-0.16, 0.16, vals.size), vals,
                   s=10, color="#6b7280", alpha=0.6, zorder=3)
    ax.set_xticks(range(1, len(CLASS_ORDER) + 1))
    ax.set_xticklabels([CLASS_LABEL[c] for c in CLASS_ORDER])
    ax.set_ylabel("Fraksi genangan baru (new_flood_frac)")
    ax.set_ylim(-0.02, 1.02)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.text(0.5, -0.02, "Label kelas semi-otomatis dan belum diverifikasi "
             "lapangan.", ha="center", fontsize=9, color="#6b7280")
    fig.tight_layout()
    _save(fig, "statistik/4-12-boxplot-newflood.png")


# -------------------------------------------------------------------------- 4.13
def fig_scatter():
    df = pd.read_csv(MANIFEST)
    fig, ax = plt.subplots(figsize=(8.4, 5.4))
    for cls in CLASS_ORDER:
        sub = df[df["flood_status"] == cls]
        ax.scatter(sub["darkening_db"], sub["new_flood_frac"], s=34,
                   alpha=0.75, color=CLASS_COLORS[cls],
                   edgecolor="white", linewidth=0.6,
                   label=f"{CLASS_LABEL[cls]} (n={len(sub)})")
    ax.axhline(0.5, ls="--", lw=1, color="#6b7280")
    ax.axvline(3, ls="--", lw=1, color="#c0392b")
    ax.text(3.15, 0.03, "ΔVV = 3 dB", fontsize=8, color="#c0392b")
    ax.text(-1.8, 0.52, "fraksi genangan 0,5", fontsize=8, color="#6b7280")
    ax.set_xlabel("Penurunan backscatter VV, ΔVV (dB)")
    ax.set_ylabel("Fraksi genangan baru")
    ax.set_ylim(-0.02, 1.02)
    ax.legend(frameon=False, fontsize=9)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.text(0.5, -0.02, "Label kelas semi-otomatis dan belum diverifikasi "
             "lapangan.", ha="center", fontsize=9, color="#6b7280")
    fig.tight_layout()
    _save(fig, "statistik/4-13-scatter-newflood-dvv.png")


# --------------------------------------------------------------------------- 3.6
def _basemap(ax, lon_c, lat_c, dx, dy, z, size=1400):
    """Basemap ESRI; layar kosong + graticule bila jaringan gagal."""
    from export_optical import render
    left, right = lon_c - dx / 2, lon_c + dx / 2
    bottom, top = lat_c - dy / 2, lat_c + dy / 2
    extent = [left, right, bottom, top]
    try:
        arr = render(lon_c, lat_c, dx=dx, dy=dy, size=size, z=z)
    except Exception:
        arr = None
    if arr is None:
        ax.set_facecolor("white")
        ax.set_xlim(left, right)
        ax.set_ylim(bottom, top)
        for lon in np.linspace(left, right, 5)[1:-1]:
            ax.axvline(lon, color="#e5e7eb", lw=0.6, zorder=0)
        for lat in np.linspace(bottom, top, 5)[1:-1]:
            ax.axhline(lat, color="#e5e7eb", lw=0.6, zorder=0)
        ax.text(0.5, 1.01, "(tanpa basemap)", transform=ax.transAxes,
                ha="center", va="bottom", fontsize=9, color="#c0392b")
    else:
        # tile yang tidak tersedia (laut terbuka / basemap kosong) tetap hitam
        # murni dari render(); beri abu-abu netral agar tidak terbaca sebagai
        # data gelap.
        arr = np.array(arr, copy=True)
        arr[(arr == 0).all(axis=2)] = (229, 231, 235)
        ax.imshow(arr, extent=extent, aspect="auto", zorder=0)
    return extent


def fig_aoi_map():
    meta = _demak_meta()
    b = meta["bounds"]
    lon_c, lat_c = (b.left + b.right) / 2, (b.top + b.bottom) / 2
    dx, dy = b.right - b.left, b.top - b.bottom

    fig, ax = plt.subplots(figsize=(9, 7))
    _basemap(ax, lon_c, lat_c, dx, dy, z=9)
    ax.add_patch(patches.Rectangle((b.left, b.bottom), dx, dy, fill=False,
                                   edgecolor="#c0392b", lw=2))
    ax.set_xlabel("Bujur (°BT)")
    ax.set_ylabel("Lintang (°LS)")
    ax.annotate("Area studi: Demak–Grobogan–Kudus–Pati (Jawa Tengah)",
                xy=(b.left + dx * 0.5, b.top - dy * 0.06), ha="center",
                va="top", fontsize=11, color="#ffffff",
                bbox={"boxstyle": "round,pad=0.4", "facecolor": "#1f6feb",
                      "edgecolor": "none", "alpha": 0.9})
    ax.set_xlim(b.left - dx * 0.08, b.right + dx * 0.08)
    ax.set_ylim(b.bottom - dy * 0.08, b.top + dy * 0.08)
    fig.text(0.5, -0.01, "Basemap: ESRI World Imagery (mozaik) — hanya konteks "
             "rupa lahan; kotak merah = batas scene Sentinel-1.",
             ha="center", fontsize=9, color="#6b7280")
    fig.tight_layout()
    _save(fig, "peta/3-6-peta-area-studi.png")


# -------------------------------------------------------------------------- 4.14
def fig_patch_map():
    df = pd.read_csv(MANIFEST)
    pad = 0.05
    lon0, lon1 = df["longitude"].min(), df["longitude"].max()
    lat0, lat1 = df["latitude"].min(), df["latitude"].max()
    dx = (lon1 - lon0) * (1 + 2 * pad)
    dy = (lat1 - lat0) * (1 + 2 * pad)
    lon_c, lat_c = (lon0 + lon1) / 2, (lat0 + lat1) / 2

    fig, ax = plt.subplots(figsize=(9, 7.4))
    extent = _basemap(ax, lon_c, lat_c, dx, dy, z=11)
    for cls in CLASS_ORDER:
        sub = df[df["flood_status"] == cls]
        ax.scatter(sub["longitude"], sub["latitude"], s=45,
                   color=CLASS_COLORS[cls], edgecolor="white", linewidth=0.7,
                   label=f"{CLASS_LABEL[cls]} (n={len(sub)})", zorder=3)
    ax.set_xlim(extent[0], extent[1])
    ax.set_ylim(extent[2], extent[3])
    ax.set_xlabel("Bujur (°BT)")
    ax.set_ylabel("Lintang (°LS)")
    ax.legend(frameon=True, facecolor="white", edgecolor="#d1d5db",
              fontsize=9, loc="lower right")
    fig.text(0.5, -0.01, "100 patch dataset Demak–Grobogan–Kudus–Pati; "
             "basemap ESRI (mozaik), hanya konteks. Abu-abu = area tanpa tile "
             "basemap.", ha="center", fontsize=9, color="#6b7280")
    fig.tight_layout()
    _save(fig, "peta/4-14-peta-sebaran-patch.png")


# -------------------------------------------------------------------------- 4.18
def fig_tree_and_manifest():
    def row(name, note, indent=4, count=None):
        head = " " * indent + name
        if count is None:
            return head
        return f"{head:<30}{count:>4d} PNG   ({note})"

    tree = ["satelit/",
            row("optical/", "basemap ESRI, 256×256",
                count=len(list((SATELLIT / "optical").glob("*.png")))),
            row("grayscale/", "VV sesudah, terdespeckle",
                count=len(list((SATELLIT / "grayscale").glob("*.png")))),
            "    color/",
            row("before/", "VV/VH sebelum, warna semu", indent=8,
                count=len(list((SATELLIT / "color/before").glob("*.png")))),
            row("after/", "VV/VH sesudah, warna semu", indent=8,
                count=len(list((SATELLIT / "color/after").glob("*.png")))),
            row("change/", "peta kelas perubahan", indent=8,
                count=len(list((SATELLIT / "color/change").glob("*.png"))))]

    df = pd.read_csv(MANIFEST)
    tree += [f"    {'manifest.csv':<26}{len(df):>4d} baris × {len(df.columns)} kolom",
             "    contact_{before,after,change}.png",
             "    legend_change_map.png",
             "    README.txt"]

    cols = ["image_id", "flood_status", "new_flood_frac", "darkening_db",
            "water_threshold_db", "optical_available"]
    table_rows = [[str(v) for v in r] for r in df[cols].head(5).itertuples(index=False)]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 3.4),
                                   gridspec_kw={"width_ratios": [1, 1.3]})
    ax1.axis("off")
    ax1.set_title("Struktur direktori dataset", fontsize=12, loc="left")
    ax1.text(0.0, 1.0, "\n".join(tree), family="DejaVu Sans Mono", fontsize=10,
             va="top", ha="left", color="#111827")

    ax2.axis("off")
    ax2.set_title("Cuplikan manifest.csv (5 baris pertama, 6 kolom)",
                  fontsize=12, loc="left")
    tb = ax2.table(cellText=table_rows, colLabels=cols, loc="upper left",
                   cellLoc="left", colLoc="left", bbox=[0, 0.22, 1, 0.62])
    tb.auto_set_font_size(False)
    tb.set_fontsize(8)
    for (r, _c), cl in tb.get_celld().items():
        cl.set_linewidth(0)
        cl.set_facecolor("#f3f4f6" if r == 0 else "white")
        if r == 0:
            cl.set_text_props(color="#111827")
    fig.tight_layout()
    _save(fig, "bukti/4-18-struktur-dan-manifest.png")


# -------------------------------------------------------------------------- 4.19
def _numbered(lines: list[str], start: int) -> str:
    width = len(str(start + len(lines) - 1))
    return "\n".join(f"{i + start:>{width}} │ {ln.rstrip()}"
                     for i, ln in enumerate(lines))


def _slice_function(path: Path, name: str) -> list[str]:
    src = path.read_text(encoding="utf-8").splitlines()
    start = next(i for i, ln in enumerate(src)
                 if ln.startswith(f"def {name}"))
    end = next((i for i in range(start + 1, len(src))
                if src[i].startswith("def ") or src[i].startswith("class ")),
               len(src))
    return [ln for ln in src[start:end] if ln.strip()]


def fig_code_snippet():
    sar = SCRIPTS / "sar_filter.py"
    mba = SCRIPTS / "make_before_after.py"
    sar_lines = sar.read_text(encoding="utf-8").splitlines()
    total = len(sar_lines)
    show = min(22, total)
    block_a = sar_lines[total - show:]
    block_b = _slice_function(mba, "class_map")[:22]

    fig, axes = plt.subplots(1, 2, figsize=(15.5, 6.4))
    for ax, title, block, footer in (
            (axes[0], "scripts/sar_filter.py — penyaringan speckle",
             block_a, f"(baris {total - show + 1}–{total} dari {total})"),
            (axes[1], "scripts/make_before_after.py — class_map",
             block_b, f"(fungsi class_map, {len(block_b)} baris)")):
        ax.axis("off")
        ax.add_patch(patches.Rectangle((0, 0), 1, 1, transform=ax.transAxes,
                                      facecolor="white", edgecolor="#d1d5db"))
        ax.set_title(title, fontsize=11, loc="left")
        ax.text(0.02, 0.95, _numbered(block, 1), family="DejaVu Sans Mono",
                fontsize=8, va="top", ha="left", transform=ax.transAxes)
        ax.text(0.02, 0.03, footer, fontsize=8, color="#6b7280",
                transform=ax.transAxes)
    fig.tight_layout()
    _save(fig, "bukti/4-19-cuplikan-kode.png")


FIGS = [
    ("2-3-speckle-filter", fig_speckle),
    ("4-1-contoh-patch", fig_sample_panel),
    ("4-5-kontak-grayscale", fig_contact_grayscale),
    ("4-7-optik-vs-sar", fig_optical_vs_sar),
    ("4-8-skala-patch", fig_scale_bar),
    ("4-9-distribusi-kelas", fig_class_distribution),
    ("4-10-histogram-dvv", fig_darkening_hist),
    ("4-11-rata-rata-dvv", fig_darkening_bar),
    ("4-12-boxplot-newflood", fig_newflood_box),
    ("4-13-scatter-newflood-dvv", fig_scatter),
    ("3-6-peta-area-studi", fig_aoi_map),
    ("4-14-peta-sebaran-patch", fig_patch_map),
    ("4-18-struktur-dan-manifest", fig_tree_and_manifest),
    ("4-19-cuplikan-kode", fig_code_snippet),
]


def main() -> int:
    needed = {"satelit/manifest.csv": MANIFEST, "raster Demak": DEMAK_VV,
              "satelit/grayscale": SATELLIT / "grayscale",
              "satelit/color/before": SATELLIT / "color/before",
              "satelit/color/after": SATELLIT / "color/after",
              "satelit/color/change": SATELLIT / "color/change"}
    missing = [name for name, p in needed.items() if not p.exists()]
    if missing:
        print("[fatal] masukan hilang: " + ", ".join(missing))
        return 1

    OUT.mkdir(parents=True, exist_ok=True)
    failed = []
    for name, fn in FIGS:
        try:
            fn()
        except Exception as exc:  # satu figur gagal tidak menghentikan sisanya
            plt.close("all")
            print(f"[skip] {name}: {exc}")
            failed.append(name)

    print(f"[summary] {len(WRITTEN)}/{len(FIGS)} figur tertulis")
    if failed:
        print("[summary] gagal: " + ", ".join(failed))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())