# Art list for Pip's Quest (small edition)

Everything Midjourney made: three backgrounds, four characters, six props.
All thirteen raw downloads are in heroquest/raw/, named as below.

Common settings: your King's Quest IV style reference chips for the
backgrounds. For characters try without the chips first. Always download
the full PNG, never a screenshot.

## Backgrounds (3)

Golden hour, not night. Look for a clear flat strip of ground along the
bottom fifth for Pip to walk on. Convert each with
`python3 tools/ega.py download.png name` (no --night or --dusk flags) and
drop `name.png` into `quest/assets/bg/`.

### street.png  (Screen 1: home street, Waverly)

```
1980s Sierra On-Line adventure game background, King's Quest IV style, hand-painted pixel art, Canadian residential street at golden hour on Halloween, warm sunset sky in peach, pink and soft orange with a few lit clouds, sun just below the rooftops, long warm shadows across the road, red brick houses with front porches, maple trees in bright orange and yellow, leaves on the lawns, a carved pumpkin on a porch step, porch lights just coming on, bright and cheerful, clearly still daylight, wide shot, empty street with no people, 16 colour EGA palette, no text --ar 8:5 --style raw --s 50 --no people, person, character, text, letters, words, ui, border, frame, night, stars, darkness
```

Story needs on this screen: our house with a porch on one side, the
neighbours' house with a porch on the other, lawn in front of each, a road
or sidewalk along the bottom, a big tree somewhere.

### bean.png  (Screen 2: the Bean)

```
1980s Sierra On-Line adventure game background, King's Quest IV style, hand-painted pixel art, small cozy corner coffee shop in a Canadian downtown at golden hour, warm sunset sky in peach and pink, big front window glowing warm yellow, a wooden front door with a small porch, a patio table out front, a planter box full of orange mums by the sidewalk, red brick, a chalk sandwich board, maple leaves on the pavement, long soft shadows, bright and welcoming, clearly still daylight, wide shot, empty with no people, 16 colour EGA palette, no text --ar 8:5 --style raw --s 50 --no people, person, character, text, letters, words, ui, border, frame, night, stars, darkness
```

Story needs: a front door (the spider sits on its frame, Gus stands in it),
a patio table (the cat sits on it, glasses under the cat), a planter (the
sign goes in it), sidewalk along the bottom.

### church.png  (Screen 3: the church on the hill)

```
1980s Sierra On-Line adventure game background, King's Quest IV style, hand-painted pixel art, grand grey limestone church on a hill with a tall central tower, seen from the plaza below, a wide stone staircase leading up to big wooden doors, a small stone post with a bronze plaque near the bottom of the stairs, golden hour sky in peach, pink and lavender behind the tower, warm sunset light on the stone, a huge carved pumpkin lantern sitting on top of the tower, unlit, maple trees in orange on either side, leaves on the plaza, bright and friendly, clearly still daylight, wide shot, empty with no people, 16 colour EGA palette, no text --ar 8:5 --style raw --s 50 --no people, person, character, text, letters, words, ui, border, frame, night, stars, darkness
```

Story needs: a big staircase, a plaque or post near the bottom, the lantern
at the very top of the tower (the game draws the glow over it when lit),
plaza along the bottom.

## Characters (4)

One standing picture each. No walk cycles; the game animates them. Rules:
facing right, whole body in frame, feet at the bottom, shoes visible,
nothing touching the edges, plain solid bright green behind.

Fill in `[costume]` with what Pip is wearing this year.

### Option A: all four in one lineup (best for consistency)

```
pixel art character lineup, four figures standing in a row, side view, all facing right, left to right: a tall dad in a teal jacket and jeans, a small boy in a [costume] costume holding an orange pumpkin bucket, a friendly person wearing a white bedsheet ghost costume with round glasses, a grey cat sitting; flat colours, bold dark outlines, no shading, plain solid bright green background --ar 2:1 --style raw --s 50 --no text, shadow, ground, scenery, border
```

Convert: `python3 tools/sprite.py lineup.png x --split dad:46,hero:34,gus:40,cat:12`

### Option B: one at a time

Make Pip first. For the rest, use Midjourney's character reference with
your best Pip image (`--cref` on V6, `--oref` on V7) so the style matches.

hero.png (height 34)
```
pixel art sprite, small boy in a [costume] costume holding an orange pumpkin bucket, standing, side view facing right, full body, flat colours, bold dark outline, plain solid bright green background --ar 1:1 --style raw --s 50 --no text, shadow, ground, scenery, border
```

dad.png (height 46)
```
pixel art sprite, tall friendly dad with short dark hair, teal jacket, jeans, standing, side view facing right, full body, flat colours, bold dark outline, plain solid bright green background --ar 1:1 --style raw --s 50 --no text, shadow, ground, scenery, border
```

gus.png (height 40)
```
pixel art sprite, friendly person in a white bedsheet ghost costume with two eye holes and round glasses on the outside of the sheet, standing, facing right, full body, flat colours, bold dark outline, plain solid bright green background --ar 1:1 --style raw --s 50 --no text, shadow, ground, scenery, border
```

cat.png (height 12)
```
pixel art sprite, grey cat sitting, side view facing right, flat colours, bold dark outline, plain solid bright green background --ar 1:1 --style raw --s 50 --no text, shadow, ground, scenery, border
```

Convert: `python3 tools/sprite.py hero_mj.png hero --height 34` and so on.
Drop the four PNGs into `quest/assets/sprites/`.

## Props (6)

Heights in brackets. Convert each with `python3 tools/sprite.py raw/NAME.png quest/assets/sprites/NAME --height H`.

- `sign.png` (14): a small coroplast lawn sign on an H shaped wire frame, teal with white lettering shapes, no readable words
- `pumpkin_dark.png` (9) and `pumpkin_lit.png` (9): a carved jack o lantern, unlit and lit
- `candle.png` (10): a short candle in a small holder, lit
- `jar.png` (10): a glass jar with a small flame inside
- `spider.png` (7): a tiny round friendly spider, big eyes

## Converting, in short

```
pip install pillow numpy opencv-python
python3 tools/ega.py street_dl.png quest/assets/bg/street
python3 tools/sprite.py lineup.png x --split dad:46,hero:34,gus:40,cat:12
```

Each command also writes a `_preview.png` you can look at before deciding.
If a background sky looks grainy, add `--dither 0.2`. If a sprite loses
parts, lower `--tolerance 40`; if green fringe remains, raise it to 80.
