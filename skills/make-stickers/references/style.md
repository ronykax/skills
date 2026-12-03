# The sticker style

All stickers from this skill must look as if one person drew them. The generator applies most of the style. Your drawing decisions apply the rest.

## Traits

- **Tonal outline.** The outline of each part is a dark tone of that part's own color, never a shared black line. `tones()` gives it.
- **Brush weight.** The outline gets thicker and thinner along its length. Interior lines taper at the ends.
- **Organic shapes.** Shapes are a little lumpy: flat on one side, full on the other, with bumps and limbs of unequal size. Never mirror one half onto the other.
- **Tilt and pose.** Turn the subject three-quarters, or make it lean. Tilt each sticker 3 to 12 degrees, and alternate the direction across a set.
- **One color family.** One family carries each sticker. A second family is permitted for one accent. Neutrals, eyes and blush do not count.
- **Painted light from the top left.** The rim shadow is on the lower right. Highlights are one to three broken dashes on the lit edge. Use texture only on surfaces that are naturally uneven (bark, stone, bread, fruit skin).
- **Little detail.** Creatures get small dot eyes, set wide and low, and blush or a small mouth only if it adds warmth. Objects get no face. Each sticker has one or two surface details at most. Detail that disappears at 48 px is noise.
- **Chunky proportions.** Make bodies round and heavy, heads big, and limbs short and thick. Make the feature that identifies the subject larger than in reality.
- **Nothing else.** No border, no drop shadow, no gradient, no background, no text.

These traits remove what makes generated art look synthetic: compass geometry, one uniform outline, many saturated colors, gloss templates and upright, centered subjects.

## Subjects

- Connect the subjects to the product. Get the theme from the page copy or the app if the user does not give one.
- Prefer nature, small animals, food and simple everyday objects. They stay clear when simplified.
- Do not draw text, logos, real people, flags, or subjects that need fine detail (screens, machines, scenes).
- In a set, mix creatures with objects, and mix tall, wide and round silhouettes.

## Palette

Fills come only from this palette, by name. `tones(name)` gives the outline, shade and light. Custom colors are not possible, so all stickers stay in one palette.

| Family          | Names                                     |
| --------------- | ----------------------------------------- |
| Green           | `leaf`, `sage`, `moss`, `mint`            |
| Pink / red      | `rose`, `tomato`, `peach`                 |
| Blue            | `sky`, `denim`, `ice`                     |
| Yellow / orange | `honey`, `apricot`, `caramel`             |
| Purple          | `lavender`, `violet`                      |
| Neutral         | `cream`, `sand`, `wood`, `cocoa`, `stone` |

Constants: `EYE`, `BLUSH`, `WHITE`, and `PATTERN`, a deep warm brown for stripes, seeds and spots. Never use black.

To suit a brand, use palette names with the same temperature as the brand colors (for example, warm brands: `apricot`, `caramel`, `peach`, `cream`). Do not try to match brand hex values. If the project already has stickers from this skill, use their families first.

## Review checklist

- [ ] No part looks drawn with a compass or a ruler.
- [ ] Each outline is a dark tone of its own part, and its weight changes.
- [ ] One color family per sticker, plus one accent at most.
- [ ] The light is from the top left on every sticker.
- [ ] Each sticker is tilted or turned, and the set leans in different directions.
- [ ] The silhouette is clear at thumbnail size. No line is a hairline.
- [ ] Near parts cover far parts.
- [ ] No border, shadow, gradient, background or text.
