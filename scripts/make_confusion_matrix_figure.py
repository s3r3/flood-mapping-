#!/usr/bin/env python3
"""Figur confusion matrix dari Tabel 4.5.

Usage:
  uv run scripts/make_confusion_matrix_figure.py
"""
import csv
import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CM = ROOT / "reports/tables/tabel-4-5-confusion-matrix.csv"
DEFAULT_OUT = ROOT / "reports/figures/statistik/4-20-confusion-matrix.png"
CLASSES = ("flooded", "partially_flooded", "non_flooded")
LABELS = ("Banjir", "Banjir sebagian", "Tidak banjir")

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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cm", type=Path, default=DEFAULT_CM)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--title", default="Confusion Matrix — Validasi Internal")
    args = ap.parse_args()

    with args.cm.open(newline="") as fh:
        rows = [r for r in csv.DictReader(fh) if r["kelas_aktual"] in CLASSES]
    cm = np.array([[int(r[c]) for c in CLASSES] for r in rows])
    pct = [float(r["akurasi_pct"]) for r in rows]
    vmax = max(int(cm.max()), 1)

    fig, ax = plt.subplots(figsize=(9, 7))
    im = ax.imshow(cm, cmap="Blues", vmin=0, vmax=vmax)
    ax.set_xticks(range(3), LABELS, rotation=15, ha="right")
    ax.set_yticks(range(3), LABELS)
    ax.set_xlabel("Kelas prediksi", fontsize=14, labelpad=12)
    ax.set_ylabel("Kelas aktual", fontsize=14, labelpad=12)
    ax.set_title(args.title, fontsize=17, pad=18, weight="bold")
    ax.tick_params(labelsize=12, length=0)
    for spine in ax.spines.values():
        spine.set_color("#374151")

    for i in range(3):
        for j in range(3):
            value = int(cm[i, j])
            color = "white" if value > vmax * 0.55 else "#111827"
            ax.text(j, i, str(value), ha="center", va="center",
                    fontsize=18, weight="bold", color=color)

    ax.set_xlim(-0.5, 2.95)
    ax.text(2.62, -0.35, "Akurasi", ha="left", va="center",
            fontsize=11, color="#374151")
    for i, value in enumerate(pct):
        ax.text(2.62, i, f"{value:.0f}%", ha="left", va="center",
                fontsize=13, color="#1f6feb", weight="bold")

    bar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    bar.set_label("Jumlah patch", fontsize=11)
    bar.ax.tick_params(labelsize=10)
    fig.subplots_adjust(bottom=0.22)
    counts = "/".join(str(int(v)) for v in cm.sum(axis=1))
    fig.text(0.12, 0.015,
             f"Split validasi: {int(cm.sum())} patch ({counts}) · "
             "label semi-otomatis, bukan validasi lapangan",
             fontsize=10, color="#4b5563")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"[ok] {args.out if not args.out.is_absolute() else args.out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
