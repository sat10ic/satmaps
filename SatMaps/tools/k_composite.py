#!/usr/bin/env python
"""tools/k_composite.py — CHECKPOINT K composite (plan 2 task P1-13 step 2).

Places the three SatMaps captures side by side with the Unidesk reference row
crop in ONE image (`K_compare.png`) so the owner can judge the row against the
thing it was copied from.

Usage:
  python tools/k_composite.py [--dir views/build_checkpoints/K] [--out <png>]
                              [--ref views/design_ref/v2/ud_row_crop.png]

Layout: the reference first (scaled to the capture width), then K_pro_rows,
K_beginner_rows and K_expanded, each under a caption bar, 12px gutters.
PIL only (no ImageMagick on this box). Prints the written path + the panel sizes.
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def arg(flag, default):
    if flag in sys.argv:
        i = sys.argv.index(flag)
        if i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return default


def font(size):
    for p in (r"C:\Windows\Fonts\arialbd.ttf", r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\segoeui.ttf"):
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            continue
    return ImageFont.load_default()


def panel(path, width, label, bar=30):
    im = Image.open(path).convert("RGB")
    if im.width != width:
        h = round(im.height * width / im.width)
        im = im.resize((width, h), Image.LANCZOS)
    out = Image.new("RGB", (width, im.height + bar), (10, 14, 19))
    d = ImageDraw.Draw(out)
    d.text((10, 7), label, fill=(230, 237, 243), font=font(16))
    d.text((width - 260, 9), f"{im.width}x{im.height}", fill=(139, 152, 166), font=font(12))
    out.paste(im, (0, bar))
    return out


def main():
    out_dir = arg("--dir", os.path.join("views", "build_checkpoints", "K"))
    out_dir = out_dir if os.path.isabs(out_dir) else os.path.join(REPO, out_dir)
    ref = arg("--ref", os.path.join("views", "design_ref", "v2", "ud_row_crop.png"))
    ref = ref if os.path.isabs(ref) else os.path.join(REPO, ref)
    out_path = arg("--out", os.path.join(out_dir, "K_compare.png"))
    out_path = out_path if os.path.isabs(out_path) else os.path.join(REPO, out_path)

    width = 1600
    panels = []
    missing = []
    for path, label in (
        (ref, "REFERENCE — Unidesk row (views/design_ref/v2/ud_row_crop.png)"),
        (os.path.join(out_dir, "K_pro_rows.png"), "SatMaps K_pro_rows.png — the Pro radar: one-line rows, one section per family (1600x1000)"),
        (os.path.join(out_dir, "K_beginner_rows.png"), "SatMaps K_beginner_rows.png — the same component in the Words voice (Beginner)"),
        (os.path.join(out_dir, "K_expanded.png"), "SatMaps K_expanded.png — a row expanded into the full card below it (the only place with the consequence/why/actions)"),
    ):
        if not os.path.exists(path):
            missing.append(path)
            continue
        panels.append(panel(path, width, label))

    if not panels:
        print("no panels: " + ", ".join(missing))
        return 2

    gap = 12
    total_h = sum(p.height for p in panels) + gap * (len(panels) + 1) + 34
    comp = Image.new("RGB", (width, total_h), (5, 8, 12))
    d = ImageDraw.Draw(comp)
    d.text((10, 8), "CHECKPOINT K — SatMaps one-line row vs the Unidesk reference", fill=(230, 237, 243), font=font(18))
    y = 34 + gap
    for p in panels:
        comp.paste(p, (0, y))
        y += p.height + gap
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    comp.save(out_path)
    print(f"wrote {os.path.relpath(out_path, REPO)}  {comp.width}x{comp.height}")
    for p in panels:
        print(f"  panel {p.width}x{p.height}")
    if missing:
        print("  MISSING: " + ", ".join(os.path.relpath(m, REPO) for m in missing))
    return 0


if __name__ == "__main__":
    sys.exit(main())
