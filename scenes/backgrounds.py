#!/usr/bin/env python3
"""Midjourney renders -> game backgrounds, with no quantising at all.

The renders were prompted as Sierra-style pixel art and already look the part.
Pushing them through tools/ega.py was destroying detail to manufacture a look
they came with: at 320x200 the pumpkin on the porch step stopped being a
pumpkin. So this does the only two things that are actually needed - crop to
the canvas aspect, and resize - and leaves the art alone.

tools/ega.py is still there and still works. It is the right tool for a
photograph or for art that is not already in the style. It is the wrong tool
for these.

    python3 scenes/backgrounds.py
"""
import pathlib, sys
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
W, H = 960, 600          # 3x the game's 320x200 logical grid
SCREENS = ["street", "bean", "market", "school", "school_lit"]


def crop_to_aspect(im, aspect):
    w, h = im.size
    if w / h > aspect:                      # too wide, trim the sides
        nw = int(round(h * aspect))
        x = (w - nw) // 2
        return im.crop((x, 0, x + nw, h))
    nh = int(round(w / aspect))             # too tall, trim the bottom
    return im.crop((0, 0, w, nh))           # keep the top: sky is the throwaway


def main():
    out = ROOT / "assets" / "bg"
    out.mkdir(parents=True, exist_ok=True)
    for name in SCREENS:
        src = ROOT / "raw" / f"{name}.png"
        if not src.exists():
            print(f"skip {name}: no {src}")
            continue
        im = Image.open(src).convert("RGB")
        im = crop_to_aspect(im, W / H).resize((W, H), Image.LANCZOS)
        p = out / f"{name}.png"
        im.save(p, "PNG", optimize=True)
        print(f"{src.name:14s} -> {p.name}  {im.size[0]}x{im.size[1]}  "
              f"{p.stat().st_size // 1024} KB")


if __name__ == "__main__":
    sys.exit(main())
