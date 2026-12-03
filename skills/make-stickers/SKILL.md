---
name: make-stickers
description: Draw cute, hand-painted SVG stickers in one fixed style. Use when the user asks for stickers, doodles, or decorative accents for a site or app.
metadata:
  homepage: https://skills.ronykax.com/make-stickers
---

# Make stickers

This skill draws decorative stickers as SVG files in one hand-painted style. The style is fixed in `scripts/sticker.py`. Because of this, stickers from different sessions match.

## Rules

- **One style.** Do not change the generator and do not imitate another look. If the user asks for a different style (flat, pixel art, 3D, a white border, a drop shadow), tell them that this skill has one style so that all stickers match, and ask if you must continue in it.
- **Draw only with the generator.** Do not write SVG paths by hand.
- **Do not decide where files go.** Ask the user, and follow the conventions of the project.

## Workflow

1. **Read the project.**
   - The theme (page copy, app name, screens) gives the subjects.
   - Warm or cool brand colors give the palette names (`references/style.md`).
   - Find where the project keeps its images.
   - Find existing stickers from this skill: SVG files that contain the comment `make-stickers style`. If they exist, save new stickers next to them with the same naming, and use the same palette families.
2. **Ask if the request has gaps.** Ask one round of multiple-choice questions, with your recommendation first. Ask only what you cannot decide:
   - The subjects, if the request and the project do not make them clear. Give three or four concrete sets.
   - The number of stickers, if it is important.
   - Where to save the files. Recommend the location that the project already uses for images.
   - If the stickers must also go into the UI, and where. Include an option to only make the files.

   A request that gives the subjects and the location needs no questions. If you cannot ask, use defaults, make only the files, and tell the user what you assumed.
3. **Plan the set.** For each sticker, decide: the subject, the view and lean, three to seven parts from back to front, the palette names, the tilt and one or two details. Make the silhouettes (tall, wide, round) and the lean directions different across the set.
4. **Draw.** Write one build script for the set in a temporary folder, not in the project. Follow `references/drawing.md`.
5. **Review.** Run `scripts/preview.py` on the SVG files and open the PNG. Compare it with the checklist in `references/style.md`. Fix and build again until it passes. If you cannot make a preview, tell the user.
6. **Add the stickers to the UI, if the user wants this.** Use the patterns that the project already uses. Stickers are decoration: they must not cover text or controls, receive clicks, move the layout, or be read by screen readers.
7. **Report.** Tell the user what you made, where the files are, where you put them in the UI, and what you could not check.

## References

- `references/style.md`: the style, the palette and the review checklist. Read it before the first sticker.
- `references/drawing.md`: the generator API, construction patterns and fixes. Read it before you draw.
