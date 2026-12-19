#!/usr/bin/env python3
"""
ega.py  --  turn a photo into a King's Quest IV style background.

KQ4 (1988, EGA, 320x200, 16 colours) backgrounds were painted, not
photographed: big flat regions of one colour, clean edges, and a regular
2x2 checkerboard used sparingly to blend two colours in a sky or a river.
No noise. So this script:

  1. flattens the photo into painted regions (mean-shift + k-means)
  2. maps each region to ONE EGA colour where it can, and to a 2x2
     checker of two EGA colours only where a single colour is a poor fit
  3. writes the 320x200 asset and a 4x preview

Usage
-----
    python3 ega.py photo.jpg street --night
    python3 ega.py photo.jpg street --night --regions 12 --flat 1.3
    python3 ega.py --batch photos/ out/ --night

Flags
-----
    --night           cool/darken shadows, keep warm lights (Halloween night)
    --dusk            softer, orange-purple version
    --regions N       how many flat colour regions to paint with (default 14).
                      Fewer = simpler, more KQ4. More = more detail.
    --flat X          bias toward solid colours over checker dithers
                      (default 1.5; 1.0 = neutral, 2.0 = almost no dither)
    --smooth X        how hard to flatten the photo first (default 1.0;
                      try 1.5 for busy photos, 0.6 for simple ones)
    --contrast X      1.0 = unchanged
    --brightness X    1.0 = unchanged
    --saturation X    1.0 = unchanged
    --anchor          top | center | bottom  (which part survives the crop)
    --outline         draw thin dark edges between regions (optional, KQ-ish)
    --style photo     old-school error-diffusion dither instead (noisy)

Needs:  pip install pillow numpy opencv-python
"""

import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance

try:
    import cv2
except ImportError:
    cv2 = None

W, H = 320, 200

EGA = np.array([
    (0x00, 0x00, 0x00), (0x00, 0x00, 0xAA), (0x00, 0xAA, 0x00), (0x00, 0xAA, 0xAA),
    (0xAA, 0x00, 0x00), (0xAA, 0x00, 0xAA), (0xAA, 0x55, 0x00), (0xAA, 0xAA, 0xAA),
    (0x55, 0x55, 0x55), (0x55, 0x55, 0xFF), (0x55, 0xFF, 0x55), (0x55, 0xFF, 0xFF),
    (0xFF, 0x55, 0x55), (0xFF, 0x55, 0xFF), (0xFF, 0xFF, 0x55), (0xFF, 0xFF, 0xFF),
], dtype=np.float32)

# perceptual-ish weights for colour distance
WGT = np.array([1.0, 1.05, 0.9], dtype=np.float32)


# ----------------------------------------------------------------- helpers

def crop_to_aspect(im, anchor):
    iw, ih = im.size
    target = W / H
    if iw / ih > target:
        nw = int(ih * target)
        x = (iw - nw) // 2
        return im.crop((x, 0, x + nw, ih))
    nh = int(iw / target)
    y = {"top": 0, "bottom": ih - nh}.get(anchor, (ih - nh) // 2)
    return im.crop((0, y, iw, y + nh))


def tint(im, m):
    r, g, b = im.split()
    r = r.point(lambda v: min(255, int(v * m[0])))
    g = g.point(lambda v: min(255, int(v * m[1])))
    b = b.point(lambda v: min(255, int(v * m[2])))
    return Image.merge("RGB", (r, g, b))


def apply_time_of_day(im, night, dusk):
    """Cool and darken the scene, but keep bright WARM things (lit windows,
    pumpkins, lamps) glowing. A bright white sky is not warm, so it cools."""
    if not (night or dusk):
        return im
    a = np.asarray(im).astype(np.float32) / 255.0
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    lum = 0.3 * r + 0.59 * g + 0.11 * b
    mx = a.max(axis=2); mn = a.min(axis=2)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    warm = np.clip((r + 0.5 * g - 1.2 * b), 0, 1)
    if night:
        cooled = a * np.array([0.34, 0.42, 1.0]) * 0.55
        keep = (lum ** 1.5) * np.clip(sat * 2.2, 0, 1) * np.clip(warm * 3, 0, 1)
    else:
        cooled = a * np.array([0.92, 0.68, 0.98]) * 0.82
        keep = (lum ** 1.2) * np.clip(sat * 1.5, 0, 1) * np.clip(warm * 2, 0, 1)
    keep = np.clip(keep, 0, 1)[..., None]
    out = a * keep + cooled * (1 - keep)
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8))


def flatten(im, smooth):
    """Mean-shift the photo into painted regions. Works at 2x then downsizes."""
    if cv2 is None:
        return im.resize((W, H), Image.LANCZOS)
    big = im.resize((W * 2, H * 2), Image.LANCZOS)
    arr = cv2.cvtColor(np.array(big), cv2.COLOR_RGB2BGR)
    sp = int(14 * smooth)
    sr = int(28 * smooth)
    arr = cv2.pyrMeanShiftFiltering(arr, sp=max(3, sp), sr=max(6, sr))
    arr = cv2.pyrMeanShiftFiltering(arr, sp=max(3, sp // 2), sr=max(6, sr))
    arr = cv2.resize(arr, (W, H), interpolation=cv2.INTER_AREA)
    return Image.fromarray(cv2.cvtColor(arr, cv2.COLOR_BGR2RGB))


def kmeans_regions(arr, k):
    """Posterize to k flat colours. Returns (labels HxW, centres kx3)."""
    data = arr.reshape(-1, 3).astype(np.float32)
    if cv2 is not None:
        crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5)
        _, labels, centres = cv2.kmeans(data, k, None, crit, 4, cv2.KMEANS_PP_CENTERS)
        return labels.reshape(arr.shape[:2]), centres
    # fallback: PIL median cut
    pil = Image.fromarray(arr.astype(np.uint8)).quantize(k, dither=Image.Dither.NONE)
    labels = np.array(pil)
    pal = np.array(pil.getpalette()[: k * 3], dtype=np.float32).reshape(k, 3)
    return labels, pal


def build_candidates():
    """All representable colours: 16 solids + every 2-colour checker pair."""
    cands, kinds = [], []
    for i in range(16):
        cands.append(EGA[i]); kinds.append((i, i))
    for i in range(16):
        for j in range(i + 1, 16):
            cands.append((EGA[i] + EGA[j]) / 2); kinds.append((i, j))
    return np.array(cands, dtype=np.float32), kinds


CANDS, KINDS = build_candidates()


def best_rep(colour, flat_bias):
    """Pick solid or checker pair for a region colour. Solids get a bonus."""
    d = np.sqrt((((CANDS - colour) * WGT) ** 2).sum(axis=1))
    d[:16] /= flat_bias          # make solids look closer than they are
    k = int(np.argmin(d))
    return KINDS[k]


def paint(labels, centres, flat_bias, outline):
    h, w = labels.shape
    reps = [best_rep(c, flat_bias) for c in centres]
    out = np.zeros((h, w, 3), dtype=np.uint8)
    yy, xx = np.mgrid[0:h, 0:w]
    checker = ((xx + yy) & 1).astype(bool)
    for idx, (a, b) in enumerate(reps):
        mask = labels == idx
        if a == b:
            out[mask] = EGA[a].astype(np.uint8)
        else:
            out[mask & ~checker] = EGA[a].astype(np.uint8)
            out[mask & checker] = EGA[b].astype(np.uint8)
    if outline:
        edge = np.zeros((h, w), dtype=bool)
        edge[:, 1:] |= labels[:, 1:] != labels[:, :-1]
        edge[1:, :] |= labels[1:, :] != labels[:-1, :]
        # only outline where both sides are reasonably light, so night skies
        # don't get a black web over them
        lum = (centres * WGT / 3).sum(axis=1)[labels]
        out[edge & (lum > 60)] = EGA[0].astype(np.uint8)
    return out


# ------------------------------------------------------------------ styles

def style_kq4(im, regions, flat_bias, smooth, outline):
    arr = np.array(flatten(im, smooth))
    labels, centres = kmeans_regions(arr, regions)
    return Image.fromarray(paint(labels, centres, flat_bias, outline))


def style_photo(im):
    pal = Image.new("P", (1, 1))
    flat = [int(c) for rgb in EGA for c in rgb] + [0] * (768 - 48)
    pal.putpalette(flat)
    im = im.resize((W, H), Image.LANCZOS)
    return im.quantize(palette=pal, dither=Image.Dither.FLOYDSTEINBERG).convert("RGB")


def style_snap(im, spread=0.33, saturation=1.0):
    """For art that is ALREADY painted (image-model output, real Sierra
    screens): resize to 320x200 and snap to EGA with a regular 2x2 ordered
    dither. Blends come out as the classic checker weave, never as noise."""
    im = im.resize((W, H), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32)
    bayer = np.array([[0.0, 2.0], [3.0, 1.0]], dtype=np.float32) / 4.0 - 0.375
    tile = np.tile(bayer, (H // 2, W // 2))[..., None] * (255.0 * spread)
    a = np.clip(a + tile, 0, 255)
    flat = a.reshape(-1, 1, 3)
    d = (((flat - EGA[None, :, :]) * WGT) ** 2).sum(axis=2)
    idx = d.argmin(axis=1)
    return Image.fromarray(EGA[idx].reshape(H, W, 3).astype(np.uint8))


# ------------------------------------------------------------------- main

def convert(src, out_stem, style="snap", dither_spread=0.33, night=False, dusk=False, regions=14,
            flat_bias=1.5, smooth=1.0, contrast=1.0, brightness=1.0,
            saturation=1.0, anchor="center", outline=False):
    im = Image.open(src).convert("RGB")
    im = crop_to_aspect(im, anchor)
    # work at a sane size before any filtering
    im = im.resize((W * 3, H * 3), Image.LANCZOS)
    im = apply_time_of_day(im, night, dusk)
    if contrast != 1.0:
        im = ImageEnhance.Contrast(im).enhance(contrast)
    if brightness != 1.0:
        im = ImageEnhance.Brightness(im).enhance(brightness)
    sat = saturation * (1.15 if (night or dusk) else 1.0)
    if sat != 1.0:
        im = ImageEnhance.Color(im).enhance(sat)

    if style == "photo":
        q = style_photo(im)
    elif style == "paint":
        q = style_kq4(im, regions, flat_bias, smooth, outline)
    else:
        q = style_snap(im, spread=dither_spread)

    out = Path(out_stem)
    if out.suffix.lower() == ".png":
        out = out.with_suffix("")
    q.save(f"{out}.png")
    q.resize((W * 4, H * 4), Image.NEAREST).save(f"{out}_preview.png")
    return f"{out}.png", f"{out}_preview.png"


def main():
    p = argparse.ArgumentParser(description="Photo -> KQ4-style 320x200 EGA background")
    p.add_argument("src", nargs="?")
    p.add_argument("out", nargs="?")
    p.add_argument("--batch", nargs=2, metavar=("IN_DIR", "OUT_DIR"))
    p.add_argument("--style", choices=["snap", "paint", "photo"], default="snap")
    p.add_argument("--dither", type=float, default=0.33, dest="dither_spread",
                   help="snap style: how readily to checker-blend (0 = none, 0.5 = lots)")
    p.add_argument("--night", action="store_true")
    p.add_argument("--dusk", action="store_true")
    p.add_argument("--regions", type=int, default=14)
    p.add_argument("--flat", type=float, default=1.5, dest="flat_bias")
    p.add_argument("--smooth", type=float, default=1.0)
    p.add_argument("--contrast", type=float, default=1.0)
    p.add_argument("--brightness", type=float, default=1.0)
    p.add_argument("--saturation", type=float, default=1.0)
    p.add_argument("--anchor", choices=["top", "center", "bottom"], default="center")
    p.add_argument("--outline", action="store_true")
    p.add_argument("--size", default="320x200",
                   help="output resolution, e.g. 640x400. The game canvas is "
                        "640x400 with the context scaled by 2, so 320x200 "
                        "sources come out as a smudge at the sizes people "
                        "actually play at.")
    a = p.parse_args()

    global W, H
    W, H = (int(v) for v in a.size.lower().split("x"))

    if cv2 is None:
        print("note: opencv not installed, falling back to a rougher flattening. "
              "pip install opencv-python for the proper look.", file=sys.stderr)

    kw = dict(style=a.style, dither_spread=a.dither_spread, night=a.night, dusk=a.dusk, regions=a.regions,
              flat_bias=a.flat_bias, smooth=a.smooth, contrast=a.contrast,
              brightness=a.brightness, saturation=a.saturation, anchor=a.anchor,
              outline=a.outline)

    if a.batch:
        in_dir, out_dir = map(Path, a.batch)
        out_dir.mkdir(parents=True, exist_ok=True)
        exts = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}
        files = sorted(f for f in in_dir.iterdir() if f.suffix.lower() in exts)
        if not files:
            sys.exit(f"No images found in {in_dir}")
        for f in files:
            game, _ = convert(f, out_dir / f.stem, **kw)
            print(f"{f.name:30s} -> {game}")
        return

    if not (a.src and a.out):
        p.print_help(); sys.exit(1)
    game, prev = convert(a.src, a.out, **kw)
    print(f"wrote {game}\nwrote {prev}")


if __name__ == "__main__":
    main()
