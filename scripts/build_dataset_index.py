#!/usr/bin/env python3
"""Legend + contact sheets + merged manifest for the flood image dataset."""
import pandas as pd
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path("dataset_flood_images")
COLOR = ROOT / "color"

CLASSES = [
    ("nodata", (60, 60, 60)),
    ("land / unchanged", (200, 180, 130)),
    ("water (after date)", (20, 60, 140)),
    ("NEW FLOOD (land -> water)", (0, 190, 255)),
    ("drained (water -> land)", (230, 140, 40)),
]


def legend():
    w, h = 520, 40 + 30 * len(CLASSES)
    im = Image.new("RGB", (w, h), (25, 25, 25))
    d = ImageDraw.Draw(im)
    d.text((12, 12), "change/ class map legend", fill=(240, 240, 240))
    for i, (name, col) in enumerate(CLASSES):
        y = 40 + i * 30
        d.rectangle([12, y, 42, y + 20], fill=col)
        d.text((54, y + 4), name, fill=(230, 230, 230))
    im.save(ROOT / "legend_change_map.png")
    print("legend ->", ROOT / "legend_change_map.png")


def sheet(sub, cols=10, thumb=128):
    files = sorted((COLOR / sub).glob("*.png"))
    rows = (len(files) + cols - 1) // cols
    canvas = Image.new("RGB", (cols * thumb, rows * thumb), 20)
    for i, f in enumerate(files):
        im = Image.open(f).convert("RGB").resize((thumb, thumb))
        canvas.paste(im, ((i % cols) * thumb, (i // cols) * thumb))
    out = ROOT / f"contact_{sub}.png"
    canvas.save(out)
    print(f"{sub}: {len(files)} -> {out}")


def manifest():
    own = ROOT / "manifest.csv"
    tr = pd.read_csv(own)
    if "split" in tr.columns:
        tr = tr[tr.split == "train"].copy()
    if "grayscale_png" not in tr.columns:
        tr["grayscale_png"] = tr.image_id.map(lambda i: f"grayscale/{i}.png")
    tr["before_png"] = tr.image_id.map(lambda i: f"color/before/{i}.png")
    tr["after_png"] = tr.image_id.map(lambda i: f"color/after/{i}.png")
    tr["change_png"] = tr.image_id.map(lambda i: f"color/change/{i}.png")
    opt = ROOT / "optical"
    if opt.exists():
        have = {p.stem for p in opt.glob("*.png")}
        tr["optical_png"] = tr.image_id.map(
            lambda i: f"optical/{i}.png" if i in have else "")
        tr["optical_available"] = tr.image_id.isin(have)
    tr.to_csv(ROOT / "manifest.csv", index=False)
    print("manifest rows", len(tr))
    return tr


if __name__ == "__main__":
    legend()
    for s in ("before", "after", "change"):
        sheet(s)
    manifest()