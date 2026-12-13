#!/usr/bin/env python3
"""CNN klasifikasi banjir dari peta perubahan warna (color/change) 256x256.

Usage:
  uv run scripts/train_cnn_flood_classifier.py
"""
import argparse
import csv
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from PIL import Image
import rasterio
from rasterio.windows import Window

ROOT = Path(__file__).resolve().parents[1]
CLASSES = ("flooded", "partially_flooded", "non_flooded")
ACC_OUT = ROOT / "reports/tables/tabel-4-6-cnn-akurasi.csv"
CM_OUT = ROOT / "reports/tables/tabel-4-7-cnn-confusion-matrix.csv"
MODEL_OUT = ROOT / "models/cnn_flood_classifier_pairs.pt"


class SmallCNN(nn.Module):
    def __init__(self, in_channels=1):
        super().__init__()
        self.net = nn.Sequential(
            nn.Conv2d(in_channels, 16, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2), nn.Dropout2d(0.1),
            nn.Conv2d(16, 32, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2), nn.Dropout2d(0.1),
            nn.Conv2d(32, 64, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2), nn.Dropout2d(0.1),
            nn.Flatten(), nn.Dropout(0.2),
            nn.Linear(64 * 32 * 32, 64), nn.ReLU(), nn.Linear(64, len(CLASSES)),
        )

    def forward(self, x):
        return self.net(x)


def load_images(splits):
    images, labels = [], []
    for split in splits:
        for idx, name in enumerate(CLASSES):
            for path in sorted((ROOT / "data/previews" / split / name).glob("*.png")):
                with Image.open(path) as im:
                    images.append(np.asarray(im.convert("L"), dtype=np.float32) / 255.0)
                labels.append(idx)
    return np.stack(images)[:, None], np.array(labels)


def accuracy(logits, y):
    return float((logits.argmax(1) == y).float().mean() * 100)


def load_dB(split):
    manifest = ROOT / "data/metadata/split_manifest.csv"
    images, labels = [], []
    with manifest.open(newline="") as fh:
        for row in csv.DictReader(fh):
            if row["split"] != split:
                continue
            parts = Path(row["filename"]).stem.split("_")
            row_i, col_i = int(parts[-2]), int(parts[-1])
            path = (ROOT / "data/processed" / row["source_product_id"]
                    / f"{row['source_product_id']}_vv_dB.tif")
            with rasterio.open(path) as ds:
                arr = ds.read(1, window=Window(col_i, row_i, 256, 256))
            images.append(arr.astype(np.float32))
            labels.append(CLASSES.index(row["flood_status"]))
    return np.stack(images)[:, None], np.array(labels)


def load_pairs():
    base = ROOT / "dataset_flood_images_2025_jakarta_sulawesi"
    images, labels = [], []
    with (base / "manifest.csv").open(newline="") as fh:
        for row in csv.DictReader(fh):
            with Image.open(base / row["change_png"]) as ch:
                arr = np.asarray(ch.convert("RGB"), dtype=np.float32) / 255.0
            images.append(np.transpose(arr, (2, 0, 1)))
            labels.append(CLASSES.index(row["flood_status"]))
    return np.stack(images), np.array(labels)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--epochs", type=int, default=30)
    ap.add_argument("--batch-size", type=int, default=16)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--split", choices=("official", "stratified"), default="official")
    ap.add_argument("--source", choices=("png", "tif", "pair"), default="pair")
    ap.add_argument("--acc-out", type=Path, default=ACC_OUT)
    ap.add_argument("--cm-out", type=Path, default=CM_OUT)
    ap.add_argument("--model-out", type=Path, default=MODEL_OUT)
    args = ap.parse_args()

    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    def load(split):
        return load_dB(split) if args.source == "tif" else load_images((split,))

    if args.source != "pair" and args.split == "official":
        xtr, ytr = load("train")
        xte, yte = load("test")
    else:
        if args.source == "pair":
            x, y = load_pairs()
        else:
            xa, ya = load("train")
            xb, yb = load("test")
            x, y = np.concatenate([xa, xb]), np.concatenate([ya, yb])
        split_rng = np.random.default_rng(args.seed)
        tr_idx, te_idx = [], []
        for cls in range(len(CLASSES)):
            idx = np.flatnonzero(y == cls)
            split_rng.shuffle(idx)
            n_test = max(1, round(len(idx) * 0.2))
            te_idx.extend(idx[:n_test])
            tr_idx.extend(idx[n_test:])
        xtr, ytr = x[tr_idx], y[tr_idx]
        xte, yte = x[te_idx], y[te_idx]
    mean, std = float(xtr.mean()), float(xtr.std())
    xtr = torch.from_numpy((xtr - mean) / std)
    xte = torch.from_numpy((xte - mean) / std)
    ytr = torch.from_numpy(ytr)
    yte = torch.from_numpy(yte)

    model = SmallCNN(in_channels=xtr.shape[1])
    optim = torch.optim.Adam(model.parameters(), lr=args.lr, weight_decay=1e-4)
    loss_fn = nn.CrossEntropyLoss()

    rng = np.random.default_rng(args.seed)
    records = []
    for epoch in range(1, args.epochs + 1):
        model.train()
        order = rng.permutation(len(xtr))
        for start in range(0, len(order), args.batch_size):
            idx = torch.from_numpy(order[start:start + args.batch_size])
            xb = xtr[idx]
            for k in range(4):
                pick = torch.randint(0, 4, (len(xb),)) == k
                xb[pick] = torch.rot90(xb[pick], k, dims=(-2, -1))
            flip = torch.rand(len(xb)) < 0.5
            xb[flip] = torch.flip(xb[flip], dims=(-1,))
            loss = loss_fn(model(xb), ytr[idx])
            optim.zero_grad()
            loss.backward()
            optim.step()
        model.eval()
        with torch.no_grad():
            train_acc = accuracy(model(xtr), ytr)
            test_acc = accuracy(model(xte), yte)
        records.append((str(epoch), f"{train_acc:.2f}", f"{test_acc:.2f}"))
        print(f"epoch {epoch:02d}: train={train_acc:.2f}% test={test_acc:.2f}%")

    model.eval()
    with torch.no_grad():
        pred = model(xte).argmax(1).numpy()
    cm = np.zeros((len(CLASSES), len(CLASSES)), dtype=int)
    for actual, predicted in zip(yte.numpy(), pred):
        cm[actual, predicted] += 1
    per_class = [100.0 * cm[i, i] / max(cm[i].sum(), 1) for i in range(len(CLASSES))]

    args.acc_out.parent.mkdir(parents=True, exist_ok=True)
    with args.acc_out.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(("epoch", "akurasi_training_pct", "akurasi_test_pct"))
        w.writerows(records)
        w.writerow(("rata-rata",
                    f"{np.mean([float(r[1]) for r in records]):.2f}",
                    f"{np.mean([float(r[2]) for r in records]):.2f}"))

    with args.cm_out.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(("kelas_aktual", *CLASSES, "n", "akurasi_pct"))
        for i, name in enumerate(CLASSES):
            w.writerow((name, *(str(v) for v in cm[i]), str(int(cm[i].sum())),
                        f"{per_class[i]:.2f}"))
        w.writerow(("rata-rata", "", "", "", str(int(cm.sum())),
                    f"{np.mean(per_class):.2f}"))

    args.model_out.parent.mkdir(parents=True, exist_ok=True)
    torch.save(model.state_dict(), args.model_out)
    print("akurasi per kelas: " + ", ".join(
        f"{name}={pct:.2f}%" for name, pct in zip(CLASSES, per_class)))
    print(f"model: {args.model_out if not args.model_out.is_absolute() else args.model_out.relative_to(ROOT)}")
    print(f"csv: {args.acc_out if not args.acc_out.is_absolute() else args.acc_out.relative_to(ROOT)}, "
          f"{args.cm_out if not args.cm_out.is_absolute() else args.cm_out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
