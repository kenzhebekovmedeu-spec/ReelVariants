# Local production tools: visual selection, motion, sound, cover variants, editable handoff

Use these independently of any additional skill or paid service. These are native helpers, not six new montage styles. Always work from supplied or authorized local media.

## 1. Audition B-roll by meaning and technical fit

When you have 2 or more candidate images or clips for a spoken beat, measure and view them together:

```sh
uv run --no-project --with pillow python scripts/production.py assets IMAGE.png CLIP.mp4 --slot 2.5 --out NEW_ASSET_REVIEW
```

Read asset-review.json and inspect contact-sheet.jpg. It samples three actual frames per clip, measures display dimensions, duration, fill-crop retention and required scaling, and flags identical files. A short, heavily cropped or low-resolution clip needs special attention; do not reject a good image purely by a numeric score. Inspect moving footage and faces, existing text/captions, licensing, meaning and continuity. Do not claim automatic semantic search, shake scoring or stock downloads. Use the best relevant original art or authorized B-roll; create missing graphics with the available local tool when necessary.

## 2. Animate specific spoken beats

For a real list of 2–5 benefits, steps or conditions in a Lucid voiceover plan, use the checklist scene. Give it a real headline, relevant short labels, up to three semantic symbols, and scene-local, word-aligned reveal times. Example:
```json
{"kind":"checklist","start":0,"end":3,"headline":"Three stages","items":["Record","Edit","Export"],"symbols":["mic","cut","check"],"reveal_at":[0.3,1.1,2.0],"tone":"deep","accent":"teal"}
```
The rows enter individually with smooth perspective and easing, not one static box. Use a varied visual sequence; do not turn every sentence into a list. Minimum 0.22 s between entries, 0.24 s at the end to settle. Keep clear caption space and never invent labels or word times.

## 3. Sound design follows actual visual frames

Lucid variant-level sound_design defaults to "checklist" (quiet original interface clicks only on checklist reveals). Explicit "accents" also applies quiet effects to actual visible reveals in type, contrast, device and timeline; "off" disables them. Cues are quantized to the first visible frame, dense events are suppressed, and a separately editable WAV is written only when cues exist. The render mixes the original narration with this quiet nonmusical layer; the report includes exact frame/time and effect peaks. Review the result with sound; preserve speech clarity. Do not download music or invent a beat match. If supplied audio already has effective cues or a clean delivery is requested, use off.

## 4. Taste: a controlled cover experiment

After verifying a render, select a representative, sharp frame with the subject safe in a portrait crop. Write one truthful short headline using the editorial guide, not a sensational claim:

```sh
uv run --no-project --with pillow python scripts/production.py covers FINAL.mp4 --time 1.25 --title "One clear idea" --width 1080 --out NEW_COVERS
```

Three original portrait PNGs, with the same frame, crop, text, type size and position, change only the headline band's color (navy, brick, teal). The white title contrast is calculated and the report records the changed rectangle. Inspect the contact sheet, image/face composition, caption collision and the profile-grid crop. Choose a different time/crop/title if needed, then rerun the whole comparison. The skill does not publish them or predict a winning color. Isolate the variable and measure real audience outcomes if the user tests them. For other scenes and artwork, choose intentional visual hierarchy, consistent type, alignment, breathing room and restrained motion over piling on effects.

## 5. Portable re-editable project

When a user wants to refine variants afterward, retain the plan and the real source-time words/cuts, not only a flattened MP4:
```sh
uv run --no-project --with pillow python scripts/production.py handoff PLAN.json --out NEW_EDITABLE
```
The new folder contains the validated plan.json, timeline.json, referenced local media (including custom images and silent motion inserts), and a manifest with hashes. Paths in the media references are local relative paths. It can be rerendered using the installed ReelVariants engine; bundled fonts and engine remain part of the skill, not copied into every edit. Supports Lucid, Studio and basic plans. It is a native JSON project, not lossless Premiere/Resolve/CapCut/AE project interchange. If the verified local editable-export skill is available and the user wants an NLE handoff, map actual source cuts, captions, time ranges and rendered effect inserts to that exporter; state which effects are baked or converted into markers. Do not silently install extra dependencies or upload projects. Keep user footage and bundles out of the public repository.

## Inspirations and scope

Original implementations informed by the animation, media-picker, sound-design, visual taste and editable-project workflows, including EditAtlas concepts and the user's visual reference to sequential icon rows and controlled color tests. No third-party source, footage, music, or private template fragments are bundled. Other installed tools (HyperFrames, GSAP, Remotion) remain available for original, more elaborate custom inserts when needed; these local tools require none of them.
