#!/usr/bin/env python3
"""Midjourney character and prop renders -> game sprites, without quantising.

Same reasoning as scenes/backgrounds.py: the renders already look the part, so
all that is needed is to lift them off their green background and resize. The
EGA snap in tools/sprite.py would undo the art, and next to a painted
background a chunky sixteen colour figure looks pasted on.

Sizes are the game's logical heights times PX, because the canvas is 960x600
while the game thinks in 320x200. drawImgSprite divides by PX again when it
draws, so a sprite lands at the right size on screen and keeps its detail.

    python3 scenes/sprites.py
"""
import pathlib, sys
import numpy as np
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "tools"))
from sprite import sample_bg, cut                      # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
PX = 3

# Logical height in game units; the file is written at PX times this.
#
# These are playability numbers, not realism ones. The game is played on a
# computer, where the canvas renders at 3x in a laptop window and drops to 2x
# in a small one - so a sprite at 8 units is 16 CSS pixels on a narrow screen,
# findable only if you already know it is there. Everything that goes in the
# bucket is at least 12 now.
#
# The cat is 18 rather than the 12 a real cat would be beside a six year old.
# She is a character you steer in the hidden bonus, and a realistically sized
# one was 43% of Pip's height and impossible to follow.
# raw/dan.png is Dad - named for the candidate, drawn as the father.
SPRITES = {
    "hero": ("hero.png", 34),
    "dad":   ("dan.png",   55),
    "gus":   ("gus.png",   48),
    "scarecrow": ("scarecrow.png", 53),
    "cat":   ("cat.png",   18),
    "sign":  ("cyan_sign.png", 14),
    "spider": ("spider.png", 7),
    # Four props and a passer-by added 18 Oct: things to find rather than
    # things the story needs. The mitten goes in the bucket, so it takes the
    # 12 unit floor even though a real one beside the candle would be smaller.
    "squirrel":       ("squirrel.png",       16),
    "mitten":         ("mitten.png",         12),
    "trickortreater": ("trickortreater.png", 30),
    "window_cat":     ("window_cat.png",     20),
    "candle": ("candle.png", 14),
    "jar":    ("jar.png",    14),
    "pumpkin_dark": ("pumpkin_dark.png", 9),
    "pumpkin_lit":  ("pumpkin_lit.png",  9),
    # Mrs. Patel faces left: she is on the right of the street looking back at
    # Pip. The inventory icons are sized to the bucket panel's 14px rows.
    "patel":   ("patel.png",   34),
    "bucket":  ("bucket.png",  14),
    "candy":   ("candy.png",   12),
    "glasses": ("glasses.png", 12),
    # the bucket panel's Dad row, cut from the same render as the actor
    "dadicon": ("dan.png",     10),
}
TOL = {"spider": 90, "cat": 70, "trickortreater": 95}   # these sit on busier green

# Source crops, in pixels of the raw file, for renders that came with scenery
# attached. Empty now: Mrs. Patel's first render had a doorway around her,
# because the prompt asked for her "standing in a doorway" and Midjourney
# duly drew one, and a brown door survives a green cut. The campaign
# regenerated her without it. Kept because the next render may need it.
CROP = {}

# Sprites needing the dark behind them cut as well as the green. Also empty
# now, for the same reason: it existed for the doorway interior.
DARK_FLOOR = {}


def drop_shadow(rgb, alpha):
    """Trim columns that are only a cast shadow on the ground.

    Midjourney drew several figures standing on a shadow despite the prompt
    saying not to, and the shadow survives the green cut because it is not
    green. It matters because the game places a sprite by the centre of its
    bounding box: Pip came out 91 wide against Dad's 47, so he would have
    stood a third of his own width to the left of where the game thought he
    was. A column belonging to the figure reaches up out of the bottom eighth
    of the picture; a column of shadow does not.
    """
    h, w = alpha.shape
    body = alpha[: int(h * 0.875)]
    keep = np.where(body.max(axis=0) > 0)[0]
    if len(keep) == 0:
        return rgb, alpha
    x0, x1 = keep.min(), keep.max() + 1
    rgb, alpha = rgb[:, x0:x1], alpha[:, x0:x1]
    rows = np.where(alpha.max(axis=1) > 0)[0]
    return rgb[rows.min():rows.max() + 1], alpha[rows.min():rows.max() + 1]


def main():
    out = ROOT / "assets" / "sprites"
    out.mkdir(parents=True, exist_ok=True)
    for name, (fname, logical) in SPRITES.items():
        src = ROOT / "raw" / fname
        # The sign is cyan to match the real campaign signs. Falls back to
        # the first render if the cyan one has not been made yet, so the
        # pipeline never breaks on a file that is still in Midjourney.
        if not src.exists() and fname == "cyan_sign.png":
            src = ROOT / "raw" / "sign.png"
        if not src.exists():
            print(f"skip {name}: no {src}")
            continue
        arr = np.asarray(Image.open(src).convert("RGB")).astype(np.float32)
        if name in CROP:
            x0, y0, x1, y1 = CROP[name]
            arr = arr[y0:y1, x0:x1]
        rgb, alpha = cut(arr, sample_bg(arr), TOL.get(name, 60))
        if name in DARK_FLOOR:
            keep = rgb.mean(axis=2) > DARK_FLOOR[name]
            alpha = np.where(keep, alpha, 0).astype(np.uint8)
            ys, xs = np.where(alpha > 0)
            rgb = rgb[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
            alpha = alpha[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        rgb, alpha = drop_shadow(rgb, alpha)
        h, w = alpha.shape
        th = logical * PX
        tw = max(1, int(round(w * (th / h))))
        im = Image.fromarray(
            np.dstack([rgb.astype(np.uint8), alpha]), "RGBA"
        ).resize((tw, th), Image.LANCZOS)
        # a soft alpha edge against a painted background reads as a halo
        a = np.asarray(im).copy()
        a[..., 3] = np.where(a[..., 3] > 128, 255, 0)
        p = out / f"{name}.png"
        Image.fromarray(a, "RGBA").save(p, "PNG", optimize=True)
        print(f"{fname:18s} -> {name:13s} {tw}x{th}  ({logical} logical)  "
              f"{p.stat().st_size // 1024} KB")


if __name__ == "__main__":
    sys.exit(main())
