#!/usr/bin/env python3
"""Draw the hotspot table over the real backgrounds, so the boxes can be
moved onto what is actually in the picture rather than onto a guess.

The game has an H key that does this in the browser. This does it offline at
4x with labels outside the box, which is easier to read and easier to iterate
against. Writes one PNG per screen into scenes/_hotspots/.

    python3 scenes/hotspots.py
"""
import json, pathlib, subprocess, sys
from PIL import Image, ImageDraw

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
SCALE = 4
OUT = HERE / "_hotspots"


def screens():
    """Read SCREENS straight out of the game, so this can never drift."""
    src = (ROOT / "index.html").read_text()
    j = src.index("{", src.index("const SCREENS = {"))
    depth = 0
    for k in range(j, len(src)):
        if src[k] == "{":
            depth += 1
        elif src[k] == "}":
            depth -= 1
            if depth == 0:
                break
    out = subprocess.run(
        ["node", "-e", "console.log(JSON.stringify(" + src[j:k + 1] + "))"],
        capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def main():
    OUT.mkdir(exist_ok=True)
    for name, sc in screens().items():
        bg = ROOT / sc["bg"]
        if not bg.exists():
            print(f"skip {name}: no {bg}")
            continue
        im = Image.open(bg).convert("RGB").resize(
            (320 * SCALE, 200 * SCALE), Image.NEAREST)
        d = ImageDraw.Draw(im, "RGBA")

        # the walkable band, so a sprite is never standing in a wall
        y0, y1 = sc["walk"]["y0"] * SCALE, sc["walk"]["y1"] * SCALE
        d.rectangle([0, y0, 320 * SCALE, y1], fill=(0, 255, 0, 40))
        d.line([(0, y0), (320 * SCALE, y0)], fill=(0, 255, 0), width=2)
        d.line([(0, y1), (320 * SCALE, y1)], fill=(0, 255, 0), width=2)

        for key, h in sc["hotspots"].items():
            x, y = h["x"] * SCALE, h["y"] * SCALE
            w, ht = h["w"] * SCALE, h["h"] * SCALE
            d.rectangle([x, y, x + w, y + ht], outline=(255, 255, 0), width=2)
            d.text((x + 3, y + 2), key, fill=(255, 255, 0))
            # sx, sy is where a sprite's feet go - a cross, not a box
            if "sx" in h:
                sx, sy = h["sx"] * SCALE, h["sy"] * SCALE
                d.line([(sx - 10, sy), (sx + 10, sy)], fill=(255, 0, 255), width=3)
                d.line([(sx, sy - 10), (sx, sy + 10)], fill=(255, 0, 255), width=3)

        st = sc["start"]
        d.ellipse([st["x"] * SCALE - 8, st["y"] * SCALE - 8,
                   st["x"] * SCALE + 8, st["y"] * SCALE + 8], outline=(0, 255, 255), width=3)

        p = OUT / f"{name}.png"
        im.save(p)
        print(f"wrote {p}")


if __name__ == "__main__":
    sys.exit(main())
