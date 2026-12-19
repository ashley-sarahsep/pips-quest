# Pip's Quest

A small Halloween adventure game in the style of the Sierra parser games, written
for a six year old and his dad to play together. Four screens on a compass, an
inventory, a forgiving parser, and 115 points of which 45 are hidden.

**Play it: https://ashley-sarahsep.github.io/pips-quest/**

Nobody can die in it. That is the one place it parts company with the games it
is an homage to, and the game says so at the end.

## Put your own name in it

The hero is called Pip until you say otherwise. Type:

```
NAME ME <your name>
```

and the whole game follows it - the title card, the credits, every line of
dialogue. `NAME DAD` and `NAME CAT` do the same for the other two. `NAMES` puts
everybody back. The names are saved in your browser, so it only has to be done
once, on that device.

## Playing

Type what you want to do. The classic forms work - `LOOK AT THE CAT`,
`TAKE THE CANDLE`, `TALK TO GUS`, `USE THE CANDLE ON THE PUMPKIN` - but the
parser tries hard to say yes:

- Whole sentences are fine: *can we look at the squirrel*, *ok now light the pumpkin with the candle*
- The arguments can be the wrong way round, or have no preposition at all
- Spelling can wobble: scarcrow, pumkin, squirel and lanturn all work
- `GO TO THE MARKET` walks you there
- `ASK DAD` is the hint, any time you are stuck
- `HELP` explains how to play

Arrow keys walk. The buttons under the picture open your bucket, the help pages
and the options. It is fully playable by tapping, which is what a small person
on a phone needs.

## Running it

It is one HTML file and a folder of pictures. No build step, no dependencies,
nothing is fetched from anywhere.

```
python3 -m http.server
```

then open `http://localhost:8000`. Opening `index.html` straight off disk will
not load the sprites, because the browser blocks file:// image reads.

## The art

`assets/` holds the finished 320x200 EGA screens and sprites. `scenes/` and
`tools/` are the pipeline that makes them:

| | |
|---|---|
| `tools/ega.py` | the heart of it: `paint` draws a screen in code, `quantise` forces any image into 320x200 and the sixteen EGA colours with an 8x8 Bayer dither |
| `tools/sprite.py` | lifts a character off a solid background and scales it to a game-pixel height |
| `scenes/backgrounds.py` | the four room backgrounds |
| `scenes/titlecard.py` | cuts the leaves for the title card |
| `scenes/sprites.py` | cuts every character and item |
| `scenes/hotspots.py` | draws the clickable regions over each screen, to check them by eye |
| `scenes/font.py` | builds the 6x10 bitmap font the game draws with |

Ordered dither rather than error diffusion, deliberately: at this size Floyd-
Steinberg scatters and reads as noise, while Bayer reads as texture, which is
what the screens being imitated actually have.

**`backgrounds.py`, `sprites.py` and `titlecard.py` need a `raw/` folder that is
not in this repository** - the full size source renders each one cuts its output
from. They are large, and everything they produce is already committed under
`assets/`. Without `raw/`, those three skip their work and say so; `font.py` and
`hotspots.py` run as they are. `ASSETS.md` lists the filename and shape each one
expects, so `raw/` can be refilled.

If you add or remove an `award()` call in the game, move `MAX_SCORE` with it. A
child who finishes and is shown 60 of 50 thinks the game is broken.

## Not anybody else's property

The parser, the score in the corner and the deadpan refusals are mechanics, and
nobody owns those. There is no art, text, music or character in here from any
other game. Keep it that way if you extend it.
