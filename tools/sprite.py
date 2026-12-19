#!/usr/bin/env python3
"""
sprite.py  --  turn a Midjourney character or prop image into a game sprite.

Takes an image generated on a plain solid background, removes that
background, trims to the subject, scales it to a target height in game
pixels, snaps the colours to the 16-colour EGA palette, and saves a PNG
with transparency.

Usage
-----
    python3 sprite.py hero_right.png hero_right --height 34
    python3 sprite.py gus.png gus --height 40
    python3 sprite.py pumpkin.png pumpkin --height 10

    # a lineup of several characters in one picture, left to right:
    python3 sprite.py lineup.png x --split dad:46,hero:34,gus:40,cat:12
        -> dad.png hero.png gus.png cat.png (+ _preview.png of each)

    # a horizontal sprite sheet of 4 equal frames:
    python3 sprite.py hero_walk.png hero_walk --height 34 --frames 4
        -> hero_walk_0.png ... hero_walk_3.png

Flags
-----
    --height N      sprite height in GAME pixels (the game is 320x200).
                    Pip is about 34. Dad about 44. A pumpkin about 10.
    --frames N      split a horizontal strip into N frames first
    --tolerance X   how close to the background colour counts as background
                    (default 60; raise it if fringes remain, lower if parts
                    of the character disappear)
    --bg R,G,B      force the background colour instead of sampling corners
    --flip          also save a horizontally flipped copy (_flip.png)

Needs:  pip install pillow numpy
"""

import argparse
from pathlib import Path

import numpy as np
from PIL import Image

EGA = np.array([
    (0x00, 0x00, 0x00), (0x00, 0x00, 0xAA), (0x00, 0xAA, 0x00), (0x00, 0xAA, 0xAA),
    (0xAA, 0x00, 0x00), (0xAA, 0x00, 0xAA), (0xAA, 0x55, 0x00), (0xAA, 0xAA, 0xAA),
    (0x55, 0x55, 0x55), (0x55, 0x55, 0xFF), (0x55, 0xFF, 0x55), (0x55, 0xFF, 0xFF),
    (0xFF, 0x55, 0x55), (0xFF, 0x55, 0xFF), (0xFF, 0xFF, 0x55), (0xFF, 0xFF, 0xFF),
], dtype=np.float32)
WGT = np.array([1.0, 1.05, 0.9], dtype=np.float32)


def sample_bg(arr):
    h, w, _ = arr.shape
    corners = np.concatenate([
        arr[:8, :8].reshape(-1, 3), arr[:8, -8:].reshape(-1, 3),
        arr[-8:, :8].reshape(-1, 3), arr[-8:, -8:].reshape(-1, 3),
    ])
    return np.median(corners, axis=0)


def cut(arr, bg, tol):
    dist = np.sqrt(((arr - bg) ** 2).sum(axis=2))
    alpha = np.where(dist > tol, 255, 0).astype(np.uint8)
    # soften: pixels near the edge of tolerance get partial alpha, then we
    # threshold again after scaling so edges stay crisp
    ys, xs = np.where(alpha > 0)
    if len(ys) == 0:
        raise SystemExit("Nothing left after background removal. Lower --tolerance.")
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    return arr[y0:y1, x0:x1], alpha[y0:y1, x0:x1]


def to_sprite(rgb, alpha, height):
    h, w = alpha.shape
    scale = height / h
    nw = max(1, int(round(w * scale)))
    im = Image.fromarray(np.dstack([rgb.astype(np.uint8), alpha]), "RGBA")
    im = im.resize((nw, height), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32)
    rgb, al = a[..., :3], a[..., 3]
    flat = rgb.reshape(-1, 1, 3)
    d = (((flat - EGA[None, :, :]) * WGT) ** 2).sum(axis=2)
    idx = d.argmin(axis=1)
    out = EGA[idx].reshape(height, nw, 3).astype(np.uint8)
    al = np.where(al > 110, 255, 0).astype(np.uint8)
    return Image.fromarray(np.dstack([out, al]), "RGBA")


def split_lineup(arr, bgc, tol, spec, flip):
    """spec like 'dad:46,hero:34,gus:40,cat:12' left to right."""
    names = [(n.split(":")[0], int(n.split(":")[1])) for n in spec.split(",")]
    dist = np.sqrt(((arr - bgc) ** 2).sum(axis=2))
    fg = dist > tol
    cols = fg.any(axis=0)
    runs, start = [], None
    for x, on in enumerate(list(cols) + [False]):
        if on and start is None:
            start = x
        if not on and start is not None:
            runs.append([start, x]); start = None
    gap = max(4, arr.shape[1] // 100)
    merged = []
    for r in runs:
        if merged and r[0] - merged[-1][1] < gap:
            merged[-1][1] = r[1]
        else:
            merged.append(r)
    # drop specks, then merge smallest gaps until we have len(names) pieces
    merged = [r for r in merged if r[1] - r[0] > arr.shape[1] * 0.02] or merged
    while len(merged) > len(names):
        gaps = [merged[i + 1][0] - merged[i][1] for i in range(len(merged) - 1)]
        i = int(np.argmin(gaps)); merged[i][1] = merged[i + 1][1]; del merged[i + 1]
    if len(merged) < len(names):
        raise SystemExit(f"Found {len(merged)} figures but {len(names)} names given. Raise --tolerance or check the picture.")
    outs = []
    for (name, height), (x0, x1) in zip(names, merged):
        piece = arr[:, x0:x1]
        rgb, alpha = cut(piece, bgc, tol)
        spr = to_sprite(rgb, alpha, height)
        spr.save(f"{name}.png")
        spr.resize((spr.width * 6, spr.height * 6), Image.NEAREST).save(f"{name}_preview.png")
        if flip:
            spr.transpose(Image.FLIP_LEFT_RIGHT).save(f"{name}_flip.png")
        outs.append(f"{name}.png ({spr.width}x{spr.height})")
    return outs


def process(src, out_stem, height, frames, tol, bg, flip, split=None):
    im = Image.open(src).convert("RGB")
    arr = np.asarray(im).astype(np.float32)
    bgc = np.array(bg, dtype=np.float32) if bg else sample_bg(arr)
    if split:
        return split_lineup(arr, bgc, tol, split, flip)
    outs = []
    if frames > 1:
        w = arr.shape[1] // frames
        pieces = [arr[:, i * w:(i + 1) * w] for i in range(frames)]
        names = [f"{out_stem}_{i}" for i in range(frames)]
    else:
        pieces, names = [arr], [out_stem]
    for piece, name in zip(pieces, names):
        rgb, alpha = cut(piece, bgc, tol)
        spr = to_sprite(rgb, alpha, height)
        spr.save(f"{name}.png")
        spr.resize((spr.width * 6, spr.height * 6), Image.NEAREST).save(f"{name}_preview.png")
        outs.append(f"{name}.png")
        if flip:
            spr.transpose(Image.FLIP_LEFT_RIGHT).save(f"{name}_flip.png")
    return outs


def main():
    p = argparse.ArgumentParser()
    p.add_argument("src")
    p.add_argument("out")
    p.add_argument("--height", type=int, default=0)
    p.add_argument("--split", help="lineup mode: 'dad:46,hero:34,gus:40,cat:12' left to right")
    p.add_argument("--frames", type=int, default=1)
    p.add_argument("--tolerance", type=float, default=60)
    p.add_argument("--bg", type=lambda s: tuple(int(x) for x in s.split(",")))
    p.add_argument("--flip", action="store_true")
    a = p.parse_args()
    if not a.split and not a.height:
        raise SystemExit("Give --height N (single sprite) or --split name:height,... (lineup)")
    for f in process(a.src, a.out, a.height, a.frames, a.tolerance, a.bg, a.flip, a.split):
        print("wrote", f)


if __name__ == "__main__":
    main()
