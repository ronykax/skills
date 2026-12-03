# Drawing stickers

## How the generator works

You place each part with a few control points. The generator does the hand work: it smooths and wobbles the edges, draws a tonal outline of varying weight, paints the shadow and highlights, tilts the drawing, fits it into a canvas with a long side of 24, and writes one SVG.

Line weight, wobble, light, canvas and palette are fixed. You control the shapes, the parts, the palette names, the tilt, the shadow depth, the highlights, the texture and the details.

Draw in a loose 24-unit space (x from 0 to 24, y down). Write one build script for the whole set:

```python
import sys; sys.path.insert(0, "<skill>/scripts")
from sticker import Sticker, tones, PATTERN, WHITE
```

## API

`tones(name)` returns the color family of a palette name: `.fill`, `.line`, `.shade`, `.light`.

`Sticker(name, tilt=0, seed=1)`: `name` is the kebab-case subject; it prefixes every id in the SVG. `tilt` is in degrees, ±15 at most. Another `seed` gives another wobble; try it before you move points.

Items are drawn from back to front, in the order of the calls.

| Method                                                                    | Use                                                     | Notes                                                                                                                            |
| ------------------------------------------------------------------------- | ------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| `part(points, t, shadow=1.1, highlights=2, texture=0, sharp=(), on=None)` | Closed shapes: body, head, shell, leaf, wing, foot      | `shadow` 0–1.6. `highlights` 0–3. `texture` 0–8. `sharp`: indices of points that stay pointed. Outline weight follows part size. |
| `line(points, color, width=0.4, taper="brush", opacity=None, on=None)`    | Mouth, vein, spiral, crease, stripe                     | `"brush"` tapers the ends. `"round"` keeps the width.                                                                            |
| `limb(points, t, width=1.2, on=None)`                                     | Thin outlined tubes: antenna, stalk, tail, handle, stem | `width` includes the outline.                                                                                                    |
| `spot(x, y, rx, ry, color, angle=0, opacity=None, on=None)`               | Blobs: belly patch, spots, seeds, antenna tip           |                                                                                                                                  |
| `eye(x, y, r=0.7, on=None)`                                               | Dot eye with a glint                                    | `r` 0.55–0.85.                                                                                                                   |
| `blush(x, y, rx=1.0, ry=0.6, on=None)`                                    | Cheek                                                   | Below and outside the eye.                                                                                                       |
| `save(path, title=None)`                                                  | Writes the SVG                                          | Without `title`, the SVG is `aria-hidden`. Give a title only if the sticker has meaning.                                         |

Colors for `line` and `spot` must be a `tones()` value or a constant. Other colors cause an error.

`on=part` clips an item to that part. Use it for everything painted on a surface.

## Building a subject

1. Choose the view and the lean. Three-quarter and side views have the most character.
2. Divide the silhouette into 3 to 7 parts. Order them back to front: far limbs and wings, body, near limbs, features.
3. Use 6 to 24 points per part. Put more points where the curve turns. Keep the spacing uneven.
4. Make the identifying feature larger and the rest smaller and shorter.
5. Add one or two kinds of surface detail with `on=`.
6. Add the face last, without `on=`, so the glint is not cut.
7. Set the tilt on the `Sticker`. Do not rotate points yourself.

Make parts at least 0.8 units thick. Use `limb` or `line` for thinner parts. Put eyes far apart, with at least two eye widths between them.

## Patterns

- **Belly patch:** a pale `spot` with `on=body`, low on the body.
- **Spots:** `spot` calls with `on=`, of three or more sizes, spaced unevenly, some cut by the edge.
- **Stripes:** `line(..., taper="round", on=part)` across the full part, so that the clip trims the ends.
- **Spiral:** a `line` through a spiral of about 1.5 turns, in the part's `.line` tone, with `on=`. Add `texture` to the part.
- **Points and slits:** add the index of each tip, beak, claw and notch bottom to `sharp`. For a narrow slit, use two edge points 0.4 to 0.8 apart with a sharp point deep between them.
- **Leaf:** a pointed oval with a sharp tip and a center vein `line` (width about 0.35) that stops before the tip.
- **Wings, water, glass:** `ice` or `sky`, `shadow` about 0.5, one highlight. Draw them behind the body.
- **Antenna or stalk:** a `limb` with a slight bend and a `spot` at the tip.
- **Handle:** a `limb` drawn before the body, so the body covers its ends.

## Example

A bee in side view, leaning forward:

```python
s = Sticker("bee", tilt=-8, seed=3)
wing, brown, body = tones("ice"), tones("cocoa"), tones("honey")

s.part([(8, 8), (7.2, 5), (8.6, 3), (11, 3.2), (12, 5.6), (10.6, 8)], wing, shadow=0.5, highlights=1)
s.part([(11.5, 7.5), (12.5, 4.2), (14.8, 3.4), (16.6, 4.6), (16, 7), (13.4, 8.6)], wing, shadow=0.5, highlights=1)
s.limb([(16.6, 8.6), (17.3, 6.4), (18.6, 4.9)], brown, width=0.75)
s.spot(18.7, 4.8, 0.55, 0.55, brown.line)
s.part([(5.2, 12.2), (2.6, 13.5), (5.2, 14.8)], brown, shadow=0, highlights=0, sharp=[1])  # stinger

b = s.part([(4.4, 13), (5.6, 9.4), (9.6, 7.6), (14.6, 7.6), (18.6, 9.6), (20, 13),
            (18.4, 16.4), (13.6, 18), (8.6, 17.6), (5.4, 15.8)], body, shadow=1.4, texture=4)
s.line([(8.4, 7.2), (7.8, 12.6), (8.4, 18.2)], PATTERN, 1.8, taper="round", on=b)
s.line([(11.9, 7.0), (11.5, 12.6), (12.0, 18.4)], PATTERN, 1.8, taper="round", on=b)

s.eye(16.5, 11.4, 0.72)
s.blush(17.7, 13.5, 0.9, 0.55)
s.line([(15.3, 13.7), (16.0, 14.3), (16.8, 13.9)], PATTERN, 0.38)
s.save("bee.svg")
```

## Fixes

| Problem in the preview               | Fix                                                                    |
| ------------------------------------ | ---------------------------------------------------------------------- |
| A tip, notch or slit is round        | Add its index to `sharp`. For a slit, move the edge points closer.     |
| A shape is a perfect oval            | Flatten one side and push out another, or change the `seed`.           |
| The shadow is a thick dark band      | Decrease `shadow`. Use about 0.5 for small or flat parts.              |
| The shadow is not visible            | Increase `shadow` to 1.2–1.6 on the main part.                         |
| A highlight is in a strange position | Decrease `highlights` to 1, or make the top-left edge a smooth curve.  |
| A detail goes over the outline       | Add `on=`.                                                             |
| A thin part is a hairline            | Use a `limb`, or make the part at least 0.8 units wide.                |
| The sticker looks stiff              | Increase the tilt, push the body forward, or make features asymmetric. |
| The sticker looks busy               | Remove the smallest detail.                                            |
