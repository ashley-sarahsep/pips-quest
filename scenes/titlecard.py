#!/usr/bin/env python3
"""raw/leaves.png -> assets/bg/title.png, a cut-out overlay.

Not a background: the title card draws its own night ground and lays this
over the top, so everything that is not leaf has to come out. The render
arrives on two greens - a lighter one in the middle and a darker one behind
the border - so this keys on hue rather than on one sampled colour. Nothing
in the artwork is green: the leaves are orange, red and yellow, the twigs
brown, the pumpkins near black. That makes a hue key safe here in a way it
would not be on a sprite with green in it.

    python3 scenes/titlecard.py
"""
import pathlib
import numpy as np
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
SRC = ROOT / "raw" / "leaves.png"
OUT = ROOT / "assets" / "bg" / "title.png"
W, H = 960, 600


def cut_green(im):
    a = np.asarray(im.convert("RGB")).astype(np.int16)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    # green where the green channel leads both others by a clear margin
    green = (g > r + 12) & (g > b + 12)
    rgba = np.dstack([a.astype(np.uint8), np.where(green, 0, 255).astype(np.uint8)])
    # the pixels right on the edge of a leaf carry a green fringe; pull their
    # colour back off the key so the cut does not leave a lime halo
    edge = (~green) & (g > r) & (g > b)
    rgba[..., 1][edge] = np.minimum(rgba[..., 1], np.maximum(r, b))[edge]
    return Image.fromarray(rgba, "RGBA")


def main():
    im = Image.open(SRC)
    out = cut_green(im).resize((W, H), Image.LANCZOS)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.save(OUT, "PNG", optimize=True)
    opaque = (np.asarray(out)[..., 3] > 8).mean()
    print(f"{SRC.name} -> {OUT.relative_to(ROOT)}  {W}x{H}  "
          f"{opaque * 100:.1f}% of the frame is artwork  {OUT.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
