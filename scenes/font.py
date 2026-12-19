#!/usr/bin/env python3
"""Build the game's 1-bit bitmap font and print it as base64.

The game drew its text with the browser's `monospace` at 8px, scaled 3x by
the canvas, which comes out smooth and modern - the one thing on screen
that did not look like 1988. This makes a real bitmap font instead: every
glyph is a grid of bits, drawn as solid pixels, so it is as crunchy as the
backgrounds are.

Liberation Mono Bold at 11px thresholded into a 6x10 cell, chosen by
rendering five candidates side by side and looking at them. 6 wide keeps
roughly the line lengths the boxes were tuned for; 10 tall is exactly the
line spacing the message box already used, and is the shortest cell that
does not clip the descenders on p, y, g, j and q.

    python3 scenes/font.py        # prints the base64 to paste into index.html
"""
import base64
from PIL import Image, ImageDraw, ImageFont

SRC = "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf"
W, H, SIZE, YOFF, THRESHOLD = 6, 10, 11, -2, 110
FIRST, LAST = 32, 126          # space to tilde

def build():
    f = ImageFont.truetype(SRC, SIZE)
    out = bytearray()
    for code in range(FIRST, LAST + 1):
        ch = chr(code)
        g = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(g)
        bb = f.getbbox(ch) or (0, 0, 0, 0)
        d.text(((W - (bb[2] - bb[0])) // 2 - bb[0], YOFF), ch, font=f, fill=255)
        px = g.point(lambda v: 1 if v > THRESHOLD else 0).load()
        for row in range(H):
            bits = 0
            for col in range(W):
                if px[col, row]:
                    bits |= 1 << (W - 1 - col)
            out.append(bits)
    return bytes(out)

if __name__ == "__main__":
    print(base64.b64encode(build()).decode())
