# Typography and color for ReelVariants

The skill ships **ten static font weights from five OFL families** (see assets/fonts/catalog.json for pinned sources, license files, coordinates, checksums and metadata). Every file's actual cmap was checked for the Russian alphabet, Latin and all Kazakh letters Ә Ғ Қ Ң Ө Ұ Ү Һ І (and lowercase). No operating-system font installation. No paid fonts.
- Golos Text regular/semibold/bold: clean interfaces, voice captions, readable headlines.
- Roboto Condensed bold/black: high-impact kinetic words, including Russian and Kazakh.
- Noto Serif regular/bold: editorial documentary type.
- Noto Sans regular/bold: neutral alternative.
- Noto Sans Mono regular: technical metadata.
Automatically pick roles by template and fit actual glyph widths. Captions can request `"font":"clean"`, `"impact"`, `"editorial"` or `"neutral"`. The default uses Golos Text. Lucid word captions use actual word timing, with the active word in accent color and stronger weight. Don't duplicate existing subtitles. Inspect both compact and long words in the actual output.

## Source footage grade
`color_grade` is an optional per-variant object, evaluated before any new captions or graphic scenes, including only the source-footage sections of a Studio montage. Omitted means old behavior (no new grade; legacy style grade preserved). An explicit profile overrides a legacy grade instead of stacking. Profile auto chooses based on selected template; the agent should inspect first, select a reasonable profile or none, then preview. Don't grade already stylized clips twice, distort skin or brand colors, or alter burned-in subtitle legibility. For PQ/HLG HDR source, use a reviewed SDR tone-mapped copy first.

| Profile | Use |
| --- | --- |
| none | unchanged |
| clean | mild portrait/expert neutral lift |
| warm-documentary | restrained warmth and softer saturation |
| cool-tech | blue/cyan shadows and clean digital look |
| premium | controlled contrast, subtle warm highlights/cool shadows |
| cinematic | warm/cool separation, gentle desaturation |
| vivid | moderate saturation lift |

```json
"color_grade":{"profile":"auto","strength":0.75,"brightness":0.0,"warmth":0.0,"saturation":0.0}
```
Strength 0–1. Optional manual brightness [-.055,.055], warmth [-.07,.07] (color-balance offset, not calibrated Kelvin) and saturation [-.20,.20]; zero adjustment and none/zero strength are true no-op. This is tasteful bounded grading, not an automatic HDR restoration or a colorist's custom shot matching.

Preview one **authorized local frame** with each genuine filter, no audio read/fetch and no overwriting source:
```sh
uv run --no-project --with pillow python scripts/looks.py --out NEW_LOOKS --sample MY_VIDEO.mp4 --time 2.5
```
Without a sample it generates an actual typography specimen and JSON profile list. Compare at meaningful scene timestamps and adjust only when needed. Typography specimen in assets/fonts/specimen.jpg is original. Do not publish the user's private look comparison or reference images.
