#!/usr/bin/env python3
"""Latih classifier softmax ringan dan tulis akurasi per epoch ke CSV.

Sumber label: dataset_flood_images_2025_jakarta_sulawesi/manifest.csv.
Label bersifat semi-otomatis (ambang VV), jadi angka ini bukan validasi lapangan.

Usage:
  python scripts/evaluate_training_accuracy.py
  python scripts/evaluate_training_accuracy.py --out reports/tables/akurasi.csv
"""
import argparse
import csv
from pathlib import Path

import numpy as np

CLASSES = ("flooded", "partially_flooded", "non_flooded")
FEATURES = (
    "new_flood_frac", "darkening_db", "land_frac", "permanent_water_frac",
    "vv_before_med", "vv_after_med", "drained_frac",
)
MANIFEST = Path("dataset_flood_images_2025_jakarta_sulawesi/manifest.csv")
DEFAULT_OUT = Path("reports/tables/tabel-4-4-akurasi-training-validasi.csv")
DEFAULT_CM_OUT = Path("reports/tables/tabel-4-5-confusion-matrix.csv")


def load(manifest):
    with manifest.open(newline="") as fh:
        rows = list(csv.DictReader(fh))
    x = np.array([[float(row[c]) for c in FEATURES] for row in rows])
    y = np.array([CLASSES.index(row["flood_status"]) for row in rows])
    return x, y


def stratified_split(y, rng, val_fraction=0.2):
    train, val = [], []
    for cls in range(len(CLASSES)):
        idx = np.flatnonzero(y == cls)
        rng.shuffle(idx)
        n_val = max(1, round(len(idx) * val_fraction))
        val.extend(idx[:n_val])
        train.extend(idx[n_val:])
    return np.array(train), np.array(val)


def accuracy(z, w, b, idx, y):
    return float((np.argmax(z[idx] @ w + b, axis=1) == y[idx]).mean() * 100)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", type=Path, default=MANIFEST)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--cm-out", type=Path, default=DEFAULT_CM_OUT)
    ap.add_argument("--epochs", type=int, default=200)
    ap.add_argument("--lr", type=float, default=1.0)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    x, y = load(args.manifest)
    rng = np.random.default_rng(args.seed)
    tr, va = stratified_split(y, rng)

    mean = x[tr].mean(axis=0)
    std = x[tr].std(axis=0)
    std[std == 0] = 1.0
    z = (x - mean) / std

    w = np.zeros((z.shape[1], len(CLASSES)))
    b = np.zeros(len(CLASSES))
    records = []
    for epoch in range(1, args.epochs + 1):
        logits = z[tr] @ w + b
        logits -= logits.max(axis=1, keepdims=True)
        probs = np.exp(logits)
        probs /= probs.sum(axis=1, keepdims=True)
        probs[np.arange(len(tr)), y[tr]] -= 1
        w -= args.lr * z[tr].T @ probs / len(tr)
        b -= args.lr * probs.mean(axis=0)
        if epoch % 10 == 0 or epoch == args.epochs:
            records.append((str(epoch),
                            f"{accuracy(z, w, b, tr, y):.2f}",
                            f"{accuracy(z, w, b, va, y):.2f}"))

    avg_train = sum(float(r[1]) for r in records) / len(records)
    avg_val = sum(float(r[2]) for r in records) / len(records)
    records.append(("rata-rata", f"{avg_train:.2f}", f"{avg_val:.2f}"))

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(("epoch", "akurasi_training_pct", "akurasi_validasi_pct"))
        writer.writerows(records)

    pred = np.argmax(z[va] @ w + b, axis=1)
    cm = np.zeros((len(CLASSES), len(CLASSES)), dtype=int)
    for actual, predicted in zip(y[va], pred):
        cm[actual, predicted] += 1

    cm_rows = []
    per_class = []
    for i, name in enumerate(CLASSES):
        total = int(cm[i].sum())
        pct = 100.0 * cm[i, i] / total if total else 0.0
        per_class.append(pct)
        cm_rows.append((name, *(str(v) for v in cm[i]), str(total), f"{pct:.2f}"))
    macro = sum(per_class) / len(per_class)
    cm_rows.append(("rata-rata", "", "", "", str(int(cm.sum())), f"{macro:.2f}"))

    args.cm_out.parent.mkdir(parents=True, exist_ok=True)
    with args.cm_out.open("w", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(("kelas_aktual", *CLASSES, "n", "akurasi_pct"))
        writer.writerows(cm_rows)

    print(f"train={len(tr)} val={len(va)}")
    print(f"rata-rata training={avg_train:.2f}% validasi={avg_val:.2f}%")
    print(f"tersimpan: {args.out}")
    print("akurasi per kelas: " + ", ".join(
        f"{name}={pct:.2f}%" for name, pct in zip(CLASSES, per_class)
    ))
    print(f"tersimpan: {args.cm_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
